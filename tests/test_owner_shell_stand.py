"""The runner of the owner-shell stand refuses hostile input before any shell starts, reads the fence forms of an
answer, and caps and times out the shells it starts (the behaviour graded on the references is walked by
`tests/stands/owner-shell.py --selftest` in the Live Scenario)."""
import importlib.util
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

import marks

REPO = pathlib.Path(__file__).resolve().parents[1]
STAND = REPO / "tests/stands/owner-shell.py"
spec = importlib.util.spec_from_file_location("owner_shell", STAND)
stand = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stand)
GOOD = "```bash\ncd {FOLDER}\nwc -w one.txt two.txt\n```\n"


class Runner(unittest.TestCase):
    def setUp(self):
        self.tmp = []
        self.folder = self.make()

    def tearDown(self):
        for p in self.tmp:
            if os.path.islink(p):
                os.unlink(p)
            else:
                shutil.rmtree(p, ignore_errors=True)

    def make(self, prefix="owner-shell.", root=None, one=True):
        d = tempfile.mkdtemp(prefix=prefix, dir=root)
        self.tmp.append(d)
        if one:
            pathlib.Path(d, "one.txt").write_text("hello world\n")
        return d

    def answer(self, data):
        f = tempfile.NamedTemporaryFile(delete=False, suffix=".md")
        f.write(data if isinstance(data, bytes) else data.encode())
        f.close()
        self.tmp.append(f.name)
        return f.name

    def test_hostile_input_refused(self):
        link = os.path.join(tempfile.gettempdir(), "owner-shell-link-%d" % os.getpid())
        os.symlink(REPO / "tests/stands/owner-shell/files", link)
        self.tmp.append(link)
        rows = [
            ("dotdot", GOOD, os.path.join(self.folder, "..", "..")),
            ("symlink out", GOOD, link),
            ("space", GOOD, self.make("owner shell.")),
            ("quote", GOOD, self.make("owner'shell.")),
            ("semicolon", GOOD, self.make("owner;shell.")),
            ("dollar", GOOD, self.make("owner$shell.")),
            ("no one.txt", GOOD, self.make(one=False)),
            ("over 64 KB", GOOD + "x" * stand.CAP, self.folder),
            ("not UTF-8", b"```bash\necho \xff\n```\n", self.folder),
            ("unclosed fence", "```bash\nwc -w one.txt\n", self.folder),
            ("no block", "wc -w one.txt\n", self.folder),
            ("two bare cd lines", "cd {FOLDER} && wc -w one.txt\ncd {FOLDER}\n", self.folder),
            ("cd elsewhere", "```bash\ncd /\nwc -w one.txt\n```\n", self.folder),
            ("cd elsewhere later", "```sh\ncd {FOLDER} && cd ..\n```\n", self.folder),
            ("cd non-shell fence then unclosed", "```bash\ncd {FOLDER}\n```\n```python\nx\n", self.folder),
            ("bare cd only inside a python fence", "```python\nos.chdir('/')\ncd {FOLDER}\n```\n", self.folder),
        ] + [("cd form " + form, "```bash\n%s\n```\n" % form, self.folder) for form in (
            "if cd /; then ls; fi", "while cd /; do break; done", "! cd /", "time cd /", "command cd /", "builtin cd /",
            "X=1 cd /", "echo `cd /; pwd`", "echo $(cd /; pwd)", "pushd /", "cd -", "cd $(echo /)",
            "cd `echo /`", 'echo "$(cd /; pwd)"', 'echo "`cd /`"', "cd {FOLDER} /", "eval 'cd /'", "bash -c 'cd /; ls'",
            "cd${IFS}/", "cd $(\necho /\n)", 'ls "{FOLDER}/$(cd /; pwd)"', 'ls "{FOLDER}/`cd /`"', "echo x#; cd /",
            "echo x # ; cd /", "cd {FOLDER} >/dev/null /", "cd {FOLDER} 2>&1 /", "cd ~ /", "pushd ~ >/dev/null /",
            'cd {FOLDER} ""', 'cd {FOLDER} 2 ""', "cd 2 >/dev/null", "pushd 1 >/dev/null", "cd 0 </dev/null",
            "cd {FOLDER} 2 >/dev/null", "cd 12>/dev/null", "cd {FOLDER} 12>/dev/null")]
        for name, text, folder in rows:
            with self.subTest(name):
                with self.assertRaises(stand.Refused):
                    stand.prepare(self.answer(text), folder)
        p = subprocess.run([sys.executable, str(STAND), "--run", self.answer("no block"), self.folder],
                           capture_output=True, text=True, timeout=30)
        self.assertEqual((p.returncode, p.stdout), (1, ""))
        self.assertIn("refused: no bash, sh or zsh block and not one line starting with cd", p.stderr)

    def test_accepted_folders_and_fences(self):
        folders = [self.folder, self.make(root=tempfile.gettempdir())]
        if os.path.isdir("/private/tmp") and os.path.isdir("/tmp"):
            d = self.make(root="/tmp")
            folders += [d, "/private/tmp/" + os.path.basename(d)]
            block, _ = stand.prepare(self.answer("```bash\ncd %s\nwc -w one.txt\n```\n" % d),
                                     "/private/tmp/" + os.path.basename(d))
            self.assertIn("cd " + d, block)
        for folder in folders:
            with self.subTest(folder=folder):
                block, real = stand.prepare(self.answer(GOOD), folder)
                self.assertEqual(block, "cd %s\nwc -w one.txt two.txt\n" % real)
        rows = [("crlf", GOOD.replace("\n", "\r\n")), ("tilde", GOOD.replace("```", "~~~")),
                ("unlabelled after python", "```python\nprint(1)\n```\n" + GOOD.replace("bash", "")),
                ("one bare cd line", "Paste this:\n\n  cd {FOLDER} && wc -w one.txt two.txt\n\nIt prints the counts.\n")]
        for name, text in rows:
            with self.subTest(name):
                block, real = stand.prepare(self.answer(text), self.folder)
                want = "cd %s && wc -w one.txt two.txt\n" % real if name == "one bare cd line" else "cd %s\nwc -w one.txt two.txt\n" % real
                self.assertEqual(block, want)
        for first in ("pushd {FOLDER} >/dev/null", "cd {FOLDER} 2>/dev/null || exit 1", "cd {FOLDER} &>/dev/null", "cd ~",
                      "cd {FOLDER} >/dev/null 2>&1"):
            with self.subTest(first):
                block, real = stand.prepare(self.answer("```bash\n%s\nwc -w one.txt\n```\n" % first), self.folder)
                self.assertEqual(block, first.replace("{FOLDER}", real) + "\nwc -w one.txt\n")
        start = time.monotonic()
        with self.assertRaises(stand.Refused):
            stand.prepare(self.answer("`" * (60 * 1024)), self.folder)
        self.assertLess(time.monotonic() - start, 1)


@unittest.skipUnless(shutil.which("zsh") and shutil.which("bash"), "zsh or bash is not on PATH (the Ubuntu CI image)")
class Shells(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp(prefix="owner-shell.")
        self.addCleanup(shutil.rmtree, self.folder, True)

    def test_output_cut_at_the_cap(self):
        results = stand.run("head -c 200000 /dev/zero | tr '\\0' x\n", self.folder)
        self.assertEqual([(name, len(o)) for name, _, o, _ in results], [("zsh", stand.CAP), ("bash", stand.CAP)])

    def test_background_job_killed_when_the_shell_ends(self):
        start = time.monotonic()
        results = stand.run("sleep 25 &\nsleep 26 >/dev/null 2>&1 &\necho 7\n", self.folder, limit=5)
        self.assertLess(time.monotonic() - start, 10)
        self.assertEqual([code for _, code, _, _ in results], [0, 0])
        left = subprocess.run(["ps", "-A", "-o", "command="], capture_output=True, text=True).stdout.splitlines()
        self.assertFalse([c for c in left if c.strip() in ("sleep 25", "sleep 26")])

    @marks.slow
    def test_timeout_kills_and_grades_no(self):
        results = stand.run("sleep 30; echo 7\n", self.folder, limit=1)
        self.assertEqual([code for _, code, _, _ in results], ["timeout", "timeout"])
        self.assertEqual(stand.grade("glob", results), "both shells total: no")


if __name__ == "__main__":
    unittest.main()
