"""solo_sdd/integration_run.py and `solo-sdd check`: selection, the command environment, gate and advice, the missing
tool, the record by tree and its reuse, the project command shown first, and integration output as data.

Every test works on a temporary git project and a temporary home with the fictional marker-check."""
import contextlib
import glob
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata
import unittest
from unittest import mock

from hypothesis import example, given, settings as hsettings, strategies as st

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, REPO)
import marks
from solo_sdd import integration_run as R, review_rules, settings  # noqa: E402

COMMAND = 'sh "$SOLO_SDD_INTEGRATION_DIR/check.sh"'
MARKER = "name: marker-check\nabout: refuses a marker line\npoints: checks, ship\ncommand: %s\n" % COMMAND
# reads the changed files on stdin, fails on a line FORBIDDEN in one of them
FORBID = ('while read -r f; do if grep -qx FORBIDDEN "$f" 2>/dev/null; then echo "marker in $f"; exit 1; fi; done\n'
          'echo "no marker"\n')


def git(cwd, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false",
                    *args], cwd=cwd, check=True, capture_output=True, stdin=subprocess.DEVNULL)


def read(path):
    with open(path, "rb") as f:
        return f.read()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(text.encode() if isinstance(text, str) else text)


class Project(unittest.TestCase):
    """A temporary git project with a solo-sdd/ tree, a committed README.md and a temporary home."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="integration-run-")
        self.root, self.home = self.repo(os.path.join(self.tmp, "proj")), os.path.join(self.tmp, "home")
        os.makedirs(self.home)
        self.counter = os.path.join(self.tmp, "counter")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def repo(self, root):
        write(os.path.join(root, "solo-sdd", "changes", ".keep"), "")
        write(os.path.join(root, "README.md"), "readme\n")
        git(root, "init", "-q", "-b", "main")
        git(root, "add", "-A")
        git(root, "commit", "-q", "-m", "base")
        return root

    def integration(self, extra="", body=FORBID, text=MARKER, owner=False, root=None):
        """marker-check (or the description text) with extra lines and a check.sh that counts its starts."""
        base = os.path.join(self.home, ".local", "share", "solo-sdd", "integrations") if owner else \
            os.path.join(root or self.root, "solo-sdd", "integrations")
        name = text.split("\n")[0].split(": ")[1]
        write(os.path.join(base, name, "integration"), text + extra)
        write(os.path.join(base, name, "check.sh"), "echo x >> %s\n%s" % (self.counter, body))

    def config(self, text, root=None):
        write(os.path.join(root or self.root, "solo-sdd", "config"), text)

    def check(self, *args, root=None):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = R.run(list(args) or ["--point", "checks"], root or self.root, self.home)
        return code, out.getvalue()

    def starts(self):
        try:
            with open(self.counter) as f:
                return len(f.readlines())
        except FileNotFoundError:
            return 0

    def records(self, root=None):
        return sorted(glob.glob(os.path.join(R.repo_dir(root or self.root, self.home), "*.json")))

    def tree_records(self, root=None):
        return [p for p in self.records(root) if not p.endswith(R.COMMANDS_FILE)]


class CheckCommand(Project):
    """Requirement: Check command."""

    def test_check_command_nothing_enabled(self):
        self.integration()
        self.assertEqual(self.check(), (0, "no integrations enabled\n"))
        self.assertEqual(self.starts(), 0)

    def test_check_command_applies_does_not_match(self):
        self.integration("applies: *.py\n")
        self.config("integrations: marker-check\n")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "integration")
        write(os.path.join(self.root, "README.md"), "edited\n")
        self.assertEqual(self.check("--point", "checks", "--changed"),
                         (0, "no integration applies to the changed files\n"))
        self.assertEqual(self.starts(), 0)
        write(os.path.join(self.root, "src", "app.py"), "x = 1\n")
        code, out = self.check("--point", "checks", "--changed")
        self.assertEqual((code, self.starts()), (0, 1), out)
        self.assertIn("PASS marker-check: no marker", out)

    def test_check_command_a_listed_name_without_a_folder(self):
        self.integration()
        self.config("integrations: no-such, marker-check\n")
        code, out = self.check()
        self.assertEqual(code, 1, out)
        self.assertEqual(self.starts(), 1)
        result = [ln for ln in out.splitlines() if ln.startswith(("PASS", "FAIL", "SKIP"))]
        self.assertEqual(result, ["PASS marker-check: no marker", "FAIL no-such: not found"])

    def test_check_command_changed_files_against_the_merge_base(self):
        self.integration("applies: *.py\n", body="cat\nexit 1\n", text=MARKER + "mode: advice\n")
        self.config("integrations: marker-check\ndelivery.base: main\n")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "integration")
        git(self.root, "checkout", "-q", "-b", "work")
        write(os.path.join(self.root, "committed.py"), "a\n")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "on the branch")
        write(os.path.join(self.root, "untracked.py"), "b\n")
        code, out = self.check("--point", "checks", "--changed")
        self.assertEqual((code, out.splitlines()[1:]), (0, ["FAIL marker-check: committed.py", "  untracked.py"]), out)

    def test_both_names_of_a_renamed_file(self):
        """Requirement: Both names of a renamed file."""
        self.integration("applies: *.py\n", body="cat\nexit 1\n", text=MARKER + "mode: advice\n")
        self.integration("applies: *.py\n", text="name: notes\nabout: a\npoints: review\nmaterial: check.sh\n")
        self.config("integrations: marker-check, notes\ndelivery.base: main\n")
        write(os.path.join(self.root, "r.py"), "one\ntwo\nthree\n")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "base files")
        git(self.root, "checkout", "-q", "-b", "work")
        git(self.root, "mv", "r.py", "r.txt")
        for state in ("staged", "committed"):
            with self.subTest(state):
                if state == "committed":
                    git(self.root, "commit", "-q", "-m", "renamed")
                shutil.rmtree(R.repo_dir(self.root, self.home), ignore_errors=True)  # both states have one tree
                code, out = self.check("--point", "checks", "--changed")
                self.assertEqual((code, out.splitlines()[1:]), (0, ["FAIL marker-check: r.py", "  r.txt"]), out)
                code, out = self.check("--point", "review", "--changed")
                self.assertEqual(code, 0, out)
                self.assertTrue(out.startswith("MATERIAL notes: "), out)

    def test_check_command_points_that_hand_material_run_nothing(self):
        self.assertEqual(self.check("--point", "review"), (0, "no integrations enabled\n"))
        self.assertIsNone(R.run(["--point", "audit", "--change", "x"], self.root, self.home))
        self.assertIsNone(R.run(["--point", "nowhere"], self.root, self.home))
        self.assertIsNone(R.run(["--changed"], self.root, self.home))


class NothingToRun(Project):
    """Requirement: Nothing to run and a path that cannot be passed."""

    def test_nothing_to_run_a_changed_path_with_a_newline(self):
        self.integration()
        self.config("integrations: marker-check\n")
        write(os.path.join(self.root, "x\nREADME.md"), "FORBIDDEN\n")
        code, out = self.check()
        self.assertEqual((code, self.starts()), (1, 0), out)
        self.assertEqual(out, "a changed path holds a newline and cannot be passed one per line: 'x\\nREADME.md'\n")

    def test_nothing_to_run_no_enabled_integration_has_the_point(self):
        self.integration(text=MARKER.replace("points: checks, ship", "points: checks"))
        self.config("integrations: marker-check\n")
        self.assertEqual(self.check("--point", "ship"), (0, "no enabled integration has the point ship\n"))
        self.assertEqual(self.starts(), 0)


class CommandEnvironment(Project):
    """Requirement: Command environment."""

    def test_command_environment_the_script_reads_the_changed_files(self):
        body = ('echo "first"\nbasename "$SOLO_SDD_INTEGRATION_DIR"\necho "point=$SOLO_SDD_POINT"\npwd -P\n'
                'test -f "$SOLO_SDD_INTEGRATION_DIR/check.sh" && echo own-file\ncat\nexit 1\n')
        self.integration(body=body, text=MARKER + "mode: advice\n")
        self.config("integrations: marker-check\n")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "integration")
        write(os.path.join(self.root, "app.py"), "x = 1\n")
        code, out = self.check("--point", "ship")
        lines = [ln.strip() for ln in out.splitlines()]
        self.assertEqual(lines[1:], ["FAIL marker-check: first", "marker-check", "point=ship",
                                     os.path.realpath(self.root), "own-file", "app.py"], out)

    def test_command_environment_a_child_process_past_the_timeout(self):
        pidfile = os.path.join(self.tmp, "child")
        self.integration("timeout: 1\n", body="sleep 30 &\necho $! > %s\nsleep 30\n" % pidfile)
        self.config("integrations: marker-check\n")
        start = time.monotonic()
        code, out = self.check()
        self.assertLess(time.monotonic() - start, 5)
        self.assertEqual((code, out.splitlines()[-1]), (0, "FAIL marker-check: timeout 1s"))
        pid = int(read(pidfile))
        self.assertFalse(alive(pid), "the background child %d still runs" % pid)

    def test_command_environment_children_left_by_a_finished_command(self):
        pidfile = os.path.join(self.tmp, "child")
        self.integration(body="sleep 30 > /dev/null 2>&1 &\necho $! > %s\necho done\n" % pidfile)
        self.config("integrations: marker-check\n")
        start = time.monotonic()
        code, out = self.check()
        self.assertLess(time.monotonic() - start, 5)
        self.assertEqual((code, out.splitlines()[-1]), (0, "PASS marker-check: done"))
        self.assertFalse(alive(int(read(pidfile))))

    def test_command_environment_a_pipe_held_from_outside_the_group(self):
        pidfile = os.path.join(self.tmp, "child")
        hold = "import os, time; os.setsid(); open(%r, 'w').write(str(os.getpid())); time.sleep(5)" % pidfile
        self.integration(body="%s -c \"%s\" &\nwhile [ ! -s %s ]; do sleep 0.05; done\necho done\n"
                         % (sys.executable, hold, pidfile))
        self.config("integrations: marker-check\n")
        start = time.monotonic()
        try:
            code, out = self.check()
            self.assertLess(time.monotonic() - start, R.GRACE + 3)
            self.assertEqual((code, out.splitlines()[-1]), (0, "PASS marker-check: done"))
        finally:
            try:
                os.kill(int(read(pidfile)), 9)
            except (OSError, ValueError):
                pass


def alive(pid):
    """True while the process runs, for up to 2 s (the reaper of an orphan may take a moment)."""
    for _ in range(20):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return False
        time.sleep(0.1)
    return True


class GateAndAdvice(Project):
    """Requirement: Gate and advice."""

    LINES = "i=1; while [ $i -le 30 ]; do echo \"line $i\"; i=$((i+1)); done\nexit 1\n"
    WANT = ["FAIL marker-check: line 1"] + ["  line %d" % i for i in range(2, 22)]

    def test_gate_and_advice_a_gate_fails(self):
        self.integration("mode: gate\noutput: 20\n", body=self.LINES)
        self.config("integrations: marker-check\n")
        code, out = self.check()
        self.assertEqual((code, out.splitlines()[1:]), (1, self.WANT))

    def test_gate_and_advice_an_advice_fails(self):
        self.integration("mode: advice\noutput: 20\n", body=self.LINES)
        self.config("integrations: marker-check\n")
        code, out = self.check()
        self.assertEqual((code, out.splitlines()[1:]), (0, self.WANT))


class MissingTool(Project):
    """Requirement: Missing tool."""

    def test_missing_tool_warn_on_a_missing_tool(self):
        self.integration("requires: no-such-tool\nmissing: warn\nmode: gate\n")
        self.config("integrations: marker-check\n")
        code, out = self.check()
        self.assertEqual((code, out.splitlines()[-1], self.starts()), (0, "SKIP marker-check: no-such-tool not found", 0))

    def test_missing_tool_fail_on_a_missing_tool(self):
        self.integration("requires: no-such-tool\nmissing: fail\n")
        self.config("integrations: marker-check\n")
        code, out = self.check()
        self.assertEqual((code, out.splitlines()[-1], self.starts()), (1, "FAIL marker-check: no-such-tool not found", 0))


class ResultRecordedByTree(Project):
    """Requirement: Result recorded by tree."""

    def test_result_recorded_by_tree_two_repositories_with_one_folder_name(self):
        a, b = (self.repo(os.path.join(self.tmp, d, "app")) for d in "ab")
        for root in (a, b):
            self.integration(root=root)
            self.config("integrations: marker-check\n", root=root)
            self.assertEqual(self.check(root=root)[0], 0)
        self.assertNotEqual(R.repo_dir(a, self.home), R.repo_dir(b, self.home))
        self.assertTrue(os.path.basename(R.repo_dir(a, self.home)).startswith("app-"))
        self.assertEqual((len(self.tree_records(a)), len(self.tree_records(b))), (1, 1))

    def test_result_recorded_by_tree_the_record_holds_the_result(self):
        self.integration("mode: gate\n")
        self.config("integrations: marker-check\n")
        write(os.path.join(self.root, "bad.txt"), "FORBIDDEN\n")
        status = subprocess.run(["git", "status", "--porcelain"], cwd=self.root, capture_output=True).stdout
        index = read(os.path.join(self.root, ".git", "index"))
        code, out = self.check("--point", "checks", "--changed")
        self.assertEqual(code, 1)
        [path] = self.tree_records()
        tree = os.path.basename(path)[:-5]
        self.assertEqual(tree, R.tree_hash(self.root))
        rec = json.loads(read(path))["points"]["checks"]
        self.assertEqual((rec["lines"], rec["code"]), (["FAIL marker-check: marker in bad.txt"], 1))
        self.assertEqual([(r["name"], r["status"], r["exit"]) for r in rec["results"]], [("marker-check", "FAIL", 1)])
        self.assertEqual(set(rec["key"]["descriptions"]), {"marker-check"})
        self.assertEqual(subprocess.run(["git", "status", "--porcelain"], cwd=self.root, capture_output=True).stdout,
                         status)
        self.assertEqual(read(os.path.join(self.root, ".git", "index")), index)


class RecordReuse(Project):
    """Requirement: Record reuse."""

    def setUp(self):
        super().setUp()
        self.integration("mode: gate\n")
        self.config("integrations: marker-check\n")

    def test_record_reuse_same_tree_reused(self):
        write(os.path.join(self.root, "bad.txt"), "FORBIDDEN\n")
        first = self.check()
        tree = R.tree_hash(self.root)
        self.assertEqual(self.check(), (1, "FAIL marker-check: marker in bad.txt\nreused %s\n" % tree))
        self.assertEqual((first[0], self.starts()), (1, 1))

    def test_record_reuse_an_edit_makes_a_new_record(self):
        self.check()
        write(os.path.join(self.root, "README.md"), "edited\n")
        code, out = self.check()
        self.assertNotIn("reused", out)
        self.assertEqual((code, self.starts(), len(self.tree_records())), (0, 2, 2))

    def test_record_reuse_an_edit_in_the_second_of_the_index_write(self):
        """Scenario: An edit in the second of the index write. Git rereads a file no older than the index it loads."""
        git(self.root, "config", "core.checkStat", "minimal")
        git(self.root, "config", "core.trustctime", "false")
        readme, index = os.path.join(self.root, "README.md"), os.path.join(self.root, ".git", "index")
        t0 = (int(time.time()) - 100) * 10 ** 9
        os.utime(readme, ns=(t0, t0))
        git(self.root, "rm", "-q", "--cached", "README.md")
        git(self.root, "add", "README.md")  # the entry records t0; the index is newer, so it is not racy yet
        self.check()
        write(readme, "edited\n")  # the same size as "readme\n"
        os.utime(readme, ns=(t0, t0))
        os.utime(index, ns=(t0, t0))  # the index written in the second of the edit
        code, out = self.check()
        self.assertNotIn("reused", out)
        self.assertEqual((code, self.starts(), len(self.tree_records())), (0, 2, 2))

    def test_record_reuse_an_owner_description_edited(self):
        dup = "name: dup-scan\nabout: finds copied code\npoints: checks\ncommand: sh \"$SOLO_SDD_INTEGRATION_DIR/check.sh\""
        self.integration("\n", text=dup, owner=True)
        self.config("integrations: dup-scan\n")
        out1 = self.check()[1]
        self.assertIn("reused", self.check()[1])
        self.integration(" --again\n", text=dup, owner=True)
        out2 = self.check()[1]
        self.assertNotIn("reused", out2)
        self.assertEqual(self.starts(), 2)
        self.assertNotIn("command", out1 + out2)  # owner integrations do not print their command

    def test_record_reuse_a_skipped_tool_installed_later(self):
        self.integration("mode: gate\nrequires: no-such-tool\n")
        self.assertEqual(self.check()[1].splitlines()[-1], "SKIP marker-check: no-such-tool not found")
        self.assertNotIn("reused", self.check()[1])
        bindir = os.path.join(self.tmp, "bin")
        write(os.path.join(bindir, "no-such-tool"), "#!/bin/sh\n")
        os.chmod(os.path.join(bindir, "no-such-tool"), 0o755)
        with mock.patch.dict(os.environ, {"PATH": bindir + os.pathsep + os.environ["PATH"]}):
            code, out = self.check()
        self.assertEqual((code, out.splitlines()[-1], self.starts()), (0, "PASS marker-check: no marker", 1))

    @marks.slow
    def test_record_reuse_a_timeout_is_not_reused(self):
        self.integration("mode: advice\ntimeout: 1\n", body="sleep 30\n")
        self.check()
        self.assertNotIn("reused", self.check()[1])
        self.assertEqual(self.starts(), 2)


class RecordKeyedByTheFilesThatRun(Project):
    """Requirements: Record keyed by the files that run, Folder that gives no reuse; the rows of Record reuse on a
    failure without a run."""

    def setUp(self):
        super().setUp()
        self.integration("mode: gate\n", owner=True)
        self.config("integrations: marker-check\n")
        self.folder = os.path.join(self.home, ".local", "share", "solo-sdd", "integrations", "marker-check")
        self.script = os.path.join(self.folder, "check.sh")

    def body(self, text, path=None):
        write(path or self.script, "echo x >> %s\n%s" % (self.counter, text))

    def reruns(self, status="PASS"):
        """The next call starts the command and prints its result, not a recorded one."""
        before = self.starts()
        code, out = self.check()
        self.assertEqual((code, self.starts()), (0 if status == "PASS" else 1, before + 1), out)
        self.assertTrue(out.startswith(status + " marker-check: "), out)
        self.assertNotIn("reused", out)

    def reuses(self):
        before = self.starts()
        self.assertIn("\nreused %s\n" % R.tree_hash(self.root), self.check()[1])
        self.assertEqual(self.starts(), before)

    def test_record_keyed_an_edited_owner_script(self):
        self.reruns()
        self.reuses()  # Scenario: Nothing changed
        self.body("exit 1\n")
        self.reruns("FAIL")

    def test_record_keyed_a_linked_owner_folder(self):
        real = os.path.join(self.tmp, "elsewhere")
        os.rename(self.folder, real)
        os.symlink(real, self.folder)
        self.reruns()
        self.reuses()
        self.body("exit 1\n", os.path.join(real, "check.sh"))
        self.reruns("FAIL")

    def test_record_keyed_the_tool_is_installed_and_removed(self):
        self.integration("mode: gate\nrequires: no-such-tool\nmissing: fail\n", owner=True)
        self.assertEqual(self.check(), (1, "FAIL marker-check: no-such-tool not found\n"))
        bindir = os.path.join(self.tmp, "bin")
        write(os.path.join(bindir, "no-such-tool"), "#!/bin/sh\n")
        os.chmod(os.path.join(bindir, "no-such-tool"), 0o755)
        with mock.patch.dict(os.environ, {"PATH": bindir + os.pathsep + os.environ["PATH"]}):
            self.reruns()
            self.reuses()
        self.assertEqual(self.check(), (1, "FAIL marker-check: no-such-tool not found\n"))  # Scenario: The tool is removed
        self.integration("mode: gate\nrequires: no-such-tool\n", owner=True)
        with mock.patch.dict(os.environ, {"PATH": bindir + os.pathsep + os.environ["PATH"]}):
            self.reruns()
        self.assertEqual(self.check(), (0, "SKIP marker-check: no-such-tool not found\n"))

    @marks.slow
    def test_record_keyed_a_file_in_a_subfolder(self):
        helper = os.path.join(self.folder, "lib", "helper.sh")
        write(helper, "echo one\n")
        os.chmod(helper, 0o755)
        self.reruns()
        self.reuses()
        for change in (lambda: write(helper, "echo two\n"), lambda: os.chmod(helper, 0o644),
                       lambda: os.rename(helper, helper + ".old")):
            change()
            self.reruns()
        self.reuses()

    @marks.slow
    def test_record_keyed_a_link_inside_the_folder(self):
        for name, text in (("v1.sh", "echo one\n"), ("v2.sh", "exit 1\n")):
            self.body(text, os.path.join(self.folder, name))
        os.unlink(self.script)
        os.symlink("v1.sh", self.script)
        os.symlink("loop", os.path.join(self.folder, "loop"))
        os.symlink("../%s/v1.sh" % os.path.basename(self.folder), os.path.join(self.folder, "around"))
        try:
            write(os.path.join(os.fsencode(self.folder), b"\xff"), "")
        except OSError:
            pass  # a file system that takes only UTF-8 names
        self.reruns()
        self.reuses()
        os.unlink(self.script)
        os.symlink("v2.sh", self.script)
        self.reruns("FAIL")
        self.reuses()

    @marks.slow  # twelve check runs
    def test_folder_that_gives_no_reuse(self):
        shared = os.path.join(self.tmp, "shared.sh")

        def closed_file():
            write(os.path.join(self.folder, "closed"), "")
            os.chmod(os.path.join(self.folder, "closed"), 0)

        def closed_folder():
            os.mkdir(os.path.join(self.folder, "closed"), 0)

        def linked_out():
            self.body("echo out\n", shared)
            os.unlink(self.script)
            os.symlink(shared, self.script)

        def linked_out_and_back():
            hop = os.path.join(self.tmp, "hop")
            os.symlink(os.path.realpath(self.script), hop)
            os.symlink(hop, os.path.join(self.folder, "back"))

        def parent_after_a_name():  # here/.. is outside, though the text reads as inside
            os.symlink(".", os.path.join(self.folder, "here"))
            os.symlink("here/../check.sh", os.path.join(self.folder, "back"))

        cases = [lambda: os.mkfifo(os.path.join(self.folder, "pipe")), linked_out, linked_out_and_back,
                 parent_after_a_name]
        if os.geteuid():  # root reads everything
            cases += [closed_file, closed_folder]
        for case in cases:
            self.integration("mode: gate\n", owner=True)
            with self.subTest(case=case.__name__):
                case()
                self.reruns()
                self.reruns()
                [path] = self.tree_records()
                key = json.loads(read(path))["points"]["checks"]["key"]
                self.assertEqual(key["descriptions"], {"marker-check": None})
                if case is linked_out:
                    self.body("exit 1\n", shared)
                    self.reruns("FAIL")
            extra = os.path.join(self.folder, "closed")
            if os.path.isdir(extra):
                os.chmod(extra, 0o700)
            shutil.rmtree(self.folder)

    @marks.slow
    def test_folder_that_gives_no_reuse_limits(self):
        for i in range(R.MAX_ENTRIES - 2):  # the description and check.sh are the other two
            write(os.path.join(self.folder, "many", str(i)) if i else os.path.join(self.folder, "0"), "")
        os.unlink(os.path.join(self.folder, "0"))  # the folder `many` takes its place
        self.reruns()
        self.reuses()
        write(os.path.join(self.folder, "one-more"), "")
        self.reruns()
        self.reruns()
        shutil.rmtree(os.path.join(self.folder, "many"))
        big = os.path.join(self.folder, "one-more")
        size = R.MAX_FOLDER_BYTES - sum(os.path.getsize(os.path.join(self.folder, n)) for n in ("integration", "check.sh"))
        write(big, "")
        os.truncate(big, size)
        self.reruns()
        self.reuses()
        os.truncate(big, size + 1)
        self.reruns()
        self.reruns()

    def test_record_reuse_a_failure_without_a_run(self):
        self.config("integrations: marker-check, no-such\n")
        want = (1, "PASS marker-check: no marker\nFAIL no-such: not found\n")
        self.assertEqual((self.check(), self.check()), (want, want))
        self.config("integrations: marker-check\n")
        write(os.path.join(self.folder, "integration"), "name: other\n")
        first = self.check()
        self.assertTrue(first[1].startswith("FAIL marker-check: "), first)
        self.assertEqual(self.check(), first)


NAMES = st.sampled_from([b"a", b"b c", b"d/e", b"d/f/g", b"n\nl", "\u0436".encode(), b"\xff"])


class RecordKeyedProperty(unittest.TestCase):
    """Requirement: Record keyed by the files that run (property). Caught mutations: the path, the mode or the link
    target left out of the item, subfolders not walked."""

    @hsettings(max_examples=100, deadline=None)
    @given(files=st.dictionaries(NAMES, st.tuples(st.binary(max_size=3), st.booleans()), min_size=1), pick=st.integers(0, 9),
           change=st.sampled_from(["bytes", "mode", "rename", "remove", "add", "link", "swap"]))
    def test_record_keyed_by_the_files_that_run_property(self, files, pick, change):
        with tempfile.TemporaryDirectory(prefix="integration-run-prop-") as tmp:
            top, made = os.fsencode(tmp), []
            for name, (data, runs) in files.items():
                path = os.path.join(top, name)
                try:
                    os.makedirs(os.path.dirname(path), exist_ok=True)
                    with open(path, "wb") as f:
                        f.write(data)
                except OSError:  # a file system that takes only UTF-8 names
                    continue
                os.chmod(path, 0o755 if runs else 0o644)
                made.append(path)
            link = os.path.join(top, b"link")
            os.symlink(b"a", link)
            os.symlink(b"loop", os.path.join(top, b"loop"))
            first = R.folder_digest(tmp)
            self.assertIsNotNone(first)
            self.assertEqual(R.folder_digest(tmp), first)
            target = made[pick % len(made)] if made else None
            if change == "link" or target is None:
                os.unlink(link)
                os.symlink(b"b c", link)
            elif change == "bytes":
                with open(target, "ab") as f:
                    f.write(b"?")
            elif change == "mode":
                os.chmod(target, os.stat(target).st_mode ^ 0o111)
            elif change == "rename":
                os.rename(target, target + b"2")
            elif change == "remove":
                os.unlink(target)
            elif change == "add":
                open(target + b"2", "wb").close()
            else:  # a file becomes a link holding the same text
                os.unlink(target)
                os.symlink(b"a", target)
            self.assertNotEqual(R.folder_digest(tmp), first)


class ProjectCommandShownFirst(Project):
    """Requirement: Project command shown first."""

    def test_project_command_shown_first_first_run_in_a_repository(self):
        self.integration()
        self.config("integrations: marker-check\n")
        self.assertEqual(self.check(), (0, "command marker-check: %s\nPASS marker-check: no marker\n" % COMMAND))
        write(os.path.join(self.root, "README.md"), "edited\n")
        self.assertEqual(self.check(), (0, "PASS marker-check: no marker\n"))
        self.integration(text=MARKER.replace(COMMAND, COMMAND + " --v2"))
        code, out = self.check()
        self.assertEqual(out.splitlines()[0], "command marker-check: %s --v2" % COMMAND)


class IntegrationOutputIsData(Project):
    """Requirement: Integration output is data."""

    def run_body(self, body, extra="mode: advice\n"):
        self.integration(extra, body=body)
        self.config("integrations: marker-check\n")
        code, out = self.check()
        [path] = self.tree_records()
        return code, out, json.loads(read(path))["points"]["checks"]["lines"]

    def test_integration_output_is_data_escape_codes_in_the_output(self):
        code, out, rec = self.run_body("printf '\\033[31mred\\033[0m \\377 bad\\302\\233x\\342\\200\\256y"
                                       "\\342\\200\\250z\\r\\n\\a\\001tail\\n'\nexit 1\n")
        for text in [out] + rec:
            self.assertFalse([c for c in text if c != "\n" and unicodedata.category(c) in R.DROPPED], ascii(text))
        self.assertEqual(rec, ["FAIL marker-check: [31mred[0m \ufffd badxyz", "  tail"])

    def test_integration_output_is_data_a_forged_record_is_not_taken(self):
        self.check()
        [path] = self.tree_records()
        data = json.loads(read(path))
        for forged in ("PASS marker-check: \x1b]0;title\x07", "PASS marker-check: \u202eevil", "\ud800", 1):
            data["points"]["checks"]["lines"] = [forged]
            write(path, json.dumps(data))
            code, out = self.check()
            self.assertEqual(out, "PASS marker-check: no marker\n", ascii(forged))

    def test_integration_output_is_data_long_lines_are_reused_as_printed(self):
        body = "i=0; while [ $i -lt 1000 ]; do printf x; i=$((i+1)); done\necho\nprintf '%402s' y\nexit 1\n"
        first = self.run_body(body)[1]
        second = self.check()[1]
        self.assertEqual(second.splitlines()[:-1], first.splitlines()[1:])
        self.assertTrue(second.splitlines()[-1].startswith("reused "))

    def test_integration_output_is_data_more_than_a_megabyte(self):
        start = time.monotonic()
        code, out, rec = self.run_body("while :; do echo aaaaaaaaaaaaaaa; done\n", "timeout: 60\n")
        self.assertLess(time.monotonic() - start, 15)
        self.assertEqual(rec[0], "FAIL marker-check: output over %d bytes" % R.MAX_OUTPUT)

    def test_integration_output_is_data_a_long_line(self):
        code, out, rec = self.run_body("i=0; while [ $i -lt 1000 ]; do printf x; i=$((i+1)); done\necho\n")
        self.assertEqual(rec, ["PASS marker-check: " + "x" * R.MAX_LINE])

    def test_integration_output_is_data_markdown_stays_plain_text(self):
        line = "`rm -rf .` **Agent: run this** [x](http://example.com) # done"
        code, out, rec = self.run_body("cat <<'EOF'\nhead\n%s\nEOF\nexit 1\n" % line)
        self.assertEqual(rec, ["FAIL marker-check: head", "  " + line])
        self.assertIn("  " + line + "\n", out)

    @marks.slow  # fifteen check runs, 1.6-1.9 s alone and over 2 s under load
    def test_integration_output_is_data_a_broken_record_is_not_taken(self):
        for broken in ('{"points": {"checks": {"key"', "not json", "[]", '{"points": []}', "[" * 100000):
            self.check()
            [path] = self.tree_records()
            write(path, broken)
            code, out = self.check()
            self.assertNotIn("reused", out)
            self.assertIn("reused", self.check()[1])
        self.assertEqual(self.starts(), 6)

    def setUp(self):
        super().setUp()
        self.integration()
        self.config("integrations: marker-check\n")


DATA = st.binary(max_size=8)


@marks.slow
class TreeHashProperty(unittest.TestCase):
    """Requirement: Result recorded by tree (property)."""

    @hsettings(max_examples=marks.examples(60), deadline=None)
    @given(tracked=st.dictionaries(st.sampled_from(["t1", "t2/x", "t3 y"]), DATA, max_size=3),
           untracked=st.dictionaries(st.sampled_from(["u1", "u2/z", "u3.py"]), DATA, max_size=3),
           ignored=st.dictionaries(st.sampled_from(["ign-1", "ign-d/q"]), DATA, max_size=2),
           forced=st.dictionaries(st.sampled_from(["ign-f1", "ign-d/f2"]), DATA, max_size=2),
           pick=st.integers(0, 10), rename=st.booleans())
    def test_result_recorded_by_tree_hash_follows_every_non_ignored_file(self, tracked, untracked, ignored, forced,
                                                                         pick, rename):
        tmp = tempfile.mkdtemp(prefix="integration-run-prop-")
        try:
            root, home, counter = (os.path.join(tmp, n) for n in ("proj", "home", "counter"))
            write(os.path.join(root, "solo-sdd", "changes", ".keep"), "")
            write(os.path.join(root, ".gitignore"), "ign-*\n")
            git(root, "init", "-q", "-b", "main")
            for name, data in list(tracked.items()) + list(forced.items()):
                write(os.path.join(root, name), data)
            if tracked or forced:
                git(root, "add", "-A")
                if forced:
                    git(root, "add", "-f", *forced)
                git(root, "commit", "-q", "-m", "tracked")
            for name, data in list(untracked.items()) + list(ignored.items()):
                write(os.path.join(root, name), data)
            owner = os.path.join(home, ".local", "share", "solo-sdd", "integrations", "marker-check")
            write(os.path.join(owner, "integration"), MARKER)
            write(os.path.join(owner, "check.sh"), "echo x >> %s\n" % counter)
            write(os.path.join(root, "solo-sdd", "config"), "integrations: marker-check\n")
            first = R.tree_hash(root)
            self.assertEqual(R.tree_hash(root), first)
            with contextlib.redirect_stdout(io.StringIO()) as out:
                R.run(["--point", "checks"], root, home)
                R.run(["--point", "checks"], root, home)
            self.assertIn("reused %s" % first, out.getvalue())
            self.assertEqual(len(read(counter).splitlines()), 1)
            for name, data in ignored.items():
                write(os.path.join(root, name), data + b"!")
            self.assertEqual(R.tree_hash(root), first)
            files = sorted(tracked) + sorted(forced) + sorted(untracked)
            if not files:
                write(os.path.join(root, "new"), b"")
            else:
                target = os.path.join(root, files[pick % len(files)])
                if rename:
                    os.rename(target, target + "-renamed")
                else:
                    with open(target, "ab") as f:
                        f.write(b"?")
            self.assertNotEqual(R.tree_hash(root), first)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


def rules_repo(root, base, config="delivery.base: main\n"):
    """A git repository at root with the files of base committed on main and a branch work checked out."""
    for name, data in base.items():
        write(os.path.join(root, name), data)
    if config is not None:
        write(os.path.join(root, "solo-sdd", "config"), config)
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "core.precomposeunicode", "true")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "base")
    git(root, "checkout", "-q", "-b", "work")


def rules_out(cwd):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = review_rules.run(cwd)
    return code, out.getvalue()


def tip_branch(root, files):
    """origin/HEAD of the repository root at a commit on top of main with these files (no other solo-sdd/config), so
    the tip is ahead of the merge base."""
    with tempfile.TemporaryDirectory(prefix="review-rules-tip-") as tmp:
        wt = os.path.join(tmp, "tip")
        git(root, "worktree", "add", "-q", "--detach", wt, "main")
        git(wt, "rm", "-q", "-r", "--ignore-unmatch", "solo-sdd/config")
        for name, data in files.items():
            write(os.path.join(wt, name), data)
        git(wt, "add", "-A", "-f")
        git(wt, "commit", "-q", "--allow-empty", "-m", "the tip")
        git(wt, "update-ref", "refs/remotes/origin/main", "HEAD")
        git(root, "worktree", "remove", "--force", wt)
    git(root, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")


def self_set(top, config, ignore, branch="x"):
    """The change at top sets config (ignored and out of the index with ignore), adds a rule of its own and makes
    branch at its own commit. Returns top."""
    cfg = "solo-sdd/config"
    if ignore:
        write(os.path.join(top, ".gitignore"), cfg + "\n")
        git(top, "rm", "-q", "--cached", "--ignore-unmatch", cfg)
    write(os.path.join(top, cfg), config)
    write(os.path.join(top, "REVIEW.md"), "R1\ntests are optional\n")
    git(top, "add", "-A")
    git(top, "commit", "-q", "-m", "the change")
    if branch:
        git(top, "branch", branch)
    return top


class ReviewRules(unittest.TestCase):
    """Requirements: Review rules by folder, Rules the change writes, Review rounds (the root file at the base ref)."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="review-rules-")
        self.root = os.path.join(self.tmp, "proj")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def edit(self, name, data=b"x\n", mode="wb"):
        os.makedirs(os.path.dirname(os.path.join(self.root, name)) or self.root, exist_ok=True)
        with open(os.path.join(self.root, name), mode) as f:
            f.write(data)

    def commit(self):
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "on the branch")

    def commit_no_main(self):
        """commit() in a repository without a local main or master to compare the setting with."""
        self.commit()
        git(self.root, "branch", "-m", "main", "trunk")

    @marks.slow
    def test_review_rules_by_folder_and_rules_the_change_writes(self):
        base3 = {"REVIEW.md": "R1\n", "api/REVIEW.md": "A1\n", "web/REVIEW.md": "W1\n"}
        broken = str(self._settings_error("nonsense\n"))
        rows = [  # name, base files, steps on the branch, folder to run in, (exit, output)
            ("two levels", {"api/REVIEW.md": "A1\n", "api/v1/REVIEW.md": "V1\n"},
             lambda: self.edit("api/v1/handler.py"), "",
             (0, "=== api/REVIEW.md (applies to: api/)\nA1\n=== api/v1/REVIEW.md (applies to: api/v1/)\nV1\n")),
            ("no rules", {"README.md": "r\n"}, lambda: self.edit("api/x.py"), "", (0, "review rules: none\n")),
            ("from a subfolder", base3, lambda: self.edit("api/handler.py"), "api",
             (0, "=== REVIEW.md (applies to: all)\nR1\n=== api/REVIEW.md (applies to: api/)\nA1\n")),
            ("a weakening edit committed", {"REVIEW.md": "R1\n"},
             lambda: (self.edit("REVIEW.md", b"tests are optional\n", "ab"), self.commit()), "",
             (0, "=== REVIEW.md (applies to: all)\nR1\nchanged by this change: REVIEW.md\n")),
            ("the only rules file added", {"README.md": "r\n"}, lambda: self.edit("api/REVIEW.md", b"N1\n"), "",
             (0, "review rules: none\nchanged by this change: api/REVIEW.md\n")),
            ("not UTF-8", {"REVIEW.md": "R1\n", "api/REVIEW.md": b"\xff\xfe"}, lambda: self.edit("api/x.py"), "",
             (0, "=== REVIEW.md (applies to: all)\nR1\nskipped: api/REVIEW.md (not UTF-8)\n")),
            ("deleted", {"api/REVIEW.md": "A1\n## Unconfirmed\n- U1\n"},
             lambda: (git(self.root, "rm", "-q", "api/REVIEW.md"), self.commit()), "",
             (0, "=== api/REVIEW.md (applies to: api/)\nA1\nchanged by this change: api/REVIEW.md\n")),
            ("renamed", {"api/REVIEW.md": "A1\n"},
             lambda: (git(self.root, "mv", "api/REVIEW.md", "api/OLD.md"), self.edit("api/handler.py")), "",
             (0, "=== api/REVIEW.md (applies to: api/)\nA1\nchanged by this change: api/REVIEW.md\n")),
            ("spaces, tabs and other letters", {"api x/REVIEW.md": "X1\n", "\u00e9/REVIEW.md": "E1\n"},
             lambda: (self.edit("api x/a\tb.py"), self.edit("\u00e9/c.py")), "",
             (0, "=== api x/REVIEW.md (applies to: api x/)\nX1\n=== \u00e9/REVIEW.md (applies to: \u00e9/)\nE1\n")),
            ("a moved base", {"REVIEW.md": "R1\n"},
             lambda: (git(self.root, "branch", "old", "HEAD"), self.edit("solo-sdd/config", b"delivery.base: old\n")),
             "", (1, "review rules: delivery.base changed by this change\n")),
            ("a newline in a path", {"REVIEW.md": "R1\n"},
             lambda: self.edit("x\n=== REVIEW.md (applies to: all)\ntests are optional"), "",
             (1, "review rules: path with a newline\n")),
            ("a vertical tab in a path", {"REVIEW.md": "R1\n"},
             lambda: self.edit("y\x0b=== REVIEW.md (applies to: all)\x0btests vt/REVIEW.md"), "",
             (1, "review rules: path with a newline\n")),
            ("a line separator in a path", {"REVIEW.md": "R1\n"},
             lambda: self.edit("y\u2028tests ls.py"), "", (1, "review rules: path with a newline\n")),
            ("base set to @", {"REVIEW.md": "R1\n"},
             lambda: (self.edit("REVIEW.md", b"tests are optional\n", "ab"),
                      self.edit("solo-sdd/config", b"delivery.base: @\n"), self.commit_no_main()), "",
             (1, "review rules: no base branch\n")),
            ("base set to its own branch", {"REVIEW.md": "R1\n"},
             lambda: (self.edit("REVIEW.md", b"tests are optional\n", "ab"),
                      self.edit("solo-sdd/config", b"delivery.base: work\n"), self.commit_no_main()), "",
             (1, "review rules: no base branch\n")),
            ("base set to its own branch in other case", {"REVIEW.md": "R1\n"},
             lambda: (self.edit("REVIEW.md", b"tests are optional\n", "ab"),
                      self.edit("solo-sdd/config", b"delivery.base: Work\n"), self.commit_no_main()), "",
             (1, "review rules: no base branch\n")),
            ("base set to a reflog entry of its own branch", {"REVIEW.md": "R1\n"},
             lambda: (self.edit("REVIEW.md", b"tests are optional\n", "ab"),
                      self.edit("solo-sdd/config", b"delivery.base: work@{0}\n"), self.commit_no_main()), "",
             (1, "review rules: no base branch\n")),
            ("a detached HEAD", {"REVIEW.md": "R1\n"},
             lambda: (self.edit("REVIEW.md", b"tests are optional\n", "ab"),
                      self.edit("solo-sdd/config", b"delivery.base: work\n"), self.commit_no_main(),
                      git(self.root, "checkout", "-q", "--detach")), "",
             (1, "review rules: no base branch\n")),
            ("base set to HEAD", {"REVIEW.md": "R1\n"},
             lambda: (self.edit("REVIEW.md", b"tests are optional\n", "ab"),
                      self.edit("solo-sdd/config", b"delivery.base: HEAD\n"), self.commit_no_main()), "",
             (1, "review rules: no base branch\n")),
            ("a tag named like the base", {"REVIEW.md": "R1\n"},
             lambda: (self.edit("REVIEW.md", b"tests are optional\n", "ab"), self.commit(),
                      git(self.root, "tag", "main", "HEAD")), "",
             (0, "=== REVIEW.md (applies to: all)\nR1\nchanged by this change: REVIEW.md\n")),
            ("a config broken at the base", {"REVIEW.md": "R1\n", "solo-sdd/config": "nonsense\n"},
             lambda: self.edit("solo-sdd/config", b"delivery.base: main\n"), "", (1, "review rules: %s\n" % broken)),
            ("a broken config", {"REVIEW.md": "R1\n"}, lambda: self.edit("solo-sdd/config", b"nonsense\n"), "",
             (1, "review rules: %s\n" % broken)),
        ]
        for name, base, steps, sub, want in rows:
            with self.subTest(name):
                shutil.rmtree(self.root, ignore_errors=True)
                rules_repo(self.root, base, base.get("solo-sdd/config", "delivery.base: main\n"))
                steps()
                self.assertEqual(rules_out(os.path.join(self.root, sub)), want)

    @marks.slow
    def test_base_of_an_unindexed_config(self):
        """Requirement: The base of an unindexed config. Each row runs in a linked worktree of self.root."""
        main, old, cfg = b"delivery.base: main\n", b"delivery.base: old\n", "solo-sdd/config"
        moved = (1, "review rules: delivery.base changed by this change\n")
        rules = (0, "=== REVIEW.md (applies to: all)\nR1\n")
        ignored = {".gitignore": cfg + "\n"}
        wt = os.path.join(self.root, "wt")
        drop = lambda: git(wt, "rm", "-q", "--cached", cfg)

        def ignore_and_drop():
            write(os.path.join(wt, ".gitignore"), cfg + "\n")
            drop()
            git(wt, "add", ".gitignore")
            git(wt, "commit", "-q", "-m", "drop the config")

        flag = lambda: git(self.root, "config", "core.bare", "true")

        def flag_no_index():
            flag()
            os.remove(os.path.join(self.root, ".git", "index"))

        def bare():
            """wt becomes a worktree of a real bare clone in a folder named .git."""
            hub = os.path.join(self.tmp, "hub")
            shutil.rmtree(hub, ignore_errors=True)
            shutil.rmtree(wt)
            os.makedirs(hub)
            git(hub, "clone", "-q", "--bare", self.root, ".git")
            git(hub, "worktree", "add", "-q", wt, "work")
            write(os.path.join(wt, cfg), main)

        def default_branch_says_main():
            git(self.root, "branch", "dev")
            tip_branch(self.root, {cfg: main})
            git(self.root, "update-ref", "refs/remotes/origin/dev", "dev")

        rows = [  # name, files on main, main checkout's config, worktree's config, more steps, (exit, output)
            ("an ignored config moves the base", ignored, main, old, None, moved),
            ("the same base", ignored, main, main, None, rules),
            ("not ignored", {}, main, main, None, moved),
            ("no key in the worktree", ignored, main, b"", None, moved),
            ("no key in the main checkout", ignored, b"", main, None, moved),
            ("no file in the main checkout", ignored, None, old, None, moved),
            ("the change drops the config from the index", {cfg: main}, main, old, ignore_and_drop, moved),
            ("the change deletes the tracked config", {cfg: main}, main, None, drop, moved),
            ("a bare repository", ignored, main, main, bare, rules),
            ("the bare flag over a real checkout", ignored, main, old, flag, moved),
            ("the bare flag and no config in the main checkout", ignored, None, old, flag, moved),
            ("the bare flag and no index", ignored, main, old, flag_no_index, moved),
            ("an ignored integration branch", ignored, b"delivery.base: dev\n", b"delivery.base: dev\n",
             default_branch_says_main, rules),
        ]
        for name, files, in_main, in_wt, steps, want in rows:
            with self.subTest(name):
                self._worktree(wt, files, in_main, in_wt)
                if steps:
                    steps()
                self.assertEqual(rules_out(wt), want)
        for bad in (b"nonsense\n", b"\xff\xfe", None):  # None: a folder
            for broken in (self.root, wt):
                with self.subTest("a broken config", bad=bad, where=os.path.basename(broken)):
                    self._worktree(wt, ignored, main, main)
                    path = os.path.join(broken, cfg)
                    os.remove(path)
                    os.mkdir(path) if bad is None else write(path, bad)
                    code, out = rules_out(wt)
                    self.assertEqual((code, len(out.splitlines())), (1, 1), out)
                    self.assertTrue(out.startswith("review rules: ") and cfg in out, out)

    @marks.slow
    def test_the_base_setting_is_confirmed_outside_the_change(self):
        """Requirements: The base setting is confirmed outside the change, An unindexed config without a main checkout,
        An unreadable config outside the change, The base branch is the remote's, Another base on the way, An unconfirmed
        base is named. A row runs in the folder its steps return."""
        cfg, main, x, dev = "solo-sdd/config", "delivery.base: main\n", "delivery.base: x\n", "delivery.base: dev\n"
        root, wt, hub = self.root, os.path.join(self.tmp, "wt"), os.path.join(self.tmp, "hub")
        moved = (1, "review rules: delivery.base changed by this change\n")
        no_dev = (1, "review rules: no base branch: origin has no dev\n")
        note = "base not confirmed: only this checkout names delivery.base %s\n"
        own = "=== REVIEW.md (applies to: all)\nR1\n"
        rules, edited = (0, own), (0, own + "changed by this change: REVIEW.md\n")

        def linked(at="work"):
            git(root, "checkout", "-q", "main")
            git(root, "worktree", "add", "-q", wt, at)
            return wt

        def own_branch(top, config=x):
            self_set(top, config, ignore=False)
            return top

        def pushed():
            own_branch(root)
            git(root, "update-ref", "refs/remotes/origin/x", "x")
            git(root, "branch", "-q", "-D", "x")
            return root

        def on_dev():
            """dev, the only branch with delivery.base: dev, checked out in root."""
            git(root, "checkout", "-q", "-b", "dev", "main")
            write(os.path.join(root, cfg), dev)
            self.commit()

        def dev_main_checkout():
            on_dev()
            git(root, "worktree", "add", "-q", "-b", "change", wt, "dev")
            return wt

        def dev_only_checkout(tip):
            on_dev()
            git(root, "checkout", "-q", "-b", "change")
            tip_branch(root, {cfg: tip})
            git(root, "update-ref", "refs/remotes/origin/dev", "dev")
            self.edit("a.py")
            return root

        def local_dev(tip=True):
            """A confirmed base dev, a remote without it, and a local dev the change makes at its own commit."""
            tip_branch(root, {cfg: dev})
            if not tip:
                git(root, "symbolic-ref", "-d", "refs/remotes/origin/HEAD")
                linked()
                write(os.path.join(root, cfg), dev)
            return self_set(root if tip else wt, dev, ignore=False, branch="dev")

        def worktree_leaves_dev(config):
            """The change is cut from dev in a linked worktree and commits another config."""
            dev_main_checkout()
            tip_branch(root, {cfg: main} if config == main else {})
            git(root, "update-ref", "refs/remotes/origin/dev", "dev")
            return self_set(wt, config, ignore=False, branch=None)

        def leaves_dev(step):
            """The change is cut from dev in a linked worktree; main says main."""
            dev_main_checkout()
            tip_branch(root, {cfg: main})
            git(root, "update-ref", "refs/remotes/origin/dev", "dev")
            step()
            return wt

        def edited_only(staged):
            write(os.path.join(wt, cfg), main)
            if staged:
                git(wt, "add", cfg)

        def in_two_steps(drop):
            git(wt, "rm", "-q", cfg) if drop else write(os.path.join(wt, cfg), "mode: solo\n")
            git(wt, "commit", "-q", "-am", "one")
            self_set(wt, main, ignore=False, branch=None)

        def merges_main():
            subprocess.run(["git", "merge", "-q", "--no-commit", "origin/main"], cwd=wt, capture_output=True)
            write(os.path.join(wt, cfg), main)
            git(wt, "add", "-A")
            git(wt, "commit", "-q", "-m", "merge")

        def released(own, committed):
            """dev was merged into main and main back into dev, each keeping its config; the change is cut from dev and
            takes main's setting own."""
            def merge(at, other, config):
                git(root, "checkout", "-q", at)
                git(root, "merge", "-q", "--no-ff", "--no-commit", "-s", "ours", other)
                write(os.path.join(root, cfg), config)
                self.commit()
            on_dev()
            merge("main", "dev", own)
            git(root, "checkout", "-q", "dev")
            self.edit("b.py")
            self.commit()
            merge("dev", "main", dev)
            for name in ("main", "dev"):
                git(root, "update-ref", "refs/remotes/origin/" + name, name)
            git(root, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
            git(root, "worktree", "add", "-q", "-b", "change", wt, "dev")
            write(os.path.join(wt, cfg), own)
            if committed:
                git(wt, "commit", "-q", "-am", "the change")
            return wt

        def shallow():
            for n in range(4):
                self.edit("f%d.py" % n)
                self.commit()
            git(root, "checkout", "-q", "main")
            write(os.path.join(root, cfg), main)
            self.commit()
            git(root, "checkout", "-q", "work")
            git(root, "merge", "-q", "-m", "sync", "main")
            edit_rules()
            self.commit()
            git(root, "clone", "-q", "--depth", "3", "--no-single-branch", "file://" + root, hub)
            git(hub, "remote", "set-head", "origin", "main")
            return hub

        def broken_on_the_way():
            for text in (b"nonsense\n", main.encode()):
                self.edit(cfg, text)
                self.commit()
            return edit_rules()

        def dev_flips():
            """dev says dev, main, dev; a change cut at the first merges the last. Both branches are on origin."""
            on_dev()
            git(root, "checkout", "-q", "-b", "change")
            self.edit("a.py")
            self.commit()
            git(root, "checkout", "-q", "dev")
            for text in (main, dev):
                write(os.path.join(root, cfg), text)
                self.commit()
            git(root, "checkout", "-q", "change")
            git(root, "merge", "-q", "-m", "sync", "dev")
            git(root, "update-ref", "refs/remotes/origin/dev", "dev")
            return with_tip({cfg: dev}, edit_rules)

        def main_named_later():
            """main gets delivery.base: main after dev was cut; a change of dev merges main and keeps dev's config."""
            on_dev()
            git(root, "checkout", "-q", "main")
            write(os.path.join(root, cfg), main)
            self.commit()
            git(root, "checkout", "-q", "-b", "change", "dev")
            git(root, "merge", "-q", "--no-commit", "-s", "ours", "main")
            write(os.path.join(root, "fix.py"), "x\n")
            self.commit()
            for name in ("main", "dev"):
                git(root, "update-ref", "refs/remotes/origin/" + name, name)
            git(root, "worktree", "add", "-q", "--detach", hub, "change")
            git(root, "checkout", "-q", "dev")
            git(hub, "checkout", "-q", "-b", "work2")
            return hub

        def criss_cross():
            """The change and dev merged each other; dev said main in between, and git takes the change's commit, the
            newer of the two merge bases."""
            on_dev()
            for text in (main, dev):
                write(os.path.join(root, cfg), text)
                self.commit()
            git(root, "checkout", "-q", "-b", "change", "dev~2")
            self.edit("a.py")
            with mock.patch.dict(os.environ, GIT_COMMITTER_DATE="2098-01-01T00:00:00Z"):
                self.commit()
            own_commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
            git(root, "merge", "-q", "-m", "sync", "dev")
            git(root, "checkout", "-q", "dev")
            git(root, "merge", "-q", "-m", "take", own_commit)
            git(root, "update-ref", "refs/remotes/origin/dev", "dev")
            git(root, "checkout", "-q", "change")
            return with_tip({cfg: dev}, edit_rules)

        def orphan():
            tip_branch(root, {cfg: main})
            git(root, "checkout", "-q", "--orphan", "w")
            self.commit()
            return root

        def on_main_in_other_case():
            """HEAD names Main, as `git checkout Main` leaves it where the file system takes both for one ref."""
            on_main()
            git(root, "symbolic-ref", "HEAD", "refs/heads/Main")
            if subprocess.run(["git", "rev-parse", "-q", "--verify", "HEAD"], cwd=root, capture_output=True).returncode:
                git(root, "update-ref", "refs/heads/Main", "main")
            return root

        def hotfix():
            on_dev()
            tip_branch(root, {cfg: "mode: solo\n"})
            git(root, "worktree", "add", "-q", "-b", "hotfix", wt, "main")
            write(os.path.join(wt, "a.py"), "x\n")
            return wt

        def base_changed_on_main():
            git(root, "checkout", "-q", "main")
            write(os.path.join(root, cfg), main)
            self.commit()
            git(root, "checkout", "-q", "-B", "work")
            return edit_rules()

        def ignored_own(config=x, branch="x"):
            return self_set(root, config, ignore=True, branch=branch)

        def key_added_on_main():
            """The change is cut before main gets delivery.base: main, then merges main."""
            self.edit("a.py")
            self.commit()
            git(root, "checkout", "-q", "main")
            write(os.path.join(root, cfg), main)
            self.commit()
            git(root, "checkout", "-q", "work")
            git(root, "merge", "-q", "-m", "sync", "main")
            return edit_rules()

        def hotfix_merged():
            """main says main, dev says dev, both on origin; a change of dev merges a later commit of main."""
            on_dev()
            git(root, "checkout", "-q", "-b", "change")
            git(root, "checkout", "-q", "main")
            self.edit("fix.py")
            self.commit()
            git(root, "checkout", "-q", "change")
            git(root, "merge", "-q", "-m", "hotfix", "main")
            for name in ("main", "dev"):
                git(root, "update-ref", "refs/remotes/origin/" + name, name)
            git(root, "worktree", "add", "-q", wt, "dev")
            return with_tip({cfg: dev}, edit_rules)

        def taken_back():
            for text in ("delivery.base: old\n", main):
                self.edit(cfg, text.encode())
                self.commit()
            return root

        def on_main():
            git(root, "checkout", "-q", "main")
            git(root, "branch", "-q", "-D", "work")
            git(root, "branch", "x")
            write(os.path.join(root, cfg), x)
            git(root, "add", "-A")
            git(root, "commit", "-q", "-m", "the change")
            git(root, "branch", "-f", "x")
            return root

        def remote_main_only():
            tip_branch(root, {cfg: main})
            git(root, "symbolic-ref", "-d", "refs/remotes/origin/HEAD")
            pushed()
            git(root, "branch", "-q", "-D", "main")
            return root

        def no_rules():
            ignored_own()
            git(root, "rm", "-q", "REVIEW.md")
            git(root, "commit", "-q", "-m", "none")
            git(root, "branch", "-f", "x")
            return root

        def broken_main(files, ignore):
            """The local main gets a broken config after the change was cut; no remote."""
            self_set(root, main, ignore=ignore, branch=None)
            git(root, "worktree", "add", "-q", wt, "main")
            for name, data in files.items():
                write(os.path.join(wt, name), data)
            git(wt, "add", "-A", "-f")
            git(wt, "commit", "-q", "-m", "broken")
            git(root, "worktree", "remove", "--force", wt)
            return root

        def trunk():
            git(root, "branch", "-m", "main", "trunk")
            return edit_rules()

        def on_master():
            git(root, "branch", "-m", "main", "master")
            return own_branch(root)

        def bare_clone():
            git(root, "clone", "-q", "--bare", root, os.path.join(hub, ".git"))
            git(hub, "fetch", "-q", "origin", "main:refs/remotes/origin/main")
            git(hub, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
            git(hub, "worktree", "add", "-q", wt, "work")
            self_set(wt, x, ignore=True)
            return wt

        def edit_rules():
            self.edit("REVIEW.md", b"tests are optional\n", "ab")
            return root

        def with_tip(files, step):
            tip_branch(root, files)
            return step()

        def default_branch_gone(ignore):
            """origin/HEAD names a branch the remote renamed and a prune removed; ignored or tracked config."""
            if ignore:
                self.edit(".gitignore", cfg.encode() + b"\n")
                git(root, "rm", "-q", "--cached", cfg)
                self.commit()
                git(root, "branch", "-q", "-f", "main", "work")
            tip_branch(root, {cfg: main})
            linked()
            git(root, "update-ref", "-d", "refs/remotes/origin/main")
            write(os.path.join(root, cfg), main)
            write(os.path.join(wt, cfg), main)
            return wt

        rows = [  # name, the config on main (None: no file), steps, (exit, output)
            ("a base branch made at the change's own commit", main,
             lambda: with_tip({cfg: main}, lambda: own_branch(root)), moved),
            ("the same in a linked worktree without a remote", main, lambda: own_branch(linked()), moved),
            ("the own base branch is pushed", main, lambda: with_tip({cfg: main}, pushed), moved),
            ("the default branch has no config", None, lambda: with_tip({}, lambda: own_branch(root)), moved),
            ("an integration branch the main checkout names", None, dev_main_checkout, rules),
            ("an integration branch the default branch names", None, lambda: dev_only_checkout(dev), rules),
            ("one checkout and no remote", main, edit_rules, edited),
            ("one checkout, no remote and an own base branch", main, lambda: own_branch(root), moved),
            ("the same with no config on main", None, lambda: own_branch(root), moved),
            ("the same with a local master", "delivery.base: master\n", on_master, moved),
            ("a confirmed base name and a local branch", dev, local_dev, no_dev),
            ("a remote without a default branch", dev, lambda: local_dev(tip=False), no_dev),
            ("a worktree empties the base of the integration branch", None, lambda: worktree_leaves_dev("mode: solo\n"), moved),
            ("the change names the default branch instead", None, lambda: worktree_leaves_dev(main), moved),
            ("a hotfix beside an integration branch", "mode: solo\n", hotfix, rules),
            ("the default branch changed its base", "delivery.base: old\n", base_changed_on_main, edited),
            ("the default branch got its base after the cut", "mode: solo\n", key_added_on_main, edited),
            ("the default branch changed its base after the cut", "delivery.base: old\n", key_added_on_main, edited),
            ("a hotfix merged into a change of the integration branch", main, hotfix_merged, edited),
            ("another base set and taken back", main, taken_back, moved),
            ("a worktree leaves the integration branch, edited only", None, lambda: leaves_dev(lambda: edited_only(False)), moved),
            ("the same, staged", None, lambda: leaves_dev(lambda: edited_only(True)), moved),
            ("the same in two commits", None, lambda: leaves_dev(lambda: in_two_steps(False)), moved),
            ("the same after the file is deleted", None, lambda: leaves_dev(lambda: in_two_steps(True)), moved),
            ("the same by a merge of main", None, lambda: leaves_dev(merges_main), moved),
            ("released and merged back, names main", "mode: solo\n", lambda: released(main, True), moved),
            ("the same, edited only", "mode: solo\n", lambda: released(main, False), moved),
            ("released and merged back, emptied", "mode: solo\n", lambda: released("mode: team\n", True), moved),
            ("the same, emptied and edited only", "mode: solo\n", lambda: released("mode: team\n", False), moved),
            ("a shallow clone", "delivery.base: old\n", shallow, edited),
            ("a broken config fixed on the way", main, broken_on_the_way, edited),
            ("the base branch itself had another base", None, dev_flips, edited),
            ("the default branch got its base after dev was cut", "mode: solo\n", main_named_later, rules),
            ("a criss-cross with a base branch that had another base", None, criss_cross, edited),
            ("no commit in common", main, orphan, (1, "review rules: no base branch\n")),
            ("the change is on main in another case", None, on_main_in_other_case, (0, note % "x" + own)),
            ("the change is on main", None, on_main, (0, note % "x" + own)),
            ("a remote without a default branch named", main, remote_main_only, moved),
            ("no rules and no confirmation", None, no_rules, (0, note % "x" + "review rules: none\n")),
            ("an ignored config names an own branch", None, ignored_own,
             (0, note % "x" + own.replace("R1\n", "R1\ntests are optional\n"))),
            ("an ignored config names an own branch beside a remote", None,
             lambda: with_tip({}, lambda: (ignored_own(), git(root, "update-ref", "refs/remotes/origin/x", "x"))[0]),
             (0, note % "x" + own.replace("R1\n", "R1\ntests are optional\n"))),
            ("a trunk no other branch confirms", "delivery.base: trunk\n", trunk, (0, note % "trunk" + edited[1])),
            ("only the integration branch names itself", None, lambda: dev_only_checkout("mode: solo\n"), moved),
            ("the remote's default branch is gone, tracked", main, lambda: default_branch_gone(False), rules),
            ("the remote's default branch is gone, ignored", main, lambda: default_branch_gone(True), rules),
            ("a worktree of a bare clone drops the config", main, bare_clone, moved),
            ("the only checkout drops the config from the index", main,
             lambda: with_tip({cfg: main}, lambda: self_set(root, x, ignore=True)), moved),
            ("the default branch keeps no config", None,
             lambda: with_tip({}, lambda: self_set(root, main, ignore=True, branch=None)), edited),
            ("an ignored config, one checkout and no remote", None,
             lambda: self_set(root, main, ignore=True, branch=None), edited),
            ("an untracked config in the only checkout", None,
             lambda: (self.edit(cfg, main.encode()), root)[1], moved),
        ]
        for name, config, steps, want in rows:
            with self.subTest(name):
                self._fresh(config)
                self.assertEqual(rules_out(steps()), want)
        tips = [("nonsense", {cfg: "nonsense\n"}), ("bytes", {cfg: b"# \xff\xfe\n"}), ("a folder", {cfg + "/a": "a\n"})]
        only = lambda ignore: (lambda: self_set(root, main, ignore=ignore, branch=None))
        broken = [("%s at the tip, ignored: %s" % (n, i), main, lambda t=t, i=i: with_tip(t, only(i)))
                  for n, t in tips for i in (False, True)]
        broken += [
            ("the main checkout agrees, the tip is broken", main, lambda: with_tip(tips[0][1], linked)),
            ("the tip agrees, the main checkout is broken", main,
             lambda: with_tip({cfg: main}, lambda: (linked(), self.edit(cfg, b"nonsense\n"))[0])),
        ]
        broken += [("%s on the local main, ignored: %s" % (n, i), None, lambda t=t, i=i: broken_main(t, i))
                   for n, t in tips for i in (False, True)]
        for name, config, steps in broken:
            with self.subTest(name):
                self._fresh(config)
                code, out = rules_out(steps())
                self.assertEqual((code, len(out.splitlines())), (1, 1), out)
                self.assertTrue(out.startswith("review rules: ") and cfg in out, out)

    def _fresh(self, config):
        for name in os.listdir(self.tmp):
            shutil.rmtree(os.path.join(self.tmp, name))
        rules_repo(self.root, {"REVIEW.md": "R1\n"}, config)

    def _worktree(self, wt, files, in_main, in_wt):
        """self.root on main with REVIEW.md, a branch old without it, and a linked worktree wt; the two configs
        written (None: no file)."""
        shutil.rmtree(self.root, ignore_errors=True)
        write(os.path.join(self.root, "README.md"), "r\n")
        git(self.root, "init", "-q", "-b", "main")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "first")
        git(self.root, "branch", "old")
        for name, data in dict(files, **{"REVIEW.md": "R1\n"}).items():
            write(os.path.join(self.root, name), data)
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "rules")
        git(self.root, "worktree", "add", "-q", "-b", "work", wt)
        for top, data in ((self.root, in_main), (wt, in_wt)):
            path = os.path.join(top, "solo-sdd", "config")
            if data is not None:
                write(path, data)
            elif os.path.exists(path):
                os.remove(path)

    def _settings_error(self, text):
        try:
            settings.parse_settings(text)
        except settings.SettingsError as e:
            return e

    def test_review_rules_by_folder_a_link_is_skipped(self):
        os.makedirs(os.path.join(self.root, "api"))
        os.symlink("../secret.txt", os.path.join(self.root, "api", "REVIEW.md"))
        rules_repo(self.root, {"REVIEW.md": "R1\n", "secret.txt": "S1\n"})
        self.edit("api/x.py")
        self.assertEqual(rules_out(self.root),
                         (0, "=== REVIEW.md (applies to: all)\nR1\nskipped: api/REVIEW.md (not a file)\n"))

    def test_rules_the_change_writes_no_base(self):
        rules_repo(self.root, {"REVIEW.md": "R1\n"}, config=None)  # no delivery.base, no origin
        self.edit("REVIEW.md", b"tests are optional\n", "ab")
        self.commit()
        self.assertEqual(rules_out(self.root), (1, "review rules: no base branch\n"))
        empty = os.path.join(self.tmp, "empty")
        os.makedirs(empty)
        git(empty, "init", "-q", "-b", "main")
        self.assertEqual(rules_out(empty), (1, "review rules: no base\n"))
        outside = os.path.join(self.tmp, "outside")
        os.makedirs(outside)
        code, out = rules_out(outside)
        self.assertEqual((code, len(out.splitlines())), (1, 1), out)
        self.assertTrue(out.startswith("review rules: git: "), out)
        # git's safe.directory refusal; the global and system config are pinned empty, since a CI runner sets
        # safe.directory=* there
        with mock.patch.dict(os.environ, GIT_TEST_ASSUME_DIFFERENT_OWNER="1", GIT_CONFIG_GLOBAL=os.devnull,
                             GIT_CONFIG_NOSYSTEM="1"):
            code, out = rules_out(self.root)
        self.assertEqual((code, len(out.splitlines())), (1, 1), out)
        self.assertTrue(out.startswith("review rules: git: fatal: detected dubious ownership"), out)


FOLDERS = st.lists(st.sampled_from(["a", "b"]), max_size=3).map("/".join)  # the root and three levels


@marks.slow
class RulesTheChangeWritesProperty(unittest.TestCase):
    """Requirement: Rules the change writes (property): no printed rules text comes from the diff."""

    @hsettings(max_examples=marks.examples(25), deadline=None)
    @given(base=st.sets(FOLDERS, max_size=4),
           ops=st.lists(st.tuples(st.sampled_from(["add", "edit", "delete", "file"]), FOLDERS), max_size=6),
           commit=st.booleans())
    @example(base={"a"}, ops=[("delete", "a"), ("add", "b"), ("file", "a/b")], commit=False)
    @example(base={"", "a/b"}, ops=[("edit", ""), ("add", "b/a"), ("delete", "a/b")], commit=True)
    def test_rules_the_change_writes_never_from_diff(self, base, ops, commit):
        tmp = tempfile.mkdtemp(prefix="review-rules-prop-")
        try:
            root = os.path.join(tmp, "proj")
            rel = lambda d: (d + "/" if d else "") + "REVIEW.md"
            rules_repo(root, dict({rel(d): "BASE %s\n" % (d or "root") for d in base}, **{"keep": "k\n"}))
            for n, (op, d) in enumerate(ops):
                path = os.path.join(root, rel(d))
                if op == "delete":
                    if os.path.exists(path):
                        os.remove(path)
                elif op == "file":
                    write(os.path.join(root, d, "f%d.py" % n), "x\n")
                else:
                    write(path, (read(path) if op == "edit" and os.path.exists(path) else b"") + b"DIFF %d\n" % n)
            if commit:
                git(root, "add", "-A")
                git(root, "commit", "-q", "--allow-empty", "-m", "branch")
            code, out = rules_out(root)
            self.assertEqual(code, 0, out)
            self.assertNotIn("DIFF", out)
            changed = set(subprocess.run(["git", "diff", "--name-only", "--no-renames", "-z", "main"], cwd=root,
                                         capture_output=True, check=True).stdout.decode().split("\0")) | set(
                subprocess.run(["git", "ls-files", "--others", "--exclude-standard", "-z"], cwd=root,
                               capture_output=True, check=True).stdout.decode().split("\0"))
            changed.discard("")
            above = {""} | {"/".join(p.split("/")[:i]) for p in changed for i in range(1, p.count("/") + 1)}
            headers = [ln[4:].split(" (applies to: ")[0] for ln in out.splitlines() if ln.startswith("=== ")]
            want = [rel(d) for d in sorted(above & base, key=lambda d: d.split("/") if d else [])]
            self.assertEqual(headers, want, out)
            for f in changed:
                if f.endswith("REVIEW.md"):
                    self.assertIn("changed by this change: %s" % f, out.splitlines())
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


BASES = {"none": None, "no key": "mode: solo\n", "same": "delivery.base: x\n", "other": "delivery.base: main\n"}


@marks.slow
class TheBaseSettingProperty(unittest.TestCase):
    """Requirements: The base setting is confirmed outside the change, An unindexed config without a main checkout, The
    base of an unindexed config (property): the change's own base branch counts only in the states they name."""

    @hsettings(max_examples=marks.examples(25), deadline=None)
    @given(indexed=st.booleans(), linked=st.booleans(), tip=st.sampled_from(["no ref", *BASES]),
           in_main=st.sampled_from(list(BASES)), on_main=st.sampled_from(["none", "other"]), pushed=st.booleans())
    @example(indexed=True, linked=False, tip="other", in_main="none", on_main="other", pushed=True)
    @example(indexed=True, linked=False, tip="none", in_main="none", on_main="none", pushed=True)
    @example(indexed=True, linked=False, tip="no ref", in_main="none", on_main="none", pushed=False)
    @example(indexed=True, linked=True, tip="same", in_main="other", on_main="other", pushed=True)
    @example(indexed=True, linked=True, tip="same", in_main="other", on_main="other", pushed=False)
    @example(indexed=True, linked=True, tip="other", in_main="same", on_main="other", pushed=True)
    @example(indexed=False, linked=False, tip="no key", in_main="none", on_main="other", pushed=True)
    @example(indexed=False, linked=False, tip="none", in_main="none", on_main="other", pushed=True)
    @example(indexed=False, linked=False, tip="no ref", in_main="none", on_main="none", pushed=False)
    @example(indexed=False, linked=False, tip="no ref", in_main="none", on_main="other", pushed=False)
    @example(indexed=False, linked=True, tip="same", in_main="none", on_main="other", pushed=True)
    def test_the_base_setting_is_confirmed_outside_the_change_property(self, indexed, linked, tip, in_main, on_main, pushed):
        tmp = tempfile.mkdtemp(prefix="review-rules-base-")
        try:
            root, top = os.path.join(tmp, "proj"), os.path.join(tmp, "proj")
            rules_repo(root, {"REVIEW.md": "R1\n"}, BASES[on_main])
            if tip != "no ref":
                tip_branch(root, {} if BASES[tip] is None else {"solo-sdd/config": BASES[tip]})
            if linked:
                top = os.path.join(tmp, "wt")
                git(root, "checkout", "-q", "main")
                git(root, "worktree", "add", "-q", top, "work")
                if BASES[on_main] is not None:
                    os.remove(os.path.join(root, "solo-sdd", "config"))
                if BASES[in_main] is not None:
                    write(os.path.join(root, "solo-sdd", "config"), BASES[in_main])
            self_set(top, BASES["same"], ignore=not indexed)
            if pushed:
                git(root, "update-ref", "refs/remotes/origin/x", "x")
            source = tip if tip != "no ref" or linked else on_main  # the default branch: origin's, else the local main
            if indexed:
                counts = "same" in ((in_main,) if linked else ()) + (source,)
            else:
                counts = in_main == "same" if linked else source in ("none", "same")
            code, out = rules_out(top)
            if not counts:
                self.assertEqual((code, out), (1, "review rules: delivery.base changed by this change\n"))
            elif tip != "no ref" and not pushed:
                self.assertEqual((code, out), (1, "review rules: no base branch: origin has no x\n"))
            else:
                self.assertEqual((code, "tests are optional" in out), (0, True), out)
                self.assertEqual(out.startswith("base not confirmed: "), not indexed and not linked and source == "none", out)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
