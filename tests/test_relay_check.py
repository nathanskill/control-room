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
import relay_check as rc  # noqa: E402


def notes(text):
    return rc.parse(pathlib.Path("x.md"), text)


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = rc.main(list(argv))
    return code, out.getvalue(), err.getvalue()


class ParseTest(unittest.TestCase):
    def test_sections_and_marks(self):
        text = (
            "# content -> support-desk\n"
            "To: support-desk\n"
            "\n"
            "## 1. Refund reply\n"
            "Say this.\n"
            "\n"
            "Relayed 13:25 (dispatcher)\n"
            "\n"
            "## 2. Correction\n"
            "The banner is final.\n"
        )
        found = notes(text)
        self.assertEqual([n.title for n in found], ["1. Refund reply", "2. Correction"])
        self.assertEqual([n.relayed for n in found], [True, False])
        self.assertEqual([n.line for n in found], [4, 9])
        self.assertEqual(found[1].to, "support-desk")

    def test_note_level_recipient_wins(self):
        found = notes("To: ops\n\n## a\nTo: storefront\nbody\n\n## b\nbody\n")
        self.assertEqual([n.to for n in found], ["storefront", "ops"])

    def test_file_without_headings_is_one_note(self):
        found = notes("# For ops\nTo: ops\nPlease rotate the log.\n")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].title, "For ops")
        self.assertEqual(found[0].to, "ops")
        self.assertFalse(found[0].relayed)

    def test_preamble_mark_covers_whole_file(self):
        found = notes("# batch\nRelayed 2026-01-05 09:07\n\n## a\nx\n\n## b\ny\n")
        self.assertTrue(all(n.relayed for n in found))

    def test_mark_needs_a_time(self):
        self.assertFalse(notes("## a\nRelayed, I think\n")[0].relayed)
        self.assertFalse(notes("## a\nNot relayed yet, due 14:00\n")[0].relayed)
        self.assertTrue(notes("## a\n- **Delivered** 9:05\n")[0].relayed)

    def test_chinese_mark_and_recipient(self):
        found = notes("给：运维\n\n## 一\n正文\n已转 13:25（调度代转）\n\n## 二\n正文\n")
        self.assertEqual([n.relayed for n in found], [True, False])
        self.assertEqual(found[1].to, "运维")

    def test_code_fences_are_ignored(self):
        text = (
            "## 1. Paste this to the customer\n"
            "```\n"
            "## not a heading\n"
            "Relayed 10:00\n"
            "```\n"
        )
        found = notes(text)
        self.assertEqual(len(found), 1)
        self.assertFalse(found[0].relayed)
        self.assertEqual(found[0].end, 5)

    def test_empty_file_has_no_notes(self):
        self.assertEqual(notes(" \n\n"), [])


class ListTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.box = pathlib.Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, text, age_min=0):
        path = self.box / name
        path.write_text(text, encoding="utf-8")
        if age_min:
            stamp = datetime.datetime.now().timestamp() - age_min * 60
            os.utime(path, (stamp, stamp))
        return path

    def test_empty_outbox_exits_zero(self):
        code, out, _ = run("list", str(self.box))
        self.assertEqual(code, 0)
        self.assertIn("nothing pending", out)

    def test_pending_exits_one_and_lists_oldest_first(self):
        self.write("new.md", "To: ops\n\n## fresh\nx\n", age_min=5)
        self.write("old.md", "To: storefront\n\n## stale\nx\n", age_min=200)
        self.write("done.md", "## done\nx\nRelayed 08:00\n", age_min=300)
        code, out, _ = run("list", str(self.box))
        self.assertEqual(code, 1)
        lines = out.strip().splitlines()
        self.assertIn("old.md:3", lines[0])
        self.assertIn("to=storefront", lines[0])
        self.assertIn("[3h20m]", lines[0])
        self.assertIn("new.md:3", lines[1])
        self.assertEqual(lines[-1], "2 pending")
        self.assertNotIn("done.md", out)

    def test_older_than_filters_recent_files(self):
        self.write("new.md", "## fresh\nx\n", age_min=5)
        code, out, _ = run("list", str(self.box), "--older-than", "60")
        self.assertEqual(code, 0)
        self.write("old.md", "## stale\nx\n", age_min=90)
        code, out, _ = run("list", str(self.box), "--older-than", "60")
        self.assertEqual(code, 1)
        self.assertIn("old.md", out)
        self.assertNotIn("new.md", out)

    def test_json_output(self):
        self.write("a.md", "To: ops\n\n## one\nx\n", age_min=10)
        code, out, _ = run("list", str(self.box), "--json")
        self.assertEqual(code, 1)
        data = json.loads(out)
        self.assertEqual(data[0]["to"], "ops")
        self.assertEqual(data[0]["line"], 3)
        self.assertEqual(data[0]["title"], "one")

    def test_non_markdown_hidden_and_subdirs_skipped(self):
        self.write("notes.txt", "## x\n")
        self.write(".draft.md", "## x\n")
        (self.box / "attachments").mkdir()
        (self.box / "attachments" / "deep.md").write_text("## x\n", encoding="utf-8")
        code, _, _ = run("list", str(self.box))
        self.assertEqual(code, 0)

    def test_missing_directory_exits_two(self):
        code, _, err = run("list", str(self.box / "nope"))
        self.assertEqual(code, 2)
        self.assertIn("not a directory", err)


class MarkTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = pathlib.Path(self.tmp.name) / "a.md"

    def tearDown(self):
        self.tmp.cleanup()

    def test_mark_then_list_is_clean(self):
        self.path.write_text("To: ops\n\n## one\nbody\n\n## two\nbody\n", encoding="utf-8")
        code, out, _ = run("mark", str(self.path), "3", "--by", "dispatcher")
        self.assertEqual(code, 0)
        self.assertIn("Relayed", out)
        text = self.path.read_text(encoding="utf-8")
        self.assertRegex(text, r"## one\nbody\n\nRelayed \d{4}-\d\d-\d\d \d\d:\d\d \(dispatcher\)\n\n## two")
        found = rc.parse(self.path, text)
        self.assertEqual([n.relayed for n in found], [True, False])
        run("mark", str(self.path), str(found[1].line))
        code, _, _ = run("list", self.tmp.name)
        self.assertEqual(code, 0)

    def test_mark_goes_after_a_closing_fence(self):
        self.path.write_text("## one\n```\npaste me\n```\n", encoding="utf-8")
        rc.mark(self.path, 1, when=datetime.datetime(2026, 1, 5, 9, 7))
        self.assertEqual(self.path.read_text(encoding="utf-8"),
                         "## one\n```\npaste me\n```\n\nRelayed 2026-01-05 09:07\n")

    def test_mark_wrong_line_exits_two(self):
        self.path.write_text("## one\nbody\n", encoding="utf-8")
        code, _, err = run("mark", str(self.path), "2")
        self.assertEqual(code, 2)
        self.assertIn("notes start at: 1", err)

    def test_mark_twice_is_refused(self):
        self.path.write_text("## one\nbody\n", encoding="utf-8")
        self.assertEqual(run("mark", str(self.path), "1")[0], 0)
        before = self.path.read_text(encoding="utf-8")
        self.assertEqual(run("mark", str(self.path), "1")[0], 2)
        self.assertEqual(self.path.read_text(encoding="utf-8"), before)


if __name__ == "__main__":
    unittest.main()
