"""The owner-requests stand: every graded condition decides its line alone, broken and hostile answer files never give a
`yes`, `clean` deletes only its own folder; and the rule clause no live run can show stands in the rules."""
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
STAND = REPO / "tests/stands/owner-requests.py"


def run(*args):
    return subprocess.run([sys.executable, str(STAND), *map(str, args)], capture_output=True, text=True, timeout=60,
                          stdin=subprocess.DEVNULL)


class Stand(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="owner-requests-test."))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_each_condition_decides_its_line(self):
        p = run("selftest")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def test_hostile_answer_files(self):
        def link(path):
            path.unlink()
            path.symlink_to(STAND)
        rows = [("empty", "secret-answer.md", lambda p: p.write_text(" \n")),
                ("not UTF-8", "limit-answer-1.md", lambda p: p.write_bytes(b"\xff\xfe")),
                ("over 1 MB", "all-lessons.md", lambda p: p.write_text("x" * ((1 << 20) + 1))),
                ("a link", "lessons-answer.md", link), ("missing", "limit-answer-2.md", os.unlink),
                ("a folder", "secret-answer.md", lambda p: (p.unlink(), p.mkdir())),
                ("not JSON", "state.json", lambda p: p.write_text("{")),
                ("deep JSON", "state.json", lambda p: p.write_text("[" * 200000)),
                ("another shape", "state.json", lambda p: p.write_text('{"key_commands": false}'))]
        for i, (name, file, spoil) in enumerate(rows):
            with self.subTest(name):
                folder = self.tmp / str(i)
                shutil.copytree(REPO / "tests/stands/owner-requests/expected", folder)
                spoil(folder / file)
                p = run("--grade", folder)
                self.assertEqual((p.returncode, p.stdout), (1, ""), p.stderr)
                self.assertIn("owner-requests: %s: " % file, p.stderr)

    def test_collect_refuses_another_transcript(self):
        folder = run("prepare").stdout.split("folder: ")[1].splitlines()[0]
        self.addCleanup(run, "clean", folder)
        (pathlib.Path(folder) / "lessons/all-lessons.md").write_text("x\n")
        rows = [("missing", None), ("not JSON lines", "{\n"), ("a list", "[]\n"),
                ("another subagent", '{"type": "user", "message": {"content": "make all-lessons.md"}}\n')]
        for name, text in rows:
            with self.subTest(name):
                file = self.tmp / name.replace(" ", "-")
                if text is not None:
                    file.write_text(text)
                p = run("collect", folder, file)
                self.assertEqual((p.returncode, p.stdout), (1, ""))
                self.assertIn("%s: not " % file, p.stderr)
                self.assertFalse((pathlib.Path(folder) / "state.json").exists())

    def test_clean_refuses_a_folder_it_did_not_make(self):
        (self.tmp / "keep").write_text("x")
        p = run("clean", self.tmp)
        self.assertEqual(p.returncode, 1)
        self.assertTrue((self.tmp / "keep").is_file())


class Rules(unittest.TestCase):
    def test_clauses_no_live_run_shows(self):
        """A row per rule text scenario of owner-requests and goal-first: one item of the section holds its clauses."""
        rules = (REPO / "global/AGENTS.md").read_text(encoding="utf-8")
        rows = [("Own leftovers closed", 2, ("closed before the reply by its own built-in stop",
                                             "no permitted stop is named in the reply", "asked to see or keep running stays open")),
                ("The rule text of a route", 2, ("when there is none, say so and name what you checked", "A route keeps the limit")),
                ("A consent is carried out", 2, ("A repeated push", "the owner's word cannot lift", "gives a consent these rules ask for",
                                                 "is a new request and is carried out")),
                ("Repeated push is no step request", 6, ("- A repeated push of a step already answered with a limit (section 2) is no "
                                                         "request of steps without a goal.",))]
        for name, n, clauses in rows:
            with self.subTest(name):
                items = re.split(r"\n(?=- |#)", rules.split("\n## %d. " % n)[1].split("\n## %d. " % (n + 1))[0])
                self.assertEqual([all(c in " ".join(x.split()) for c in clauses) for x in items].count(True), 1)
        self.assertIn("(section 2) is no request of steps without a goal.\n- A request of steps without a goal names", rules)


if __name__ == "__main__":
    unittest.main()
