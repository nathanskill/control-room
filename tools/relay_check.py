#!/usr/bin/env python3
"""relay_check: find relay notes in an outbox that nobody has delivered yet.

Sessions that cannot (or should not) message each other directly write a note into a
shared outbox directory. The dispatcher delivers each note and marks it. This script
lists the notes that have no mark, so "I wrote it down" cannot quietly become
"nobody ever read it".

File format (Markdown):

    # content -> support-desk          <- optional title and preamble
    To: support-desk                   <- optional default recipient

    ## 1. Reply for the refund question <- every level-2 heading starts one note
    ...text...
    Relayed 13:25 (dispatcher)         <- the mark: a line that starts with
                                          "Relayed", "Delivered" or "已转" and
                                          contains a time (HH:MM)

A file without any level-2 heading is one note. A mark in the preamble covers the
whole file. Headings and marks inside code fences are ignored.

Usage:
    relay_check.py list OUTBOX_DIR [--older-than MIN] [--json]
    relay_check.py mark FILE LINE [--by NAME]

Exit codes for `list`: 0 nothing pending, 1 something pending, 2 usage or I/O error.
Standard library only.
"""
import argparse
import datetime
import json
import os
import pathlib
import re
import sys
import tempfile

__version__ = "0.1.0"

MARK = re.compile(
    r"^\s*(?:[-*>]\s*)?\**\s*(?:relayed|delivered|已转)(?![A-Za-z]).*?\d{1,2}[:：]\d{2}",
    re.IGNORECASE,
)
HEADING = re.compile(r"^##\s+(.*\S)\s*$")
FENCE = re.compile(r"^\s*(```|~~~)")
TO = re.compile(r"^\s*(?:[-*]\s*)?\**\s*(?:to|给)\**\s*[:：]\s*(.+?)\s*$", re.IGNORECASE)


class Note:
    def __init__(self, path, line, title):
        self.path = path
        self.line = line          # 1-based line where the note starts
        self.end = line           # 1-based last line of the note (inclusive)
        self.title = title
        self.to = None
        self.relayed = False

    def as_dict(self, age_min):
        return {
            "file": str(self.path),
            "line": self.line,
            "title": self.title,
            "to": self.to,
            "age_min": age_min,
        }


def parse(path, text):
    """Split one outbox file into notes. Returns a list of Note."""
    lines = text.splitlines()
    in_fence = False
    preamble_to = None
    preamble_relayed = False
    notes = []
    current = None
    first_title = None

    for number, raw in enumerate(lines, start=1):
        if FENCE.match(raw):
            in_fence = not in_fence
            if current:
                current.end = number
            continue
        if in_fence:
            if current:
                current.end = number
            continue

        heading = HEADING.match(raw)
        if heading:
            current = Note(path, number, heading.group(1))
            notes.append(current)
            continue

        if first_title is None and raw.startswith("# "):
            first_title = raw[2:].strip()

        to = TO.match(raw)
        if current is None:
            if to and preamble_to is None:
                preamble_to = to.group(1)
            if MARK.match(raw):
                preamble_relayed = True
        else:
            if raw.strip():
                current.end = number
            if to and current.to is None:
                current.to = to.group(1)
            if MARK.match(raw):
                current.relayed = True

    if not notes:
        if not text.strip():
            return []
        whole = Note(path, 1, first_title or path.name)
        whole.end = max(len(lines), 1)
        whole.to = preamble_to
        whole.relayed = preamble_relayed
        return [whole]

    for note in notes:
        if note.to is None:
            note.to = preamble_to
        if preamble_relayed:
            note.relayed = True
    return notes


def outbox_files(outbox):
    return sorted(
        p for p in outbox.iterdir()
        if p.is_file() and p.suffix.lower() == ".md" and not p.name.startswith(".")
    )


def pending(outbox, now=None, older_than_min=0):
    """Return [(Note, age_min)] for notes without a mark, oldest file first."""
    now = now if now is not None else datetime.datetime.now().timestamp()
    found = []
    for path in outbox_files(outbox):
        age_min = max(0, int((now - path.stat().st_mtime) // 60))
        if age_min < older_than_min:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for note in parse(path, text):
            if not note.relayed:
                found.append((note, age_min))
    found.sort(key=lambda item: (-item[1], str(item[0].path), item[0].line))
    return found


def fmt_age(minutes):
    if minutes < 60:
        return f"{minutes}m"
    hours, rest = divmod(minutes, 60)
    if hours < 48:
        return f"{hours}h{rest:02d}m"
    return f"{hours // 24}d{hours % 24}h"


def mark(path, line, by=None, when=None):
    """Append a 'Relayed' line to the note that starts at `line`. Returns the mark text."""
    text = path.read_text(encoding="utf-8")
    notes = parse(path, text)
    target = next((n for n in notes if n.line == line), None)
    if target is None:
        starts = ", ".join(str(n.line) for n in notes) or "none"
        raise ValueError(f"no note starts at line {line} in {path} (notes start at: {starts})")
    if target.relayed:
        raise ValueError(f"the note at {path}:{line} is already marked")
    when = when or datetime.datetime.now()
    stamp = f"Relayed {when:%Y-%m-%d %H:%M}" + (f" ({by})" if by else "")
    lines = text.split("\n")
    lines[target.end:target.end] = ["", stamp]
    handle, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".relay_check.")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as out:
            out.write("\n".join(lines))
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise
    return stamp


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="relay_check",
        description="List relay notes that have not been delivered, or mark one as delivered.",
    )
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    ls = sub.add_parser("list", help="list notes without a 'Relayed HH:MM' mark")
    ls.add_argument("outbox", type=pathlib.Path)
    ls.add_argument("--older-than", type=int, default=0, metavar="MIN",
                    help="only files last modified at least MIN minutes ago")
    ls.add_argument("--json", action="store_true")

    mk = sub.add_parser("mark", help="append a 'Relayed' line to one note")
    mk.add_argument("file", type=pathlib.Path)
    mk.add_argument("line", type=int, help="line number where the note starts (from `list`)")
    mk.add_argument("--by", default=None, help="who delivered it")

    args = ap.parse_args(argv)

    if args.cmd == "list":
        if not args.outbox.is_dir():
            print(f"relay_check: not a directory: {args.outbox}", file=sys.stderr)
            return 2
        try:
            found = pending(args.outbox, older_than_min=args.older_than)
        except OSError as exc:
            print(f"relay_check: {exc}", file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps([n.as_dict(age) for n, age in found], ensure_ascii=False, indent=2))
        elif not found:
            print("nothing pending")
        else:
            for note, age in found:
                to = note.to or "?"
                print(f"{note.path}:{note.line}  [{fmt_age(age)}]  to={to}  {note.title}")
            print(f"{len(found)} pending")
        return 1 if found else 0

    try:
        stamp = mark(args.file, args.line, by=args.by)
    except (OSError, ValueError) as exc:
        print(f"relay_check: {exc}", file=sys.stderr)
        return 2
    print(f"{args.file}:{args.line}  {stamp}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
