#!/usr/bin/env python3
"""heartbeat_check: notice when a session on duty has gone quiet, or a timer is about to expire.

Two things die silently in a setup with many long-lived agent sessions:

1. A session that is supposed to do something every N minutes (sweep an inbox, patrol a
   service) stops, because its timer was lost, its quota ran out, or it is waiting on a
   prompt nobody will answer.
2. Session-scoped timers expire on their own after a while, or vanish on restart.

Each session on duty touches a heartbeat file at the end of every round. This script
reads a small register and reports heartbeats that are too old and timers that have
expired or will soon.

Register (JSON, paths relative to the register file):

    {
      "heartbeats": [
        {"name": "support-desk", "file": "heartbeats/support-desk",
         "max_age_min": 100, "active": "18:00-02:00"}
      ],
      "timers": [
        {"owner": "support-desk", "what": "inbox sweep, hourly", "expires": "2026-01-12"},
        {"owner": "dispatcher", "what": "nightly keep-alive", "expires": null}
      ]
    }

"active" is optional local time, and may wrap past midnight. Outside it a heartbeat is
not expected. Just after the window opens, the session gets max_age_min to report in
before it counts as stale. "expires": null means a durable job that does not expire.

Usage:
    heartbeat_check.py check REGISTER [--warn-days N] [--json] [--now ISO]
    heartbeat_check.py beat FILE [NOTE...]

Exit codes for `check`: 0 all fine, 1 something stale or expiring, 2 bad register.
Standard library only.
"""
import argparse
import datetime
import json
import pathlib
import sys

__version__ = "0.1.0"

HEARTBEAT_KEYS = {"name", "file", "max_age_min", "active"}
TIMER_KEYS = {"owner", "what", "expires"}


class RegisterError(Exception):
    pass


def parse_clock(text):
    try:
        hour, minute = text.split(":")
        return datetime.time(int(hour), int(minute))
    except (ValueError, AttributeError):
        raise RegisterError(f"bad time {text!r}, expected HH:MM")


def parse_active(text):
    if text is None:
        return None
    if not isinstance(text, str) or text.count("-") != 1:
        raise RegisterError(f"bad active window {text!r}, expected HH:MM-HH:MM")
    start, end = (parse_clock(part.strip()) for part in text.split("-"))
    if start == end:
        return None
    return start, end


def window_state(now, active):
    """Return (in_window, minutes_since_window_opened)."""
    if active is None:
        return True, None
    start, end = active
    clock = now.time()
    if start < end:
        inside = start <= clock < end
    else:
        inside = clock >= start or clock < end
    opened = now.replace(hour=start.hour, minute=start.minute, second=0, microsecond=0)
    if opened > now:
        opened -= datetime.timedelta(days=1)
    return inside, (now - opened).total_seconds() / 60


def load(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise RegisterError(str(exc))
    except ValueError as exc:
        raise RegisterError(f"{path}: not valid JSON: {exc}")
    if not isinstance(data, dict):
        raise RegisterError("register must be a JSON object")
    unknown = set(data) - {"heartbeats", "timers"}
    if unknown:
        raise RegisterError(f"unknown top-level keys: {sorted(unknown)}")

    heartbeats = []
    for entry in data.get("heartbeats", []):
        if not isinstance(entry, dict):
            raise RegisterError("each heartbeat must be an object")
        unknown = set(entry) - HEARTBEAT_KEYS
        if unknown:
            raise RegisterError(f"heartbeat {entry.get('name')!r}: unknown keys {sorted(unknown)}")
        for key in ("name", "file", "max_age_min"):
            if key not in entry:
                raise RegisterError(f"heartbeat {entry.get('name')!r}: missing {key!r}")
        limit = entry["max_age_min"]
        if isinstance(limit, bool) or not isinstance(limit, (int, float)) or limit <= 0:
            raise RegisterError(f"heartbeat {entry['name']!r}: max_age_min must be a positive number")
        heartbeats.append({
            "name": entry["name"],
            "file": (path.parent / entry["file"]),
            "max_age_min": limit,
            "active": parse_active(entry.get("active")),
        })

    timers = []
    for entry in data.get("timers", []):
        if not isinstance(entry, dict):
            raise RegisterError("each timer must be an object")
        unknown = set(entry) - TIMER_KEYS
        if unknown:
            raise RegisterError(f"timer {entry.get('what')!r}: unknown keys {sorted(unknown)}")
        for key in ("owner", "what"):
            if key not in entry:
                raise RegisterError(f"timer {entry.get('what')!r}: missing {key!r}")
        expires = entry.get("expires")
        if expires is not None:
            try:
                expires = datetime.date.fromisoformat(expires)
            except (TypeError, ValueError):
                raise RegisterError(f"timer {entry['what']!r}: bad expires {expires!r}, expected YYYY-MM-DD or null")
        timers.append({"owner": entry["owner"], "what": entry["what"], "expires": expires})
    return heartbeats, timers


def check(heartbeats, timers, now, warn_days=2):
    """Return a list of result dicts; each has kind, name, status, detail, problem."""
    results = []
    for beat in heartbeats:
        inside, since_open = window_state(now, beat["active"])
        try:
            age = (now.timestamp() - beat["file"].stat().st_mtime) / 60
        except OSError:
            age = None
        if not inside:
            status, problem = "quiet", False
            detail = "outside active hours"
        elif age is None:
            waited = since_open if since_open is not None else float("inf")
            problem = waited > beat["max_age_min"]
            status = "missing" if problem else "ok"
            detail = "no heartbeat file" if problem else "no heartbeat yet, window just opened"
        else:
            effective = age if since_open is None else min(age, since_open)
            problem = effective > beat["max_age_min"]
            status = "stale" if problem else "ok"
            detail = f"last beat {int(max(age, 0))} min ago, limit {beat['max_age_min']:g}"
        results.append({"kind": "heartbeat", "name": beat["name"], "status": status,
                        "detail": detail, "problem": problem})

    today = now.date()
    for timer in timers:
        name = f"{timer['owner']}: {timer['what']}"
        if timer["expires"] is None:
            results.append({"kind": "timer", "name": name, "status": "durable",
                            "detail": "does not expire", "problem": False})
            continue
        left = (timer["expires"] - today).days
        if left < 0:
            status, problem, detail = "expired", True, f"expired {timer['expires']}"
        elif left <= warn_days:
            status, problem, detail = "expiring", True, f"expires {timer['expires']} ({left}d left)"
        else:
            status, problem, detail = "ok", False, f"expires {timer['expires']} ({left}d left)"
        results.append({"kind": "timer", "name": name, "status": status,
                        "detail": detail, "problem": problem})
    return results


def beat(path, note="", now=None):
    now = now or datetime.datetime.now()
    path.parent.mkdir(parents=True, exist_ok=True)
    line = now.strftime("%Y-%m-%d %H:%M:%S") + (f" {note}" if note else "")
    path.write_text(line + "\n", encoding="utf-8")
    return line


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="heartbeat_check",
        description="Report stale session heartbeats and expiring timers.",
    )
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    ck = sub.add_parser("check", help="check a register")
    ck.add_argument("register", type=pathlib.Path)
    ck.add_argument("--warn-days", type=int, default=2,
                    help="report timers that expire within this many days (default 2)")
    ck.add_argument("--json", action="store_true")
    ck.add_argument("--now", default=None, help="pretend it is this local time (ISO), for testing")

    bt = sub.add_parser("beat", help="write a heartbeat file")
    bt.add_argument("file", type=pathlib.Path)
    bt.add_argument("note", nargs="*", help="optional one-line note, e.g. what the round found")

    args = ap.parse_args(argv)

    if args.cmd == "beat":
        try:
            print(beat(args.file, " ".join(args.note)))
        except OSError as exc:
            print(f"heartbeat_check: {exc}", file=sys.stderr)
            return 2
        return 0

    try:
        now = datetime.datetime.fromisoformat(args.now) if args.now else datetime.datetime.now()
    except ValueError:
        print(f"heartbeat_check: bad --now {args.now!r}", file=sys.stderr)
        return 2
    try:
        heartbeats, timers = load(args.register)
    except RegisterError as exc:
        print(f"heartbeat_check: {exc}", file=sys.stderr)
        return 2

    results = check(heartbeats, timers, now, warn_days=args.warn_days)
    problems = [r for r in results if r["problem"]]
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        for r in results:
            flag = "!!" if r["problem"] else "  "
            print(f"{flag} {r['kind']:<9} {r['status']:<8} {r['name']}  ({r['detail']})")
        print(f"{len(problems)} problem(s)" if problems else "all fine")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
