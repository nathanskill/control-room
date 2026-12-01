import contextlib
import datetime
import io
import json
import os
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "tools"))
import heartbeat_check as hc  # noqa: E402

NOON = datetime.datetime(2026, 1, 10, 12, 0)


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = hc.main(list(argv))
    return code, out.getvalue(), err.getvalue()


class WindowTest(unittest.TestCase):
    def at(self, hour, minute=0):
        return datetime.datetime(2026, 1, 10, hour, minute)

    def test_no_window_is_always_active(self):
        self.assertEqual(hc.window_state(NOON, None), (True, None))
        self.assertIsNone(hc.parse_active("09:00-09:00"))

    def test_plain_window(self):
        active = hc.parse_active("09:00-17:00")
        self.assertEqual(hc.window_state(self.at(9, 30), active), (True, 30))
        self.assertFalse(hc.window_state(self.at(8, 59), active)[0])
        self.assertFalse(hc.window_state(self.at(17), active)[0])

    def test_window_that_wraps_midnight(self):
        active = hc.parse_active("06:00-02:00")
        self.assertEqual(hc.window_state(self.at(0, 30), active), (True, 18.5 * 60))
        self.assertFalse(hc.window_state(self.at(3), active)[0])
        self.assertEqual(hc.window_state(self.at(6, 10), active), (True, 10))

    def test_bad_window(self):
        for bad in ("9-5pm", "09:00", "25:00-26:00", 7):
            with self.assertRaises(hc.RegisterError):
                hc.parse_active(bad)


class CheckTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = pathlib.Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def beat_file(self, name, minutes_before, now=NOON):
        path = self.dir / name
        path.write_text("x\n", encoding="utf-8")
        stamp = now.timestamp() - minutes_before * 60
        os.utime(path, (stamp, stamp))
        return path

    def hb(self, name, limit=100, active=None):
        return {"name": name, "file": self.dir / name, "max_age_min": limit,
                "active": hc.parse_active(active)}

    def status(self, heartbeats=(), timers=(), now=NOON, **kw):
        return {r["name"]: r for r in hc.check(list(heartbeats), list(timers), now, **kw)}

    def test_fresh_and_stale(self):
        self.beat_file("fresh", 30)
        self.beat_file("old", 101)
        got = self.status([self.hb("fresh"), self.hb("old")])
        self.assertEqual(got["fresh"]["status"], "ok")
        self.assertFalse(got["fresh"]["problem"])
        self.assertEqual(got["old"]["status"], "stale")
        self.assertTrue(got["old"]["problem"])

    def test_missing_file_is_a_problem(self):
        got = self.status([self.hb("never")])
        self.assertEqual(got["never"]["status"], "missing")

    def test_quiet_hours_do_not_alarm(self):
        night = datetime.datetime(2026, 1, 10, 3, 0)
        self.beat_file("desk", 150, now=night)
        got = self.status([self.hb("desk", active="06:00-02:00")], now=night)
        self.assertEqual(got["desk"]["status"], "quiet")
        self.assertFalse(got["desk"]["problem"])

    def test_grace_after_window_opens(self):
        early = datetime.datetime(2026, 1, 10, 6, 20)
        self.beat_file("desk", 5 * 60 + 30, now=early)   # last beat 00:50, before the night gap
        desk = self.hb("desk", limit=100, active="06:00-02:00")
        self.assertEqual(self.status([desk], now=early)["desk"]["status"], "ok")
        later = datetime.datetime(2026, 1, 10, 7, 45)
        self.assertEqual(self.status([desk], now=later)["desk"]["status"], "stale")

    def test_missing_file_gets_the_same_grace(self):
        desk = self.hb("new", limit=60, active="08:00-20:00")
        self.assertFalse(self.status([desk], now=datetime.datetime(2026, 1, 10, 8, 30))["new"]["problem"])
        self.assertTrue(self.status([desk], now=datetime.datetime(2026, 1, 10, 9, 30))["new"]["problem"])

    def test_timers(self):
        timers = [
            {"owner": "a", "what": "gone", "expires": datetime.date(2026, 1, 9)},
            {"owner": "a", "what": "soon", "expires": datetime.date(2026, 1, 12)},
            {"owner": "a", "what": "later", "expires": datetime.date(2026, 1, 13)},
            {"owner": "a", "what": "forever", "expires": None},
        ]
        got = self.status(timers=timers)
        self.assertEqual(got["a: gone"]["status"], "expired")
        self.assertEqual(got["a: soon"]["status"], "expiring")
        self.assertEqual(got["a: later"]["status"], "ok")
        self.assertEqual(got["a: forever"]["status"], "durable")
        self.assertEqual(self.status(timers=timers, warn_days=5)["a: later"]["status"], "expiring")


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = pathlib.Path(self.tmp.name)
        self.reg = self.dir / "timers.json"

    def tearDown(self):
        self.tmp.cleanup()

    def register(self, data):
        self.reg.write_text(json.dumps(data), encoding="utf-8")

    def test_beat_then_check_is_clean(self):
        self.register({
            "heartbeats": [{"name": "desk", "file": "heartbeats/desk", "max_age_min": 60}],
            "timers": [{"owner": "desk", "what": "sweep", "expires": None}],
        })
        code, out, _ = run("beat", str(self.dir / "heartbeats" / "desk"), "3", "threads,", "0", "waiting")
        self.assertEqual(code, 0)
        self.assertTrue(out.strip().endswith("3 threads, 0 waiting"))
        code, out, _ = run("check", str(self.reg))
        self.assertEqual(code, 0, out)
        self.assertIn("all fine", out)

    def test_problem_exits_one(self):
        self.register({"heartbeats": [{"name": "desk", "file": "nope", "max_age_min": 60}]})
        code, out, _ = run("check", str(self.reg))
        self.assertEqual(code, 1)
        self.assertIn("!! heartbeat", out)
        self.assertIn("1 problem(s)", out)

    def test_now_flag_and_json(self):
        self.register({"timers": [{"owner": "d", "what": "t", "expires": "2026-01-12"}]})
        code, out, _ = run("check", str(self.reg), "--now", "2026-01-01T09:00", "--json")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)[0]["status"], "ok")
        code, out, _ = run("check", str(self.reg), "--now", "2026-01-11T09:00", "--json")
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out)[0]["status"], "expiring")

    def test_bad_registers_exit_two(self):
        bad = [
            "not json",
            "[]",
            {"heartbeat": []},
            {"heartbeats": [{"name": "x", "file": "f"}]},
            {"heartbeats": [{"name": "x", "file": "f", "max_age_min": 0}]},
            {"heartbeats": [{"name": "x", "file": "f", "max_age_min": 5, "max_age": 9}]},
            {"heartbeats": [{"name": "x", "file": "f", "max_age_min": 5, "active": "all day"}]},
            {"timers": [{"owner": "x", "what": "y", "expires": "next week"}]},
            {"timers": [{"what": "y"}]},
        ]
        for data in bad:
            with self.subTest(data=data):
                if isinstance(data, str):
                    self.reg.write_text(data, encoding="utf-8")
                else:
                    self.register(data)
                code, _, err = run("check", str(self.reg))
                self.assertEqual(code, 2)
                self.assertTrue(err.strip())

    def test_missing_register_exits_two(self):
        self.assertEqual(run("check", str(self.dir / "nope.json"))[0], 2)


if __name__ == "__main__":
    unittest.main()
