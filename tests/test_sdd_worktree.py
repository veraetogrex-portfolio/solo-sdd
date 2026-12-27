"""Checks sdd_worktree.py: ignored artifacts between the main folder and a worktree."""
import contextlib
import importlib.util
import io
import os
import pathlib
import shutil
import subprocess
import time
import unittest
from unittest import mock
import marks
import shared_repo

from hypothesis import assume, example, given, settings, strategies as st

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "global/sdd_worktree.py"

_spec = importlib.util.spec_from_file_location("sdd_worktree", SCRIPT)
sw = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sw)

SPEC = "openspec/specs/cap/spec.md"
TASKS = "openspec/changes/x/tasks.md"
GITIGNORE = "openspec/\nAGENTS.md\nCLAUDE.md\nnode_modules/\n"
SECTION = "## Working copy\n\n- Paths: `docs/a.md`\n"
ARTIFACTS = [SPEC, TASKS, "AGENTS.md", "CLAUDE.md", "docs/a.md"]


def git(repo, *args):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-C", str(repo)] + list(args),
                          capture_output=True, text=True, check=True, stdin=subprocess.DEVNULL).stdout


def put(base, rel, text):
    p = pathlib.Path(base, rel)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def tree(base):
    """All files of the folder (except .git) with their content."""
    out = {}
    for d, dirs, fs in os.walk(base):
        dirs[:] = [x for x in dirs if x != ".git"]
        for f in fs:
            p = os.path.join(d, f)
            out[os.path.relpath(p, base)] = pathlib.Path(p).read_bytes()
    return out


def run(cmd, main, wt):
    return subprocess.run(["/usr/bin/python3", str(SCRIPT), cmd, str(main), str(wt)],
                          capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)


def call(fn, *args):
    """A script command in this process (to fake the limit): (code, printed text)."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = fn(*args)
    return code, buf.getvalue()


def build_repo(root, ignore, tracked):
    main = root / "main"
    main.mkdir()
    git(main, "init", "-q", "-b", "main")
    put(main, ".gitignore", ignore)
    put(main, "README.md", "r\n")
    for rel in tracked:
        put(main, rel, "tracked\n")
    git(main, "add", "-A", "-f")
    git(main, "commit", "-qm", "init")
    git(main, "worktree", "add", "-q", "-b", "feat", str(root / "wt"))


class Repo:
    """A temporary repository with a worktree, a copy of one built once per ignore text, tracked files and the
    function `then` that adds to the built folder (tests/shared_repo.py); cleans up after itself."""

    def __init__(self, ignore=GITIGNORE, tracked=(), then=None):
        tracked = tuple(tracked)

        def build(root):
            build_repo(root, ignore, tracked)
            if then:
                then(root)
        folder, _ = shared_repo.template(("Repo", ignore, tracked, then), build)
        self.root = shared_repo.copy(folder)
        self.main = self.root / "main"
        self.wt = self.root / "wt"

    def close(self):
        shutil.rmtree(self.root, ignore_errors=True)


class SetupTests(unittest.TestCase):
    def test_copies_ignored_and_links(self):
        r = Repo(tracked=["apps/desktop/main.js"])
        self.addCleanup(r.close)
        put(r.main, "openspec/changes/x/tasks.md", "t\n")
        put(r.main, "AGENTS.md", "a\n")
        put(r.main, "node_modules/p/i.js", "1\n")
        put(r.main, "apps/desktop/node_modules/q/i.js", "2\n")
        res = run("setup", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("copied files 2, link folders 2", res.stdout)
        self.assertEqual((r.wt / "AGENTS.md").read_text(), "a\n")
        self.assertEqual((r.wt / TASKS).read_text(), "t\n")
        self.assertEqual((pathlib.Path(str(r.wt) + ".base") / "AGENTS.md").read_text(), "a\n")
        for rel in ("node_modules", "apps/desktop/node_modules"):
            d = r.wt / rel
            self.assertTrue(d.is_dir() and not d.is_symlink(), rel)
            self.assertTrue((d / ".sdd-worktree").exists())
            pkg = d / ("p" if rel == "node_modules" else "q")
            self.assertTrue(pkg.is_symlink(), rel)
            self.assertEqual(os.path.realpath(pkg), os.path.realpath(r.main / rel / pkg.name))
        self.assertEqual(git(r.wt, "status", "--short"), "")

    def test_links_excluded_without_gitignore(self):  # Worktree venv link: The .venv link is invisible to git
        r = Repo(ignore="openspec/\nAGENTS.md\n")
        self.addCleanup(r.close)
        put(r.main, "AGENTS.md", "a\n")
        put(r.main, "node_modules/p/i.js", "1\n")
        put(r.main, ".venv/bin/python", "x\n")
        self.assertEqual(run("setup", r.main, r.wt).returncode, 0)
        self.assertTrue((r.wt / ".venv").is_symlink())
        lines = (r.main / ".git/info/exclude").read_text().splitlines()
        self.assertIn("/.venv", lines)
        self.assertNotIn(".venv", lines)
        self.assertEqual(git(r.wt, "status", "--short"), "")

    def test_workspace_package(self):
        r = Repo(tracked=["packages/core/index.js"])
        self.addCleanup(r.close)
        put(r.main, "node_modules/left-pad/index.js", "lp\n")
        put(r.main, "node_modules/.vite/c.json", "{}")
        (r.main / "node_modules/@scope").mkdir()
        os.symlink("../../packages/core", r.main / "node_modules/@scope/core")
        (r.main / "node_modules/.bin").mkdir()
        os.symlink("../left-pad/index.js", r.main / "node_modules/.bin/x")
        self.assertEqual(run("setup", r.main, r.wt).returncode, 0)
        put(r.wt, "packages/core/index.js", "changed\n")
        nm = r.wt / "node_modules"
        self.assertEqual(os.path.realpath(nm / "@scope/core"), os.path.realpath(r.wt / "packages/core"))
        self.assertEqual((nm / "@scope/core/index.js").read_text(encoding="utf-8"), "changed\n")
        self.assertEqual(os.path.realpath(nm / "left-pad"), os.path.realpath(r.main / "node_modules/left-pad"))
        self.assertEqual(os.path.realpath(nm / ".bin/x"), os.path.realpath(r.main / "node_modules/left-pad/index.js"))
        self.assertFalse(os.path.lexists(nm / ".vite"))
        self.assertEqual(git(r.wt, "status", "--short").strip(), "M packages/core/index.js")
        git(r.wt, "checkout", "packages/core/index.js")
        self.assertEqual(run("remove", r.main, r.wt).returncode, 0)
        self.assertTrue((r.main / "node_modules/left-pad/index.js").exists())
        self.assertTrue(os.path.islink(r.main / "node_modules/@scope/core"))
        self.assertFalse(r.wt.exists())

    def test_foreign_node_modules_kept(self):
        r = Repo()
        self.addCleanup(r.close)
        put(r.main, "node_modules/p/i.js", "1\n")
        (r.wt / "node_modules").mkdir()
        put(r.wt, "node_modules/own/f.js", "x\n")
        run("setup", r.main, r.wt)
        self.assertFalse((r.wt / "node_modules/.sdd-worktree").exists())
        # git is faked: status is clean, worktree remove refuses; before it the script must not have touched another folder
        real, sw.git = sw.git, lambda repo, *a, **k: subprocess.CompletedProcess(a, int(a[0] != "status"), b"", b"stop")
        try:
            with self.assertRaises(RuntimeError):
                sw.remove(str(r.main), str(r.wt))
        finally:
            sw.git = real
        self.assertEqual((r.wt / "node_modules/own/f.js").read_text(), "x\n")

    def test_tracked_not_copied(self):
        r = Repo(ignore="node_modules/\n", tracked=["openspec/a.md", "AGENTS.md"])
        self.addCleanup(r.close)
        res = run("setup", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("copied files 0, link folders 0, command: none", res.stdout)
        self.assertEqual(os.listdir(str(r.wt) + ".base"), [])

    def test_all_tracked_setup_refresh_transport(self):
        r = Repo(ignore="node_modules/\n", tracked=["openspec/a.md", "AGENTS.md"])
        self.addCleanup(r.close)
        self.assertEqual(run("setup", r.main, r.wt).returncode, 0)
        base = str(r.wt) + ".base"
        self.assertTrue(os.path.isdir(base))
        self.assertEqual(os.listdir(base), [])
        before = tree(r.main), tree(r.wt)
        for cmd in ("refresh", "transport"):
            res = run(cmd, r.main, r.wt)
            self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual((tree(r.main), tree(r.wt)), before)

    def test_section_paths_and_command(self):
        r = Repo(ignore=GITIGNORE + "docs/\n")
        self.addCleanup(r.close)
        put(r.main, "AGENTS.md", "# P\n\n## Working copy\n\n- Paths: `docs/a.md`\n- Prepare: `touch ready`\n\n## Next\n")
        put(r.main, "docs/a.md", "d\n")
        put(r.main, "docs/b.md", "no\n")
        res = run("setup", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertTrue((r.wt / "docs/a.md").exists())
        self.assertFalse((r.wt / "docs/b.md").exists())
        self.assertTrue((r.wt / "ready").exists())
        self.assertIn("command: touch ready", res.stdout)

    def test_settings_without_the_section(self):
        """Requirement: Working copy settings, scenario A prepare command from the config."""
        r = Repo(ignore=GITIGNORE + "docs/\n")
        self.addCleanup(r.close)
        put(r.main, "solo-sdd/config", "worktree.paths: docs/a.md\nworktree.prepare: touch prepared\n")
        put(r.main, "AGENTS.md", "# P\n\n## Working copy\n\n- Prepare: `touch old`\n")
        put(r.main, "docs/a.md", "d\n")
        res = run("setup", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertTrue((r.wt / "docs/a.md").exists())
        self.assertTrue((r.wt / "prepared").exists())
        self.assertFalse((r.wt / "old").exists(), "the file value wins over the item")
        put(r.main, "solo-sdd/config", "worktree.prepare: x\nworktree.prepare: y\n")
        res = run("refresh", r.main, r.wt)
        self.assertEqual(res.returncode, 1)
        self.assertIn("settings: solo-sdd/config:2", res.stderr)

    def test_another_linked_folder(self):
        """Requirement: Working copy settings, scenario Another linked folder."""
        r = Repo(ignore="openspec/\nAGENTS.md\nvendor/\n")
        self.addCleanup(r.close)
        put(r.main, "solo-sdd/config", "worktree.links: node_modules, vendor//bundle, ./data, .\n")  # one form per path
        put(r.main, "data/d.csv", "1\n")
        put(r.main, "node_modules/p/i.js", "1\n")
        put(r.main, "vendor/bundle/gem.rb", "g\n")
        put(r.main, ".venv/bin/python", "x\n")
        res = run("setup", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("link folders 3", res.stdout)
        self.assertTrue((r.wt / "vendor/bundle").is_symlink())
        self.assertEqual(os.path.realpath(r.wt / "vendor/bundle"), os.path.realpath(r.main / "vendor/bundle"))
        self.assertFalse(os.path.lexists(r.wt / ".venv"))
        exclude = pathlib.Path(r.main, git(r.main, "rev-parse", "--git-common-dir").strip(), "info", "exclude")
        self.assertIn("/vendor/bundle\n", exclude.read_text())
        self.assertEqual(git(r.wt, "status", "--short"), "")
        put(r.wt, "src/data/new.py", "n\n")  # an item is excluded at its path only, not as a name anywhere
        self.assertEqual(git(r.wt, "status", "--short", "--untracked-files=all").strip(), "?? src/data/new.py")
        os.remove(r.wt / "src/data/new.py")
        put(r.main, "solo-sdd/config", "worktree.links: node_modules\nbroken line\n")  # cleanup reads setup's record
        res = run("remove", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertTrue((r.main / "data/d.csv").exists())
        self.assertFalse(os.path.exists(str(r.wt) + ".links"))
        self.assertTrue((r.main / "vendor/bundle/gem.rb").exists())
        self.assertFalse(r.wt.exists())

    def test_a_refused_old_path_named(self):
        r = Repo(ignore=GITIGNORE + "docs/\n")
        self.addCleanup(r.close)
        put(r.main, "AGENTS.md", "# P\n\n## Working copy\n\n- Paths: `/etc/hosts`, `docs/a.md`\n")
        put(r.main, "docs/a.md", "d\n")
        res = run("setup", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertTrue((r.wt / "docs/a.md").exists())
        self.assertEqual(res.stderr.count("AGENTS.md:5: /etc/hosts is left out"), 1, res.stderr)

    def test_command_failure(self):
        r = Repo()
        self.addCleanup(r.close)
        put(r.main, "AGENTS.md", "## Working copy\n- Prepare: `exit 7`\n")
        res = run("setup", r.main, r.wt)
        self.assertEqual(res.returncode, 1)
        self.assertIn("exit 7", res.stderr)


class OwnTreeTests(unittest.TestCase):
    """Requirement: Process root. setup and transport carry the ignored solo-sdd/ tree; openspec/ beside it stays."""

    def test_setup_and_transport_own_tree(self):
        r = Repo(ignore="solo-sdd/\nopenspec/\nAGENTS.md\n")
        self.addCleanup(r.close)
        put(r.main, "solo-sdd/project.md", "p\n")
        put(r.main, "solo-sdd/changes/x/tasks.md", "t\n")
        put(r.main, "openspec/changes/old/tasks.md", "o\n")
        put(r.main, "AGENTS.md", "a\n")
        res = run("setup", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertTrue((r.wt / "solo-sdd/changes/x/tasks.md").exists())
        self.assertFalse((r.wt / "openspec").exists(), "both trees: solo-sdd/ wins")
        (r.wt / "solo-sdd/changes/x/tasks.md").unlink()
        (r.wt / "solo-sdd/changes/x").rmdir()
        put(r.wt, "solo-sdd/changes/archive/2026-11-10-x/tasks.md", "t\n")
        put(r.wt, "solo-sdd/specs/cap/spec.md", "s\n")
        res = run("transport", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertTrue((r.main / "solo-sdd/changes/archive/2026-11-10-x/tasks.md").exists())
        self.assertFalse((r.main / "solo-sdd/changes/x").exists())
        self.assertEqual((r.main / "solo-sdd/specs/cap/spec.md").read_text(), "s\n")
        self.assertTrue((r.main / "openspec/changes/old/tasks.md").exists())


class ArchiveOutsideGitTests(unittest.TestCase):
    """Requirement: Change archive outside git. Only solo-sdd/changes/archive/ is ignored; specs and open changes are
    tracked; a folder archived in the worktree reaches MAIN by transport, and undo removes only that folder."""

    OLD = "solo-sdd/changes/archive/2026-11-01-old/tasks.md"
    NEW = "solo-sdd/changes/archive/2026-11-11-x/tasks.md"

    @staticmethod
    def archived_x(root):
        """The worktree archives change x after setup; built once (tests/shared_repo.py)."""
        main, wt, cls = root / "main", root / "wt", ArchiveOutsideGitTests
        put(main, cls.OLD, "old\n")
        res = run("setup", main, wt)
        assert res.returncode == 0, res.stderr
        assert (wt / cls.OLD).read_text() == "old\n"
        git(wt, "rm", "-q", "solo-sdd/changes/x/tasks.md")
        put(wt, cls.NEW, "t\n")
        put(wt, "solo-sdd/specs/cap/spec.md", "s2\n")
        git(wt, "add", "-A")
        git(wt, "commit", "-qm", "archive x")
        assert git(wt, "ls-files", "solo-sdd/changes/archive") == ""

    def make(self):
        r = Repo(ignore="solo-sdd/changes/archive/\n", tracked=("solo-sdd/project.md", "solo-sdd/specs/cap/spec.md",
                                                                "solo-sdd/changes/x/tasks.md"), then=self.archived_x)
        self.addCleanup(r.close)
        return r

    def test_archived_folder_reaches_main(self):
        r = self.make()
        res = run("transport", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("copied 1,", res.stdout)
        self.assertEqual((r.main / self.NEW).read_text(), "t\n")
        self.assertEqual((r.main / self.OLD).read_text(), "old\n")
        self.assertEqual(git(r.main, "ls-files", "solo-sdd/changes/archive"), "")

    def test_folder_missing_in_worktree_stays(self):
        r = self.make()
        shutil.rmtree(r.wt / "solo-sdd/changes/archive/2026-11-01-old")
        res = run("transport", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("deleted 0", res.stdout)
        self.assertEqual((r.main / self.OLD).read_text(), "old\n")

    def test_result_line_without_transfer(self):
        """Requirement: Transport result line, both scenarios."""
        r = self.make()
        self.assertEqual(run("transport", r.main, r.wt).returncode, 0)  # carries NEW, leaves .undo
        self.assertEqual(run("refresh", r.main, r.wt).returncode, 0)
        undo = tree(str(r.wt) + ".undo")
        res = run("transport", r.main, r.wt)
        self.assertEqual((res.returncode, res.stdout), (0, "transported: nothing changed\n"))
        shutil.rmtree(r.wt / "solo-sdd/changes/archive/2026-11-01-old")
        res = run("transport", r.main, r.wt)
        self.assertEqual((res.returncode, res.stdout), (0, "transported: copied 0, merged 0, deleted 0\n"))
        self.assertEqual((r.main / self.OLD).read_text(), "old\n")
        self.assertEqual(tree(str(r.wt) + ".undo"), undo)

    def test_folder_missing_in_worktree_changed_in_main_stays(self):
        r = self.make()
        shutil.rmtree(r.wt / "solo-sdd/changes/archive/2026-11-01-old")
        put(r.main, self.OLD, "old\nmain\n")
        res = run("transport", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual((r.main / self.OLD).read_text(), "old\nmain\n")

    def test_undo_removes_only_new_folder(self):
        r = self.make()
        self.assertEqual(run("transport", r.main, r.wt).returncode, 0)
        res = run("undo", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertFalse((r.main / "solo-sdd/changes/archive/2026-11-11-x").exists())
        self.assertEqual((r.main / self.OLD).read_text(), "old\n")


class TransportTests(unittest.TestCase):
    @staticmethod
    def set_up(root):
        """Artifacts in MAIN and setup; built once (tests/shared_repo.py)."""
        put(root / "main", "AGENTS.md", "a\nb\nc\nd\n")
        put(root / "main", SPEC, "s\n")
        put(root / "main", TASKS, "t\n")
        assert run("setup", root / "main", root / "wt").returncode == 0

    def make(self):
        r = Repo(then=self.set_up)
        self.addCleanup(r.close)
        return r

    def test_two_lines(self):
        r = self.make()
        put(r.main, "AGENTS.md", "N\nb\nc\nd\n")
        put(r.wt, "AGENTS.md", "a\nb\nc\nW\n")
        res = run("transport", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual((r.main / "AGENTS.md").read_text(), "N\nb\nc\nW\n")

    def test_archive(self):
        r = self.make()
        (r.wt / TASKS).unlink()
        (r.wt / "openspec/changes/x").rmdir()
        put(r.wt, "openspec/changes/archive/2026-10-21-x/tasks.md", "t\n")
        put(r.wt, SPEC, "s2\n")
        res = run("transport", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertTrue((r.main / "openspec/changes/archive/2026-10-21-x/tasks.md").exists())
        self.assertFalse((r.main / "openspec/changes/x").exists())
        self.assertEqual((r.main / SPEC).read_text(), "s2\n")

    def test_conflict(self):
        r = self.make()
        put(r.main, "AGENTS.md", "M\nb\nc\nd\n")
        put(r.wt, "AGENTS.md", "W\nb\nc\nd\n")
        put(r.wt, SPEC, "s2\n")
        before = tree(r.main)
        res = run("transport", r.main, r.wt)
        self.assertEqual(res.returncode, 3)
        self.assertIn("AGENTS.md", res.stdout)
        self.assertEqual(tree(r.main), before)
        self.assertFalse(os.path.exists(str(r.wt) + ".undo"))

    def test_binary_file_is_a_conflict(self):
        """A file git does not merge (code 255) stays a conflict, not a failure of git; texts names its paths."""
        r = self.make()
        put(r.main, "AGENTS.md", "M\0\nb\nc\nd\n")
        put(r.wt, "AGENTS.md", "a\nb\nc\nW\n")
        res = run("transport", r.main, r.wt)
        self.assertEqual((res.returncode, res.stdout), (3, "conflict, MAIN not changed: AGENTS.md\n"), res.stderr)
        self.assertEqual(run("texts", r.main, r.wt).returncode, 2)

    def test_only_a_symlink_differs(self):
        """Requirement: Symlinked artifacts, scenario Only a symlink differs."""
        r = self.make()
        out = link_out(r, SPEC)
        res = run("transport", r.main, r.wt)
        self.assertEqual((res.returncode, res.stdout),
                         (0, "not transported: %s (symlink)\ntransported: nothing changed\n" % SPEC))
        self.assertEqual(res.stderr, "skipped, a symlink in WORKTREE: %s\n" % SPEC)
        res = run("remove", r.main, r.wt)
        self.assertEqual((res.returncode, res.stdout), (0, "worktree removed\n"), res.stderr)
        self.assertEqual((out.read_text(), (r.main / SPEC).read_text()), ("outside\n", "s\n"))

    def test_undo_and_repeat(self):
        r = self.make()
        before = tree(r.main)
        (r.wt / TASKS).unlink()
        put(r.wt, "openspec/changes/archive/2026-10-21-x/tasks.md", "t\n")
        put(r.wt, SPEC, "s2\n")
        self.assertEqual(run("transport", r.main, r.wt).returncode, 0)
        self.assertNotEqual(tree(r.main), before)
        res = run("undo", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(tree(r.main), before)
        self.assertEqual(run("transport", r.main, r.wt).returncode, 0)
        self.assertEqual((r.main / SPEC).read_text(), "s2\n")

    def test_undo_nothing(self):
        r = self.make()
        res = run("undo", r.main, r.wt)
        self.assertEqual(res.returncode, 0)
        self.assertIn("nothing to undo", res.stdout)

    def test_conflict_keeps_undo(self):
        r = self.make()
        put(r.wt, SPEC, "s2\n")
        self.assertEqual(run("transport", r.main, r.wt).returncode, 0)
        first = tree(str(r.wt) + ".undo")
        self.assertIn(os.path.join("files", SPEC), first)
        put(r.wt, "openspec/changes/archive/2026-10-21-y/tasks.md", "t\n")
        self.assertEqual(run("transport", r.main, r.wt).returncode, 0)
        undo = tree(str(r.wt) + ".undo")
        self.assertNotIn(os.path.join("files", SPEC), undo)
        self.assertEqual(undo[".created"], b"openspec/changes/archive/2026-10-21-y/tasks.md\n")
        put(r.main, "AGENTS.md", "M\nb\nc\nd\n")
        put(r.wt, "AGENTS.md", "W\nb\nc\nd\n")
        self.assertEqual(run("transport", r.main, r.wt).returncode, 3)
        self.assertEqual(tree(str(r.wt) + ".undo"), undo)


class MainLinksTests(unittest.TestCase):
    """Requirements: Links in the main folder; Refresh and undo past a link in the main folder."""

    def set_up(root):
        put(root / "main", "solo-sdd/config", "worktree.paths: notes\n")
        put(root / "main", "notes/b.md", "b\n")
        put(root / "main", "notes/s/old.md", "old\n")
        put(root / "main", "solo-sdd/changes/archive/x/tasks.md", "t\n")
        put(root, "outside/old.md", "outside\n")
        assert run("setup", root / "main", root / "wt").returncode == 0

    def make(self):
        r = Repo(ignore="solo-sdd/\nnotes/\n", then=MainLinksTests.set_up)
        self.addCleanup(r.close)
        return r

    def link(self, side, rel, target):
        p = side / rel
        if p.is_symlink():
            p.unlink()
        shutil.rmtree(p, ignore_errors=True)
        os.symlink(target, p)

    def test_a_link_that_stood_in_main(self):
        targets = {"folder": "outside", "broken": "gone", "loop": "main/notes/out", "file": "outside/old.md"}
        for kind, target in targets.items():
            r = self.make()
            self.link(r.main, "notes/out", r.root / target)
            put(r.wt, "notes/out/a.md", "a\n")
            put(r.main, "notes/b.md", "M\n")
            put(r.wt, "notes/b.md", "W\n")  # a conflict beside the link: the link is told first
            state = lambda: ((r.main / "notes/b.md").read_text(), tree(r.root / "outside"), os.readlink(r.main / "notes/out"))
            before = state()
            for cmd in ("plan", "transport"):
                with self.subTest(kind=kind, cmd=cmd):
                    res = run(cmd, r.main, r.wt)
                    self.assertEqual((res.returncode, res.stdout, res.stderr),
                                     (1, "", "error: a symlink in MAIN, nothing transported: notes/out/a.md\n"))
                    self.assertEqual(state(), before)
                    self.assertFalse(os.path.lexists(r.root / "gone"))

    def test_a_line_break_in_the_name_forges_no_line(self):
        r = self.make()
        self.link(r.main, "notes/out", r.root / "outside")
        put(r.wt, "notes/out/a\nmerged 1", "a\n")
        res = run("plan", r.main, r.wt)
        self.assertEqual((res.returncode, res.stderr),
                         (1, "error: a symlink in MAIN, nothing transported: 'notes/out/a\\nmerged 1'\n"))

    def test_the_link_does_not_stop_the_others(self):
        """Scenarios Nothing changed under the link, The same link on both sides, An archived file under the link."""
        r = self.make()
        self.link(r.main, "notes/s", r.root / "outside")
        put(r.root, "outside/tasks.md", "outside\n")
        self.link(r.main, "solo-sdd/changes/archive/x", r.root / "outside")
        shutil.rmtree(r.wt / "solo-sdd/changes/archive")
        for i in range(2):
            put(r.wt, "notes/b.md", "W%d\n" % i)
            res = run("transport", r.main, r.wt)
            self.assertEqual((res.returncode, res.stdout.splitlines()[-1]),
                             (0, "transported: copied 0, merged 1, deleted 0"), res.stderr)
            self.assertEqual((r.main / "notes/b.md").read_text(), "W%d\n" % i)
            self.link(r.wt, "notes/s", r.root / "outside")  # the second pass: a link on both sides
            put(r.main, "notes/b.md", "b\n")
        self.assertIn("not transported: notes/s/old.md (symlink)", res.stdout)
        self.assertEqual(tree(r.root / "outside"), {"old.md": b"outside\n", "tasks.md": b"outside\n"})

    def test_root_beyond_a_link(self):
        """refresh with an artifact root that lies beyond a link of MAIN: git refuses such a path, refresh does not."""
        r = self.make()
        put(r.main, "solo-sdd/config", "worktree.paths: notes, notes/s/old.md\n")
        self.link(r.main, "notes/s", r.root / "outside")
        res = run("refresh", r.main, r.wt)
        self.assertEqual((res.returncode, res.stderr), (0, "skipped, a symlink in MAIN: notes/s/old.md\n"))

    def test_undo_after_the_link_came_back(self):
        r = self.make()
        put(r.wt, "notes/s/new.md", "n\n")
        put(r.wt, "notes/s/old.md", "W\n")
        put(r.wt, "notes/b.md", "W\n")
        self.assertEqual(run("transport", r.main, r.wt).returncode, 0)
        put(r.root, "outside/new.md", "outside\n")
        self.link(r.main, "notes/s", r.root / "outside")
        res = run("undo", r.main, r.wt)
        self.assertEqual((res.returncode, res.stdout, res.stderr),
                         (0, "undone\n", "skipped, a symlink in MAIN: notes/s/new.md, notes/s/old.md\n"))
        self.assertEqual(tree(r.root / "outside"), {"old.md": b"outside\n", "new.md": b"outside\n"})
        self.assertEqual((r.main / "notes/b.md").read_text(), "b\n")


def link_out(r, rel):
    """WORKTREE's rel becomes a symlink to a file outside the worktree with other text; that file."""
    out = r.root / "outside.md"
    out.write_text("outside\n")
    (r.wt / rel).unlink()
    os.symlink(out, r.wt / rel)
    return out


class UnopenableAgentsTests(unittest.TestCase):
    """Requirement: Unopenable AGENTS.md; remove: Kept list without settings, An AGENTS.md that cannot be opened."""

    @staticmethod
    def spoil(main, form):
        p = main / "AGENTS.md"
        p.unlink()
        if form == "no permission":
            p.write_text("a\n")
            p.chmod(0)
        elif form == "a folder":
            p.mkdir()
        else:
            p.symlink_to("missing.md")

    def test_refused_and_removed(self):
        for form, why in (("no permission", "Permission denied"), ("a folder", "Is a directory"),
                          ("a broken link", "No such file")):
            with self.subTest(form):
                r = Repo(ignore=GITIGNORE + ".env\n")
                self.addCleanup(r.close)
                put(r.main, "AGENTS.md", "a\n")
                put(r.main, SPEC, "s\n")
                put(r.main, ".env", "A=1\n")
                self.assertEqual(run("setup", r.main, r.wt).returncode, 0)
                put(r.wt, SPEC, "s2\n")
                put(r.wt, ".env", "C=3\n")
                put(r.main, TASKS, "t\n")
                self.spoil(r.main, form)
                fresh = r.root / "fresh"
                git(r.main, "worktree", "add", "-q", "-b", "fresh", str(fresh))

                def state():
                    return [tree(d) for d in (r.main / "openspec", r.wt, str(r.wt) + ".base", fresh)]
                before = state()
                for cmd, wt in (("setup", fresh), ("refresh", r.wt), ("plan", r.wt), ("transport", r.wt)):
                    res = run(cmd, r.main, wt)
                    self.assertEqual((res.returncode, res.stdout), (1, ""), cmd)
                    self.assertIn("AGENTS.md cannot be opened", res.stderr, cmd)
                    self.assertIn(why, res.stderr, cmd)
                    self.assertEqual(state(), before, cmd)
                res = run("remove", r.main, r.wt)
                self.assertEqual(res.returncode, 0, res.stderr)
                self.assertIn("AGENTS.md cannot be opened", res.stderr)
                self.assertIn(why, res.stderr)
                self.assertRegex(res.stdout, r"kept: .*: \.env\n")
                self.assertFalse(r.wt.exists())


class RefreshTests(unittest.TestCase):
    @staticmethod
    def set_up(root):
        """Artifacts and a neighbour change in MAIN and setup; built once (tests/shared_repo.py)."""
        put(root / "main", "AGENTS.md", "a\nb\nc\nd\n")
        put(root / "main", SPEC, "s\n")
        put(root / "main", TASKS, "t\n")
        put(root / "main", "openspec/changes/sosed/tasks.md", "z\n")
        assert run("setup", root / "main", root / "wt").returncode == 0

    def make(self):
        r = Repo(then=self.set_up)
        self.addCleanup(r.close)
        return r

    def test_neighbour_appended_agents(self):
        r = self.make()
        put(r.main, "AGENTS.md", "N\na\nb\nc\nd\n")
        put(r.wt, "AGENTS.md", "a\nb\nc\nd\nW\n")
        res = run("refresh", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual((r.wt / "AGENTS.md").read_text(), "N\na\nb\nc\nd\nW\n")
        self.assertEqual((pathlib.Path(str(r.wt) + ".base") / "AGENTS.md").read_text(), "N\na\nb\nc\nd\n")

    def test_conflict_markers(self):
        r = self.make()
        put(r.main, SPEC, "M\n")
        put(r.wt, SPEC, "W\n")
        res = run("refresh", r.main, r.wt)
        self.assertEqual(res.returncode, 3)
        self.assertIn(SPEC, res.stdout)
        self.assertIn("<<<<<<<", (r.wt / SPEC).read_text())

    def test_neighbour_archived(self):
        r = self.make()
        (r.main / "openspec/changes/sosed/tasks.md").rename(r.main / "openspec/changes/sosed-tasks.tmp")
        shutil.rmtree(r.main / "openspec/changes/sosed")
        put(r.main, "openspec/changes/archive/2026-10-21-sosed/tasks.md", "z\n")
        (r.main / "openspec/changes/sosed-tasks.tmp").unlink()
        res = run("refresh", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertFalse((r.wt / "openspec/changes/sosed").exists())
        self.assertTrue((r.wt / "openspec/changes/archive/2026-10-21-sosed/tasks.md").exists())

    def test_deleted_in_main_changed_in_wt_not_resurrected(self):
        r = self.make()
        shutil.rmtree(r.main / "openspec/changes/sosed")
        put(r.wt, "openspec/changes/sosed/tasks.md", "w\n")
        self.assertEqual(run("refresh", r.main, r.wt).returncode, 3)
        self.assertEqual(run("transport", r.main, r.wt).returncode, 3)
        self.assertFalse((r.main / "openspec/changes/sosed").exists())
        (r.wt / "openspec/changes/sosed/tasks.md").unlink()
        self.assertEqual(run("transport", r.main, r.wt).returncode, 0)
        self.assertFalse((r.main / "openspec/changes/sosed").exists())

    def test_changed_in_main_deleted_in_wt_kept(self):
        r = self.make()
        put(r.main, SPEC, "M\n")
        (r.wt / SPEC).unlink()
        self.assertEqual(run("refresh", r.main, r.wt).returncode, 3)
        self.assertEqual(run("transport", r.main, r.wt).returncode, 3)
        self.assertEqual((r.main / SPEC).read_text(), "M\n")

    def test_resolution_is_transported(self):
        r = self.make()
        put(r.main, SPEC, "M\n")
        put(r.wt, SPEC, "W\n")
        self.assertEqual(run("refresh", r.main, r.wt).returncode, 3)
        put(r.wt, SPEC, "decision\n")
        res = run("transport", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual((r.main / SPEC).read_text(), "decision\n")

    def test_symlinks_outside_the_snapshot_named(self):
        """Requirement: Symlinked artifacts, scenario A symlink outside the snapshot: MAIN's new file whose place in
        WORKTREE is a link, a new file link, a new folder link; the links setup made are not named."""
        r = Repo()
        self.addCleanup(r.close)
        put(r.main, SPEC, "s\n")
        put(r.main, "solo-sdd/config", "worktree.links: openspec/cache\n")
        (r.main / "openspec/cache").mkdir()  # no file to copy, so setup links it under the artifact root
        self.assertEqual(run("setup", r.main, r.wt).returncode, 0)
        self.assertTrue((r.wt / "openspec/cache").is_symlink())
        put(r.root, "outside/a.md", "outside\n")
        names = ["openspec/changes/newdir", "openspec/changes/x/new.md", "openspec/changes/x/notes.md"]
        (r.wt / "openspec/changes/x").mkdir(parents=True)
        for name in names:
            os.symlink(r.root / ("outside" if name.endswith("newdir") else "outside/a.md"), r.wt / name)
        put(r.main, names[1], "n\n")
        for cmd in ("refresh", "transport"):
            res = run(cmd, r.main, r.wt)
            self.assertEqual((res.returncode, res.stderr), (0, "skipped, a symlink in WORKTREE: %s\n" % ", ".join(names)))
        self.assertEqual(res.stdout, "not transported: %s\ntransported: nothing changed\n"
                         % ", ".join(n + " (symlink)" for n in names))
        self.assertEqual(((r.main / names[1]).read_text(), (r.root / "outside/a.md").read_text()), ("n\n", "outside\n"))

    def test_new_file_copied(self):
        r = self.make()
        put(r.main, "openspec/changes/new/tasks.md", "n\n")
        res = run("refresh", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("copied 1", res.stdout)
        self.assertEqual((r.wt / "openspec/changes/new/tasks.md").read_text(), "n\n")

    def test_no_snapshot(self):
        r = Repo()
        self.addCleanup(r.close)
        res = run("refresh", r.main, r.wt)
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("snapshot", res.stderr)


AFTER = "## Working copy\n\n- After refresh: `%s`\n"


class CommandAfterRefreshTests(unittest.TestCase):
    def make(self, cmd, agents=None):
        """setup with the "After update:" item, then a spec edit in MAIN."""
        r = Repo()
        self.addCleanup(r.close)
        put(r.main, "AGENTS.md", agents if agents is not None else AFTER % cmd)
        put(r.main, SPEC, "a\nb\nc\n")
        res = run("setup", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertFalse((r.wt / "runs.log").exists(), "setup ran the after-update command")
        put(r.main, SPEC, "M\nb\nc\n")
        return r

    def snapshot(self, r):
        return (pathlib.Path(str(r.wt) + ".base") / SPEC).read_text()

    def test_default_limit(self):
        self.assertEqual(sw.AFTER_LIMIT, 600)

    def test_rebuild_after_clean_refresh(self):
        cmd = "echo build noise; git rev-parse HEAD > stamp; echo x >> runs.log"
        r = self.make(cmd)
        self.assertEqual(sw.section(str(r.main))[2], cmd)
        res = run("refresh", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        lines = res.stdout.splitlines()
        self.assertEqual(lines[-1], "after refresh: %s — code 0" % cmd)
        self.assertEqual(len(lines), 2, res.stdout)
        self.assertNotIn("build noise", res.stdout.splitlines())  # the command output is not a line; the command itself is in the summary line
        self.assertEqual((r.wt / "stamp").read_text().strip(), git(r.wt, "rev-parse", "HEAD").strip())
        self.assertFalse((r.main / "stamp").exists())
        self.assertEqual((r.wt / "runs.log").read_text(), "x\n")
        self.assertEqual((r.wt / SPEC).read_text(), "M\nb\nc\n")
        self.assertEqual(self.snapshot(r), "M\nb\nc\n")

    def test_failure_code_4_with_output(self):
        cmd = "echo boom >&2; exit 1"
        r = self.make(cmd)
        res = run("refresh", r.main, r.wt)
        self.assertEqual(res.returncode, 4, res.stdout + res.stderr)
        lines = res.stdout.splitlines()
        self.assertIn("boom", lines)
        self.assertEqual(lines[-1], "after refresh: %s — code 1" % cmd)
        self.assertEqual((r.wt / SPEC).read_text(), "M\nb\nc\n")
        self.assertEqual(self.snapshot(r), "M\nb\nc\n")

    @marks.slow
    def test_timeout(self):
        cmd = "echo started; sleep 30; echo late >> runs.log"
        r = self.make(cmd)
        self.addCleanup(setattr, sw, "AFTER_LIMIT", sw.AFTER_LIMIT)
        sw.AFTER_LIMIT = 0.2
        t = time.monotonic()
        code, out = call(sw.refresh, str(r.main), str(r.wt))
        took = time.monotonic() - t
        self.assertEqual(code, 4, out)
        lines = out.splitlines()
        self.assertIn("started", lines)
        self.assertTrue(lines[-1].startswith("after refresh: %s — timeout" % cmd), out)
        self.assertLess(took, 8, "the command was not stopped at the limit")
        self.assertFalse((r.wt / "runs.log").exists())
        self.assertEqual(self.snapshot(r), "M\nb\nc\n")

    def test_conflict_command_not_run(self):
        r = self.make("echo x >> runs.log")
        put(r.wt, SPEC, "W\nb\nc\n")
        res = run("refresh", r.main, r.wt)
        self.assertEqual(res.returncode, 3, res.stdout + res.stderr)
        self.assertIn(SPEC, res.stdout)
        self.assertNotIn("after refresh", res.stdout)
        self.assertFalse((r.wt / "runs.log").exists())

    def test_no_item_nothing_runs(self):
        agents = ("## Working copy\n\n- Prepare: `echo p >> prepared.log`\n\n"
                  "## Other\n\n- After refresh: `echo x >> runs.log`\n")
        r = self.make(None, agents)
        self.assertIsNone(sw.section(str(r.main))[2])
        self.assertEqual((r.wt / "prepared.log").read_text(), "p\n")
        res = run("refresh", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertNotIn("after refresh", res.stdout)
        self.assertEqual((r.wt / "prepared.log").read_text(), "p\n", "refresh ran the preparation")
        self.assertFalse((r.wt / "runs.log").exists())
        self.assertEqual(self.snapshot(r), "M\nb\nc\n")


class RemoveTests(unittest.TestCase):
    def test_cleanup(self):
        r = Repo()
        self.addCleanup(r.close)
        put(r.main, "AGENTS.md", "a\n")
        put(r.main, "node_modules/p/i.js", "1\n")
        self.assertEqual(run("setup", r.main, r.wt).returncode, 0)
        put(r.wt, SPEC, "s\n")
        run("transport", r.main, r.wt)
        res = run("remove", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertNotIn(str(r.wt), git(r.main, "worktree", "list"))
        for suffix in (".base", ".undo", ".start", ""):
            self.assertFalse(os.path.exists(str(r.wt) + suffix))
        self.assertTrue((r.main / "node_modules/p/i.js").exists())

    def test_dispatcher_temp_parent_removed(self):
        r = Repo()
        self.addCleanup(r.close)
        wt = r.root / "sdd-x1" / "wt-c2"
        git(r.main, "worktree", "add", "-q", "-b", "c2", str(wt))
        self.assertEqual(run("remove", r.main, wt).returncode, 0)
        self.assertFalse(wt.parent.exists())
        self.assertTrue(r.root.exists())

    def test_uncommitted_work_is_kept(self):
        r = Repo()
        self.addCleanup(r.close)
        put(r.main, "AGENTS.md", "a\n")
        put(r.main, "node_modules/p/i.js", "1\n")
        self.assertEqual(run("setup", r.main, r.wt).returncode, 0)
        put(r.wt, "README.md", "edit without a commit\n")
        res = run("remove", r.main, r.wt)
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("worktree remove", res.stderr)
        self.assertEqual((r.wt / "README.md").read_text(encoding="utf-8"), "edit without a commit\n")
        self.assertTrue(os.path.isdir(str(r.wt) + ".base"))
        self.assertTrue((r.wt / "node_modules/p").is_symlink())

    def kept_repo(self, wt_env):
        """A worktree prepared by setup (a link, a set change transported) with MAIN/.env = A=1 and WORKTREE/.env."""
        r = Repo(ignore=GITIGNORE + ".env\nbuild/\n")
        self.addCleanup(r.close)
        put(r.main, "AGENTS.md", "a\n")
        put(r.main, "node_modules/p/i.js", "1\n")
        put(r.main, ".env", "A=1\n")
        self.assertEqual(run("setup", r.main, r.wt).returncode, 0)
        put(r.wt, SPEC, "s\n")
        self.assertEqual(run("transport", r.main, r.wt).returncode, 0)  # makes <WORKTREE>.undo
        if wt_env is not None:
            put(r.wt, ".env", wt_env)
        kept = r.main / ".git/sdd-kept" / ("wt-" + git(r.wt, "rev-parse", "HEAD").strip()[:12])
        return r, kept

    def in_place(self, r, links=True):
        for suffix in ("", ".base", ".undo", ".start", ".links"):
            self.assertTrue(os.path.exists(str(r.wt) + suffix), suffix)
        self.assertEqual((r.wt / "node_modules/p").is_symlink(), links)

    @marks.slow
    def test_untransported_copies_kept(self):
        """Requirements Untransported copies kept, Kept copy failure and Kept list without settings: one row each."""
        def changed(r, kept):
            os.chmod(r.wt / ".env", 0o600)
            res = run("remove", r.main, r.wt)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("kept: %s: .env\n" % kept, res.stdout)
            self.assertEqual(((kept / ".env").read_text(), os.stat(kept / ".env").st_mode & 0o777), ("C=3\n", 0o600))
            self.assertEqual(os.stat(kept).st_mode & 0o777, 0o700)
            self.assertEqual((r.main / ".env").read_text(), "A=1\n")
            self.assertFalse(r.wt.exists())

        def not_kept(r, kept):
            res = run("remove", r.main, r.wt)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertNotIn("kept:", res.stdout)
            self.assertFalse(kept.exists())
            self.assertFalse(r.wt.exists())

        def only_in_worktree(r, kept):
            put(r.wt, "build/out.js", "x\n")
            not_kept(r, kept)

        def copy_failed(r, kept):
            put(r.main, ".git/sdd-kept", "a file\n")
            res = run("remove", r.main, r.wt)
            self.assertEqual(res.returncode, 1, res.stdout)
            self.assertIn(str(kept), res.stderr)
            self.in_place(r)

        def repeated(r, kept):
            os.chmod(r.wt / ".env", 0o400)  # a read-only kept copy is still overwritten by the repeat
            git(r.main, "worktree", "lock", "--reason", "locked", str(r.wt))
            res = run("remove", r.main, r.wt)
            self.assertEqual(res.returncode, 1, res.stdout)
            self.assertIn("kept: %s: .env\n" % kept, res.stdout)
            self.in_place(r, links=False)  # unlinked before git refused: the record stays for the repeat
            git(r.main, "worktree", "unlock", str(r.wt))
            os.chmod(r.wt / ".env", 0o600)
            put(r.wt, ".env", "D=4\n")
            res = run("remove", r.main, r.wt)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertEqual((kept / ".env").read_text(), "D=4\n")
            for suffix in ("", ".base", ".start"):
                self.assertFalse(os.path.exists(str(r.wt) + suffix), suffix)

        def broken_settings(r, kept):
            put(r.main, "solo-sdd/config", "delivery.mode: maybe\n")
            res = run("remove", r.main, r.wt)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("settings", res.stderr)
            self.assertIn("kept: %s: .env\n" % kept, res.stdout)
            self.assertFalse(r.wt.exists())

        for name, wt_env, check in (("a changed ignored file kept", "C=3\n", changed),
                                    ("the same file is not kept", "A=1\n", not_kept),
                                    ("a file only in the worktree", None, only_in_worktree),
                                    ("the copy failed", "C=3\n", copy_failed),
                                    ("a repeated remove", "C=3\n", repeated),
                                    ("broken settings", "C=3\n", broken_settings)):
            with self.subTest(name):
                check(*self.kept_repo(wt_env))

    @marks.slow
    @settings(max_examples=marks.examples(25), deadline=None)
    @example(["differ", "differ"], "last")
    @example(["nested"], "first")
    @example(["same", "nested", "in_set", "link", "main_only", "wt_only"], None)
    @given(st.lists(st.sampled_from(["main_only", "wt_only", "same", "differ", "in_set", "link", "nested"]),
                    min_size=1, max_size=6),
           st.sampled_from([None, "first", "last"]))
    def test_untransported_copies_kept_property(self, kinds, fail_at):
        """Requirements Untransported copies kept and Kept copy failure: the kept set is not_carried; a failed copy
        deletes nothing; a repeat with the cause gone keeps the same set with the current contents."""
        r = Repo(ignore=GITIGNORE + "*.dat\n*.md\n")
        try:
            main, wt = str(r.main), str(r.wt)
            put(main, "node_modules/p/i.js", "1\n")
            rels = ["d%d/f.dat" % i if k == "nested" else "f%d.%s" % (i, "md" if k == "in_set" else "dat")
                    for i, k in enumerate(kinds)]
            for rel, k in zip(rels, kinds):
                if k != "wt_only":
                    put(main, rel, "m\n")
            self.assertEqual(call(sw.setup, main, wt)[0], 0)
            body = {}
            for i, (rel, k) in enumerate(zip(rels, kinds)):
                if k == "link":
                    os.symlink(os.path.join(main, rel), os.path.join(wt, rel))
                elif k != "main_only":
                    body[rel] = "m\n" if k == "same" else "w%d\n" % i
                    put(wt, rel, body[rel])
            want = sorted(rel for rel, k in zip(rels, kinds) if k in ("differ", "nested"))
            self.assertEqual(sw.not_carried(main, wt), want)
            kept = os.path.join(main, ".git/sdd-kept", "wt-" + git(wt, "rev-parse", "HEAD").strip()[:12])
            if fail_at and want:
                calls, target, real = [], 0 if fail_at == "first" else len(want) - 1, shutil.copy2

                def flaky(src, dst, **kw):
                    calls.append(src)
                    if len(calls) - 1 == target:
                        raise OSError("injected copy failure")
                    return real(src, dst, **kw)
                with mock.patch.object(sw.shutil, "copy2", flaky), self.assertRaises(OSError):
                    call(sw.remove, main, wt)
                self.assertTrue(os.path.isdir(wt) and os.path.isdir(wt + ".base") and os.path.exists(wt + ".start"))
                self.assertTrue(os.path.islink(os.path.join(wt, "node_modules/p")), "a link went before the copies")
                for rel in want:
                    body[rel] = "again %s\n" % rel
                    put(wt, rel, body[rel])
            code, out = call(sw.remove, main, wt)
            self.assertEqual(code, 0)
            got = sorted(os.path.relpath(os.path.join(d, f), kept) for d, _, fs in os.walk(kept) for f in fs)
            self.assertEqual(got, want)
            self.assertEqual("kept: %s: %s\n" % (kept, ", ".join(want)) in out, bool(want), out)
            self.assertEqual({rel: pathlib.Path(kept, rel).read_text() for rel in want}, {rel: body[rel] for rel in want})
            self.assertFalse(os.path.exists(wt) or os.path.exists(wt + ".base"))
        finally:
            r.close()


def build_dev_remote(root):
    """A bare origin of the Repo in root whose dev branch is one commit ahead of main, fetched into main."""
    main, remote, other = root / "main", root / "remote.git", root / "other"
    git(root, "init", "-q", "-b", "main", "--bare", str(remote))
    git(main, "remote", "add", "origin", str(remote))
    git(main, "branch", "dev")
    git(main, "push", "-q", "origin", "main", "dev")
    git(root, "clone", "-q", "-b", "dev", str(remote), str(other))
    put(other, "dev.txt", "d\n")
    git(other, "add", "-A")
    git(other, "commit", "-qm", "on dev")
    git(other, "push", "-q", "origin", "dev")
    git(main, "fetch", "-q", "origin")


class BaseBranchTests(unittest.TestCase):
    """Requirement: Base branch from settings (setup starts the worktree from delivery.base)."""

    def prepared(self, config):
        r = Repo(then=build_dev_remote)
        self.addCleanup(r.close)
        if config is not None:
            put(r.main, "solo-sdd/config", config)
        return r

    def head(self, repo, ref="HEAD"):
        return git(repo, "rev-parse", ref).strip()

    def test_fresh_worktree_starts_from_origin_base(self):
        r = self.prepared("delivery.mode: pr\ndelivery.base: dev\n")
        res = run("setup", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("start: origin/dev", res.stdout)
        dev = self.head(r.main, "origin/dev")
        self.assertNotEqual(dev, self.head(r.main, "main"))
        self.assertEqual(self.head(r.wt), dev)
        self.assertEqual(git(r.wt, "branch", "--show-current").strip(), "feat")
        self.assertEqual((r.root / "wt.start").read_text().strip(), dev)
        self.assertTrue((r.wt / "dev.txt").exists())

    def test_stale_local_branch_is_not_taken(self):  # mode from AGENTS.md, a teammate pushed to origin/dev
        r = self.prepared("delivery.base: dev\n")
        git(r.main, "worktree", "remove", "--force", str(r.wt))
        git(r.main, "branch", "-D", "feat")
        git(r.main, "worktree", "add", "-q", "-b", "feat", str(r.wt), "origin/dev")
        self.assertNotEqual(self.head(r.main, "dev"), self.head(r.main, "origin/dev"))
        res = run("setup", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(self.head(r.wt), self.head(r.main, "origin/dev"), "not moved back to the stale local dev")

    def test_never_moved_back(self):  # HEAD already contains the base: it stays
        r = self.prepared("delivery.base: dev\n")
        git(r.wt, "reset", "-q", "--keep", "origin/dev")
        put(r.wt, "ahead.txt", "a\n")
        git(r.wt, "add", "-A")
        git(r.wt, "commit", "-qm", "ahead")
        before = self.head(r.wt)
        res = run("setup", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertNotIn("start:", res.stdout)
        self.assertEqual(self.head(r.wt), before)

    def test_diverged_local_base_is_kept(self):  # local mode: a run merge in local dev, a teammate push on origin/dev
        r = self.prepared("delivery.base: dev\n")
        git(r.main, "checkout", "-q", "dev")
        put(r.main, "merged.txt", "m\n")
        git(r.main, "add", "merged.txt")
        git(r.main, "commit", "-qm", "run merge 1")
        git(r.main, "checkout", "-q", "main")
        git(r.main, "worktree", "remove", "--force", str(r.wt))
        git(r.main, "branch", "-D", "feat")
        git(r.main, "worktree", "add", "-q", "-b", "feat", str(r.wt), "dev")
        before = self.head(r.wt)
        res = run("setup", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertNotIn("start:", res.stdout)
        self.assertEqual(self.head(r.wt), before, "the run's local merge stays in the worktree")

    def test_local_branch_without_a_remote_ref(self):
        r = self.prepared("delivery.base: topic\n")
        git(r.main, "branch", "topic", "origin/dev")
        res = run("setup", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("start: topic", res.stdout)
        self.assertEqual(self.head(r.wt), self.head(r.main, "topic"))

    def test_without_the_key_nothing_moves(self):
        r = self.prepared("")
        before = self.head(r.wt)
        res = run("setup", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertNotIn("start:", res.stdout)
        self.assertEqual(self.head(r.wt), before)

    def test_own_commits_are_not_moved(self):
        r = self.prepared("delivery.mode: pr\ndelivery.base: dev\n")
        put(r.wt, "work.txt", "w\n")
        git(r.wt, "add", "-A")
        git(r.wt, "commit", "-qm", "work")
        before = self.head(r.wt)
        res = run("setup", r.main, r.wt)
        self.assertEqual(res.returncode, 1)
        self.assertIn("own commits (branch feat): not moved to origin/dev", res.stderr)
        self.assertEqual(self.head(r.wt), before)

    def test_broken_settings_and_missing_branch(self):
        r = self.prepared("delivery.base dev\n")
        before = self.head(r.wt)
        res = run("setup", r.main, r.wt)
        self.assertEqual(res.returncode, 1)
        self.assertIn("settings: solo-sdd/config:1", res.stderr)
        self.assertEqual(self.head(r.wt), before)
        put(r.main, "solo-sdd/config", "delivery.base: staging\n")
        res = run("setup", r.main, r.wt)
        self.assertEqual(res.returncode, 1)
        self.assertIn("delivery.base staging: neither origin/staging nor the local branch exists", res.stderr)
        self.assertEqual(self.head(r.wt), before)


class DiscardTests(unittest.TestCase):
    def prepared(self, agents=None):
        r = Repo()
        self.addCleanup(r.close)
        if agents:
            put(r.main, "AGENTS.md", agents)
        return r

    def assertKept(self, r, res):
        self.assertEqual(res.returncode, 1, res.stdout)
        self.assertIn(str(r.wt), git(r.main, "worktree", "list"))
        self.assertIn("feat", git(r.main, "branch", "--list", "feat"))
        for suffix in (".base", ".start"):
            self.assertTrue(os.path.exists(str(r.wt) + suffix))

    def test_failed_setup_is_discarded(self):
        r = self.prepared("## Working copy\n- Prepare: `echo x > junk.txt; exit 1`\n")
        put(r.main, "node_modules/p/i.js", "1\n")
        before = tree(r.main)
        self.assertEqual(run("setup", r.main, r.wt).returncode, 1)
        self.assertEqual((r.wt.parent / "wt.start").read_text().strip(), git(r.wt, "rev-parse", "HEAD").strip())
        self.assertNotEqual(run("remove", r.main, r.wt).returncode, 0)
        self.assertIn(str(r.wt), git(r.main, "worktree", "list"))
        res = run("discard", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("worktree discarded: feat", res.stdout)
        self.assertNotIn(str(r.wt), git(r.main, "worktree", "list"))
        self.assertEqual(git(r.main, "branch", "--list", "feat"), "")
        for suffix in (".base", ".start", ""):
            self.assertFalse(os.path.exists(str(r.wt) + suffix))
        self.assertEqual(tree(r.main), before)
        self.assertTrue((r.main / "node_modules/p/i.js").exists())

    @unittest.skipIf(os.geteuid() == 0, "root writes through a read-only mode")
    def test_later_link_failure_keeps_made_links_excluded(self):  # Worktree venv link: A later link fails
        r = Repo(ignore="openspec/\nAGENTS.md\n", tracked=["app/keep.txt"])
        self.addCleanup(r.close)
        put(r.main, "app/node_modules/p/i.js", "1\n")
        put(r.main, ".venv/bin/python", "x\n")
        os.chmod(r.wt, 0o555)  # app/ stays writable: app/node_modules is made, the root .venv link fails
        self.addCleanup(lambda: r.wt.exists() and os.chmod(r.wt, 0o755))
        self.assertEqual(run("setup", r.main, r.wt).returncode, 1)
        os.chmod(r.wt, 0o755)
        self.assertTrue((r.wt / "app/node_modules/.sdd-worktree").exists())
        self.assertIn("node_modules", (r.main / ".git/info/exclude").read_text().splitlines())
        self.assertEqual(git(r.wt, "status", "--short"), "")
        res = run("remove", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)

    def test_commit_in_branch_refuses(self):
        r = self.prepared()
        self.assertEqual(run("setup", r.main, r.wt).returncode, 0)
        put(r.wt, "new.txt", "n\n")
        git(r.wt, "add", "-A")
        git(r.wt, "commit", "-qm", "work")
        self.assertKept(r, run("discard", r.main, r.wt))

    def test_no_start_record_refuses(self):
        r = self.prepared()
        self.assertEqual(run("setup", r.main, r.wt).returncode, 0)
        os.unlink(str(r.wt) + ".start")
        res = run("discard", r.main, r.wt)
        self.assertEqual(res.returncode, 1)
        self.assertIn("no start record", res.stderr)
        self.assertIn(str(r.wt), git(r.main, "worktree", "list"))
        self.assertTrue(os.path.exists(str(r.wt) + ".base"))

    def test_start_commit_only_in_branch_refuses(self):
        r = self.prepared()
        put(r.wt, "new.txt", "n\n")
        git(r.wt, "add", "-A")
        git(r.wt, "commit", "-qm", "only here")
        self.assertEqual(run("setup", r.main, r.wt).returncode, 0)
        self.assertKept(r, run("discard", r.main, r.wt))

    def test_detached_head_keeps_branch(self):
        r = self.prepared()
        self.assertEqual(run("setup", r.main, r.wt).returncode, 0)
        git(r.wt, "checkout", "-q", "--detach")
        res = run("discard", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("worktree discarded: no branch", res.stdout)
        self.assertNotIn(str(r.wt), git(r.main, "worktree", "list"))
        self.assertIn("feat", git(r.main, "branch", "--list", "feat"))

    def test_git_failure_keeps_record(self):
        r = self.prepared()
        self.assertEqual(run("setup", r.main, r.wt).returncode, 0)
        git(r.main, "worktree", "lock", str(r.wt))
        res = run("discard", r.main, r.wt)
        self.assertEqual(res.returncode, 1)
        self.assertIn("git worktree remove", res.stderr)
        self.assertTrue(os.path.exists(str(r.wt) + ".start"))
        git(r.main, "worktree", "unlock", str(r.wt))
        lock = r.main / ".git/refs/heads/feat.lock"
        lock.write_text("")
        res = run("discard", r.main, r.wt)
        self.assertEqual(res.returncode, 1)
        self.assertIn("git branch -D", res.stderr)
        self.assertTrue(os.path.exists(str(r.wt) + ".start"))
        lock.unlink()

    def test_unreadable_head_refuses(self):
        r = self.prepared()
        self.assertEqual(run("setup", r.main, r.wt).returncode, 0)
        (r.wt / ".git").rename(r.wt / ".git-off")
        res = run("discard", r.main, r.wt)
        self.assertEqual(res.returncode, 1)
        self.assertIn("nothing removed", res.stderr)
        self.assertNotIn("its own commits", res.stderr)
        self.assertTrue(os.path.exists(str(r.wt) + ".start"))

    def test_dispatcher_temp_parent_removed(self):
        r = self.prepared()
        wt = r.root / "sdd-x1" / "wt-c2"
        git(r.main, "worktree", "add", "-q", "-b", "c2", str(wt))
        self.assertEqual(run("setup", r.main, wt).returncode, 0)
        self.assertEqual(run("discard", r.main, wt).returncode, 0)
        self.assertFalse(wt.parent.exists())
        self.assertTrue(r.root.exists())


MIB = 1024 * 1024
DOC = "docs/architecture.md"
IGNORED = "\n".join([GITIGNORE.rstrip(), DOC, "out/", ".stand-data/", "docs/dump.md", "tsconfig.tsbuildinfo", ".env"]) + "\n"


class IndividuallyIgnoredTests(unittest.TestCase):
    def make(self, doc="a\nb\nc\nd\n"):
        r = Repo(ignore=IGNORED, tracked=["docs/notes.md"])
        self.addCleanup(r.close)
        put(r.main, DOC, doc)
        return r

    def setup_ok(self, r):
        res = run("setup", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)

    def test_both_sides_merged(self):
        r = self.make()
        self.setup_ok(r)
        self.assertEqual((r.wt / DOC).read_text(), "a\nb\nc\nd\n")
        self.assertEqual((pathlib.Path(str(r.wt) + ".base") / DOC).read_text(), "a\nb\nc\nd\n")
        put(r.main, DOC, "M\na\nb\nc\nd\n")
        put(r.wt, DOC, "a\nb\nc\nd\nW\n")
        res = run("transport", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual((r.main / DOC).read_text(), "M\na\nb\nc\nd\nW\n")
        self.assertNotIn("not transported", res.stdout)

    def test_cyrillic_name(self):
        name = "docs/architecture-café.md"
        r = Repo(ignore=GITIGNORE + name + "\n", tracked=["docs/notes.md"])
        self.addCleanup(r.close)
        put(r.main, name, "a\n")
        self.setup_ok(r)
        put(r.wt, name, "a\nb\n")
        self.assertEqual(run("transport", r.main, r.wt).returncode, 0)
        self.assertEqual((r.main / name).read_text(), "a\nb\n")

    def test_ignored_folder_not_in_set(self):
        r = self.make()
        put(r.main, "out/app.md", "o\n")
        put(r.main, ".stand-data/s.md", "c\n")
        self.setup_ok(r)
        self.assertFalse((r.wt / "out").exists())
        self.assertFalse((r.wt / ".stand-data").exists())
        put(r.wt, "out/app.md", "changed\n")
        put(r.wt, ".stand-data/s.md", "changed\n")
        res = run("transport", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual((r.main / "out/app.md").read_text(), "o\n")
        self.assertNotIn("not transported", res.stdout)

    def test_ignored_folder_with_tracked_file(self):
        r = Repo(ignore=IGNORED, tracked=["docs/notes.md", "out/keep.txt"])
        self.addCleanup(r.close)
        put(r.main, "out/app.md", "o\n")
        put(r.main, "out/sub/b.md", "o\n")
        self.setup_ok(r)
        self.assertFalse((r.wt / "out/app.md").exists())
        self.assertFalse((r.wt / "out/sub/b.md").exists())
        self.assertEqual(os.listdir(str(r.wt) + ".base"), [])
        put(r.wt, "out/app.md", "changed\n")
        res = run("transport", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual((r.main / "out/app.md").read_text(), "o\n")
        self.assertNotIn("not transported", res.stdout)

    def test_generated_and_env_named(self):
        r = self.make()
        put(r.main, "tsconfig.tsbuildinfo", "t\n")
        put(r.main, ".env", "e\n")
        self.setup_ok(r)
        self.assertFalse((r.wt / "tsconfig.tsbuildinfo").exists())
        self.assertFalse((r.wt / ".env").exists())
        put(r.wt, "tsconfig.tsbuildinfo", "t2\n")
        put(r.wt, ".env", "e2\n")
        res = run("transport", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("not transported: .env, tsconfig.tsbuildinfo", res.stdout)
        self.assertEqual((r.main / "tsconfig.tsbuildinfo").read_text(), "t\n")
        self.assertEqual((r.main / ".env").read_text(), "e\n")

    def test_big_document_named(self):
        r = self.make()
        put(r.main, "docs/dump.md", "x\n" * (3 * MIB))
        self.setup_ok(r)
        self.assertFalse((r.wt / "docs/dump.md").exists())
        put(r.wt, "docs/dump.md", "y\n" * (3 * MIB))
        res = run("transport", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("not transported: docs/dump.md", res.stdout)
        self.assertEqual((r.main / "docs/dump.md").read_text(), "x\n" * (3 * MIB))

    def test_linked_folder_from_the_setting(self):
        """Requirement: Individually ignored files, scenario Linked folders from the setting."""
        r = Repo(ignore=GITIGNORE + "vendor/notes.md\nsolo-sdd/\n")
        self.addCleanup(r.close)
        put(r.main, "solo-sdd/config", "worktree.links: node_modules, vendor\n")
        put(r.main, "vendor/notes.md", "v\n")
        self.setup_ok(r)
        self.assertTrue((r.wt / "vendor").is_symlink())
        self.assertEqual(os.path.realpath(r.wt / "vendor"), os.path.realpath(r.main / "vendor"))
        self.assertNotIn("vendor/notes.md", tree(str(r.wt) + ".base"))

    def test_equal_or_wt_only_not_named(self):
        r = self.make()
        put(r.main, "tsconfig.tsbuildinfo", "t\n")
        self.setup_ok(r)
        put(r.wt, "tsconfig.tsbuildinfo", "t\n")
        put(r.wt, ".env", "only in the worktree\n")
        res = run("transport", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertNotIn("not transported", res.stdout)
        self.assertFalse((r.main / ".env").exists())

    def test_links_skipped(self):
        r = self.make()
        (r.main / "docs/target.md").write_text("t\n")
        os.symlink("target.md", r.main / "docs/dump.md")
        os.symlink("docs", r.main / ".env")
        self.setup_ok(r)
        self.assertFalse(os.path.lexists(r.wt / "docs/dump.md"))
        (r.wt / "docs/dump.md").write_text("w\n")
        os.symlink("elsewhere", r.wt / ".env")
        res = run("transport", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertNotIn("not transported", res.stdout)

    def test_linked_folders_skipped(self):
        names = ["pkg/node_modules/readme.md", ".venv/readme.md"]
        r = Repo(ignore=GITIGNORE.replace("node_modules/\n", "") + "".join(x + "\n" for x in names))
        self.addCleanup(r.close)
        for name in names:
            put(r.main, name, "m\n")
        self.setup_ok(r)
        self.assertEqual(sorted(tree(str(r.wt) + ".base")), [])
        put(r.wt, names[0], "w\n")
        res = run("transport", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertNotIn("not transported", res.stdout)
        for name in names:
            self.assertEqual((r.main / name).read_text(), "m\n")

    def test_conflict(self):
        r = self.make()
        self.setup_ok(r)
        put(r.main, DOC, "M\nb\nc\nd\n")
        put(r.wt, DOC, "W\nb\nc\nd\n")
        before = tree(r.main)
        res = run("transport", r.main, r.wt)
        self.assertEqual(res.returncode, 3)
        self.assertIn(DOC, res.stdout)
        self.assertEqual(tree(r.main), before)

    def test_refresh_brings_main_edit(self):
        r = self.make()
        self.setup_ok(r)
        put(r.main, DOC, "M\na\nb\nc\nd\n")
        put(r.wt, DOC, "a\nb\nc\nd\nW\n")
        res = run("refresh", r.main, r.wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual((r.wt / DOC).read_text(), "M\na\nb\nc\nd\nW\n")
        self.assertEqual((pathlib.Path(str(r.wt) + ".base") / DOC).read_text(), "M\na\nb\nc\nd\n")

    def test_undo_returns_document(self):
        r = self.make()
        self.setup_ok(r)
        put(r.main, DOC, "M\na\nb\nc\nd\n")
        before = tree(r.main)
        put(r.wt, DOC, "a\nb\nc\nd\nW\n")
        self.assertEqual(run("transport", r.main, r.wt).returncode, 0)
        self.assertNotEqual(tree(r.main), before)
        self.assertEqual(run("undo", r.main, r.wt).returncode, 0)
        self.assertEqual(tree(r.main), before)

    def test_remove_cleans_list(self):
        r = self.make()
        self.setup_ok(r)
        self.assertEqual(run("remove", r.main, r.wt).returncode, 0)
        self.assertFalse(os.path.exists(str(r.wt) + ".base"))


class IndividuallyIgnoredPropertyTests(unittest.TestCase):
    @marks.slow
    @settings(max_examples=marks.examples(60), deadline=None)
    @example(1, ".md", "docs/x", True, True, 0)
    @example(1, ".md", "docs/x", True, True, 1)
    @example(0, ".md", "out/x", True, False, 0)
    @example(0, ".log", "docs/x", True, False, 0)
    @given(st.sampled_from([0, 1]), st.sampled_from([".md", ".txt", ".rst", ".adoc", ".MD", ".log", ".json", ""]),
           st.sampled_from(["docs/x", "out/x", "docs/.env", "docs/.env.local"]),
           st.booleans(), st.booleans(), st.sampled_from([-1, 0, 1]))
    def test_individually_ignored_round_trip(self, big, ext, stem, edit_main, edit_wt, delta):
        rel = stem + ext
        r = Repo(ignore=GITIGNORE + "out/\n" + rel + "\n", tracked=["docs/notes.md"])
        try:
            pad = (MIB + delta - 6) if big else 0
            body = "a\nb\nc\n" + "p" * pad + ("\n" if not big else "")
            put(r.main, rel, body)
            self.assertEqual(run("setup", r.main, r.wt).returncode, 0)
            carried = (not rel.startswith("out/") and rel.lower().endswith((".md", ".txt", ".rst", ".adoc"))
                       and not os.path.basename(rel).startswith(".env")
                       and len(body.encode()) <= MIB)
            self.assertEqual(rel in tree(str(r.wt) + ".base"), carried, "snapshot")
            if not carried and os.path.exists(r.wt / rel):
                self.fail("copy outside the set: " + rel)
            if edit_main:
                put(r.main, rel, "M\n" + body)
            if edit_wt:
                put(r.wt, rel, body + "W\n")
            before = tree(r.main)
            res = run("transport", r.main, r.wt)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            got = (r.main / rel).read_bytes()
            if carried and edit_wt:
                want = ("M\n" if edit_main else "") + body + "W\n"
                self.assertEqual(got, want.encode())
            else:
                self.assertEqual(tree(r.main), before)
            named = edit_wt and not carried and not rel.startswith("out/")
            self.assertEqual("not transported: " + rel in res.stdout, named, res.stdout)
            self.assertEqual(run("undo", r.main, r.wt).returncode, 0)
            self.assertEqual(tree(r.main), before, "undo did not restore MAIN")
        finally:
            r.close()


@st.composite
def scenario(draw):
    base = ["l%d" % i for i in range(draw(st.integers(0, 7)))]
    m = draw(st.none() | st.integers(0, max(len(base) - 1, 0)))
    w = draw(st.none() | st.integers(0, max(len(base) - 1, 0)))
    if not base:
        m = w = None
    if m is not None and w is not None:
        assume(m == w or abs(m - w) > 1)
    return dict(base=base, m=m, w=w, wt_new=draw(st.booleans()), drop=draw(st.booleans()),
                main_tasks=draw(st.booleans()), agents_wt=draw(st.booleans()))


OPS = ["file", "edit", "delete", "add", "commit", "branch", "back", "detach"]


class PropertyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = Repo()

    @classmethod
    def tearDownClass(cls):
        cls.r.close()

    def reset(self, base):
        r = self.r
        shutil.rmtree(r.main / "openspec", ignore_errors=True)
        shutil.rmtree(r.wt / "openspec", ignore_errors=True)
        for p in (r.main / "AGENTS.md", r.wt / "AGENTS.md"):
            if p.exists():
                p.unlink()
        shutil.rmtree(str(r.wt) + ".base", ignore_errors=True)
        shutil.rmtree(str(r.wt) + ".undo", ignore_errors=True)
        put(r.main, SPEC, "".join(x + "\n" for x in base))
        put(r.main, TASKS, "t\n")
        put(r.main, "AGENTS.md", "a\n")
        self.assertEqual(sw.setup(str(r.main), str(r.wt)), 0)

    @marks.slow
    @settings(max_examples=marks.examples(150), deadline=None)
    @given(scenario())
    def test_ignored_artifacts_transport_property(self, sc):
        r = self.r
        base = sc["base"]
        self.reset(base)
        main_lines, wt_lines = list(base), list(base)
        if sc["m"] is not None:
            main_lines[sc["m"]] = "MAIN"
            put(r.main, SPEC, "".join(x + "\n" for x in main_lines))
        if sc["w"] is not None:
            wt_lines[sc["w"]] = "WT"
        if not base and sc["wt_new"]:
            wt_lines = ["WT"]
        put(r.wt, SPEC, "".join(x + "\n" for x in wt_lines))
        if sc["agents_wt"]:
            put(r.wt, "AGENTS.md", "a\nwt\n")
        if sc["main_tasks"]:
            put(r.main, TASKS, "t-main\n")
        if sc["drop"]:
            shutil.rmtree(r.wt / "openspec/changes/x")
        conflict = (sc["m"] is not None and sc["m"] == sc["w"]) or (sc["drop"] and sc["main_tasks"])
        before = tree(r.main)
        code = sw.transport(str(r.main), str(r.wt))
        if conflict:
            self.assertEqual(code, 3)
            self.assertEqual(tree(r.main), before, "MAIN changed on conflict")
            return
        self.assertEqual(code, 0)
        got = (r.main / SPEC).read_text().splitlines()
        if sc["m"] is not None:
            self.assertEqual(got[sc["m"]], "MAIN")
        if sc["w"] is not None:
            self.assertEqual(got[sc["w"]], "WT")
        if sc["m"] is None:
            self.assertEqual(got, (r.wt / SPEC).read_text().splitlines())
        if sc["agents_wt"]:
            self.assertEqual((r.main / "AGENTS.md").read_text(), "a\nwt\n")
        self.assertEqual((r.main / "openspec/changes/x").exists(), not sc["drop"])
        if tree(r.main) != before:
            self.assertEqual(sw.undo(str(r.main), str(r.wt)), 0)
            self.assertEqual(tree(r.main), before, "undo did not restore MAIN")

    @marks.slow
    @settings(max_examples=marks.examples(60), deadline=None)
    @example("transport", "file", "same")
    @example("transport", "folder", "deleted")
    @example("refresh", "file", "changed")
    @example("refresh", "broken", "changed")
    @example("refresh", "folder", "new")
    @given(st.sampled_from(["transport", "refresh"]), st.sampled_from(["file", "broken", "into_main", "folder"]),
           st.sampled_from(["same", "changed", "deleted", "new"]))
    def test_symlinked_artifacts_property(self, cmd, kind, in_main):
        """Requirement: Symlinked artifacts. MAIN's copy, the snapshot, the link and its target stay, the other
        artifact is carried. Fails without the symlink check in plan, and without it in refresh."""
        r = self.r
        self.reset(["s"])
        out = r.root / "outside"
        shutil.rmtree(out, ignore_errors=True)
        put(out, "cap/spec.md", "outside\n")
        link, target = {"file": (r.wt / SPEC, out / "cap/spec.md"), "broken": (r.wt / SPEC, out / "gone.md"),
                        "into_main": (r.wt / SPEC, r.main / SPEC), "folder": (r.wt / "openspec/specs", out)}[kind]
        if kind == "folder":
            shutil.rmtree(link)
        else:
            link.unlink()
        os.symlink(target, link)
        if in_main == "changed":
            put(r.main, SPEC, "M\n")
        elif in_main == "deleted":
            (r.main / SPEC).unlink()
        elif in_main == "new" and kind == "folder":
            put(r.main, "openspec/specs/cap/new.md", "n\n")
        src, dst = (r.wt, r.main) if cmd == "transport" else (r.main, r.wt)
        put(src, "AGENTS.md", "a\nmore\n")
        base = pathlib.Path(str(r.wt) + ".base")

        def state():
            return tree(r.main / "openspec"), tree(base / "openspec"), tree(out), os.readlink(link)
        before, err = state(), io.StringIO()
        with contextlib.redirect_stderr(err):
            code, text = call(getattr(sw, cmd), str(r.main), str(r.wt))
        self.assertEqual(code, 0, text)
        self.assertEqual(state(), before)
        self.assertEqual((dst / "AGENTS.md").read_text(), "a\nmore\n")
        self.assertIn(SPEC, err.getvalue())
        self.assertEqual("not transported: %s (symlink)" % SPEC in text, cmd == "transport")

    @marks.slow
    @settings(max_examples=marks.examples(60), deadline=None)
    @example("transport", "folder", 2, "add")
    @example("transport", "file", 0, "change")
    @example("transport", "folder", 1, "delete")
    @example("transport", "loop", 1, "same")
    @example("refresh", "folder", 2, "same")
    @given(st.sampled_from(["plan", "transport", "refresh"]), st.sampled_from(["folder", "file", "broken", "loop"]),
           st.integers(0, 2), st.sampled_from(["add", "change", "delete", "same"]))
    def test_links_in_the_main_folder_property(self, cmd, kind, up, op):
        """Requirement: Links in the main folder; Refresh and undo past a link. SPEC itself (up 0) or a folder above it
        is a link in MAIN: the target, the snapshot and WORKTREE's copy stay. Fails without the question about MAIN in
        plan (add, change, delete), and without it in refresh."""
        r = self.r
        self.reset(["s"])
        rel = SPEC if op != "add" else SPEC.replace("spec.md", "new.md")
        parts = SPEC.split("/")
        link = r.main.joinpath(*parts[:len(parts) - up]) if up or op != "add" else r.main / rel
        out = r.root / "outside"
        shutil.rmtree(out, ignore_errors=True)
        for name in ("spec.md", "new.md"):
            put(out, "/".join(parts[len(parts) - up:-1] + [name]), "s\n" if op == "delete" else "outside\n")
        shutil.rmtree(link) if link.is_dir() else link.unlink(missing_ok=True)
        os.symlink({"folder": out if up else out / "spec.md", "file": out / "spec.md" if up < 2 else out / "cap/spec.md",
                    "broken": out / "gone", "loop": link}[kind], link)
        if op == "delete":
            (r.wt / rel).unlink()
        elif op != "same":
            put(r.wt, rel, "W\n")
        put(r.main if cmd == "refresh" else r.wt, "AGENTS.md", "a\nmore\n")
        base = pathlib.Path(str(r.wt) + ".base")

        def state():
            return tree(out), os.readlink(link), tree(base / "openspec"), tree(r.wt / "openspec")
        before, err = state(), io.StringIO()
        with contextlib.redirect_stderr(err):
            if cmd != "refresh" and op != "same":
                with self.assertRaisesRegex(RuntimeError, "a symlink in MAIN.*" + rel):
                    sw.transport(str(r.main), str(r.wt)) if cmd == "transport" else sw.plan(str(r.main), str(r.wt))
                self.assertEqual((r.main / "AGENTS.md").read_text(), "a\n")
            elif cmd == "plan":
                self.assertEqual(list(sw.plan(str(r.main), str(r.wt))[0]), ["AGENTS.md"])
            else:
                code, text = call(getattr(sw, cmd), str(r.main), str(r.wt))
                self.assertEqual(code, 0, text)
                self.assertEqual((r.wt / "AGENTS.md").read_text(), (r.main / "AGENTS.md").read_text())
        self.assertEqual(state(), before)
        if cmd == "refresh" and (up or op != "add"):  # else the link is no path of the snapshot
            self.assertIn("a symlink in MAIN: " + SPEC, err.getvalue())

    @marks.slow
    @settings(max_examples=marks.examples(40), deadline=None)
    @example(frozenset())
    @example(frozenset(ARTIFACTS))
    @given(st.frozensets(st.sampled_from(ARTIFACTS)))
    def test_worktree_setup_property(self, tracked):
        r = Repo(ignore="".join(x + "\n" for x in ARTIFACTS if x not in tracked))
        try:
            for rel in ARTIFACTS:
                put(r.main, rel, SECTION if rel == "AGENTS.md" else "t\n")
            if tracked:
                git(r.main, "add", "-f", *tracked)
                git(r.main, "commit", "-qm", "artifacts")
                git(r.wt, "merge", "-q", "--ff-only", "main")
            self.assertEqual(sw.setup(str(r.main), str(r.wt)), 0)
            base = str(r.wt) + ".base"
            self.assertTrue(os.path.isdir(base), "no snapshot")
            self.assertEqual(set(tree(base)), set(ARTIFACTS) - tracked)
            before = tree(r.main), tree(r.wt)
            self.assertEqual(sw.refresh(str(r.main), str(r.wt)), 0)
            self.assertEqual(sw.transport(str(r.main), str(r.wt)), 0)
            self.assertEqual((tree(r.main), tree(r.wt)), before)
        finally:
            r.close()

    @marks.slow
    @settings(max_examples=marks.examples(40), deadline=None)
    @given(st.lists(st.sampled_from(OPS), max_size=7))
    @example([])
    @example(["commit", "branch"])
    @example(["commit", "back"])
    @example(["commit", "detach"])
    def test_discard_unused_worktree_property(self, ops):
        r = Repo()
        try:
            self.assertEqual(run("setup", r.main, r.wt).returncode, 0)
            start = git(r.wt, "rev-parse", "HEAD").strip()
            for n, op in enumerate(ops):
                if op == "file":
                    put(r.wt, "f%d.txt" % n, "x\n")
                elif op == "edit":
                    put(r.wt, "README.md", "e%d\n" % n)
                elif op == "delete":
                    if (r.wt / "README.md").exists():
                        (r.wt / "README.md").unlink()
                elif op == "add":
                    git(r.wt, "add", "-A")
                elif op == "commit":
                    git(r.wt, "add", "-A")
                    git(r.wt, "commit", "--allow-empty", "-qm", "x")
                elif op == "branch":
                    git(r.wt, "checkout", "-q", "-b", "b%d" % n)
                elif op == "back":
                    git(r.wt, "checkout", "-q", "-f", "-b", "b%d" % n, start)
                else:
                    git(r.wt, "checkout", "-q", "-f", "--detach", start)
            want = git(r.wt, "rev-parse", "HEAD").strip() == start
            refs = ("rev-list", "--branches", "--tags", "--remotes")
            before = set(git(r.main, *refs).split())
            res = run("discard", r.main, r.wt)
            self.assertEqual(res.returncode == 0, want, res.stderr)
            self.assertLessEqual(before, set(git(r.main, *refs).split()))
            if want:
                self.assertFalse(r.wt.exists())
            else:
                for suffix in ("", ".base", ".start"):
                    self.assertTrue(os.path.exists(str(r.wt) + suffix))
        finally:
            r.close()


class CommandAfterRefreshPropertyTests(unittest.TestCase):
    @marks.slow
    @settings(max_examples=marks.examples(30), deadline=None)
    @example(0, 0)
    @example(0, 1)
    @example(20, 1)
    @example(21, 255)
    @example(100, 1)
    @example(100, 0)
    @given(st.integers(0, 100), st.integers(0, 255))
    def test_command_after_refresh_property(self, lines, code):
        cmd = "awk 'BEGIN { for (i = 1; i <= %d; i++) print \"out-\" i; exit %d }'" % (lines, code)
        r = Repo()
        try:
            put(r.main, "AGENTS.md", AFTER % cmd)
            put(r.main, SPEC, "s\n")
            self.assertEqual(call(sw.setup, str(r.main), str(r.wt))[0], 0)
            put(r.main, SPEC, "s2\n")
            got, out = call(sw.refresh, str(r.main), str(r.wt))
            self.assertEqual(got == 4, code != 0, out)
            self.assertEqual(got, 4 if code else 0, out)
            printed = [x for x in out.splitlines() if x.startswith("out-")]
            self.assertLessEqual(len(printed), 20, "printed more than 20 lines of output")
            want = ["out-%d" % i for i in range(1, lines + 1)][-20:] if code else []
            self.assertEqual(printed, want, "not the last lines of output")
            self.assertEqual(out.splitlines()[-1], "after refresh: %s — code %d" % (cmd, code))
            self.assertEqual((pathlib.Path(str(r.wt) + ".base") / SPEC).read_text(), "s2\n", "snapshot not updated")
            self.assertEqual((r.wt / SPEC).read_text(), "s2\n")
        finally:
            r.close()


if __name__ == "__main__":
    unittest.main()
