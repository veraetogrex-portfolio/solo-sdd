#!/usr/bin/env python3
"""solo-sdd init: the solo-sdd/ tree from the package templates, the settings with questions and flags; temporary repositories."""
import contextlib, io, os, select, shutil, subprocess, sys, tempfile, time, unittest
import marks
from unittest import mock

from hypothesis import example, given, settings, strategies as st

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
from solo_sdd import cli, init, rules_block  # noqa: E402
from solo_sdd import settings as project_settings  # noqa: E402

FILES = ("solo-sdd/project.md", "solo-sdd/analyze.md", "docs/waiting.md")
TREE = FILES + ("solo-sdd/specs", "solo-sdd/changes")
CONFIG = "solo-sdd/config"


def snapshot(root):
    """Every file and folder under root (no .git): {path: bytes, folder: None}."""
    out = {}
    for d, dirs, names in os.walk(root):
        dirs[:] = [x for x in dirs if x != ".git"]
        for x in dirs:
            out[os.path.relpath(os.path.join(d, x), root)] = None
        for n in names:
            p = os.path.join(d, n)
            with open(p, "rb") as f:
                out[os.path.relpath(p, root)] = f.read()
    return out


class Env:
    """A temporary project with its own HOME; PATH holds only /usr/bin:/bin, so no openspec or gh is reachable."""

    def __init__(self, git=True):
        self.tmp = tempfile.TemporaryDirectory()
        self.proj = os.path.join(self.tmp.name, "proj")
        os.makedirs(self.proj)
        if git:  # a repository whose history git cannot read (log.date): detection says "authors unknown"
            for args in (("init", "-q", self.proj), ("-C", self.proj, "config", "log.date", "unreadable")):
                subprocess.run(["git", "-c", "init.defaultBranch=main", *args], check=True, capture_output=True,
                               stdin=subprocess.DEVNULL)
        self.home = os.path.join(self.tmp.name, "home")
        os.makedirs(self.home)
        self.patch = mock.patch.dict(os.environ, {"PATH": "/usr/bin:/bin", "HOME": self.home})
        self.calls = []

    def __enter__(self):
        self.patch.start()
        return self

    def __exit__(self, *a):
        self.patch.stop()
        self.tmp.cleanup()

    def write(self, rel, text):
        p = os.path.join(self.proj, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write(text)

    def init(self, *flags, answers=None):
        """init.main on the project with stdin not a terminal; answers: lines for the questions (then asked)."""
        buf, lines = io.StringIO(), list(answers or [])

        def read(prompt):
            print(prompt)
            if not lines:
                raise EOFError
            return lines.pop(0)
        argv = [self.proj, *flags]
        real = subprocess.Popen

        def only_git_gh(args, *a, **k):
            self.calls.append(list(args))
            assert os.path.basename(args[0]) in ("git", "gh"), "external program %s" % args[0]
            return real(args, *a, **k)
        with contextlib.redirect_stdout(buf), mock.patch.object(sys, "stdin", io.StringIO()), \
                mock.patch.object(subprocess, "Popen", only_git_gh):
            if answers is None:
                code = init.main(argv)
            else:
                with mock.patch.object(sys.stdin, "isatty", return_value=True), mock.patch.object(init, "input", read, create=True):
                    code = init.main(argv)
        return code, buf.getvalue()

    def config(self):
        with open(os.path.join(self.proj, CONFIG), encoding="utf-8") as f:
            return f.read()


class InitTest(unittest.TestCase):
    def test_new_project(self):
        with Env() as e:
            code, out = e.init()
            self.assertEqual(code, 0, out)
            files = snapshot(e.proj)
            for rel in TREE:
                self.assertIn(rel, files)
            with open(os.path.join(REPO, "templates/solo-sdd/project.md"), "rb") as f:
                self.assertEqual(files["solo-sdd/project.md"], f.read())
            lines = out.splitlines()
            self.assertEqual(lines[-1], "next: /project-init")
            self.assertEqual(sorted(l for l in lines if l.startswith("created ")),
                             sorted(["created " + r + ("/" if r in TREE[3:] else "") for r in TREE] + ["created " + CONFIG]
                                    + ["created the solo-sdd rules block in AGENTS.md", "created CLAUDE.md"]))
            self.assertNotIn("openspec", out)
            p = subprocess.run([sys.executable, "-m", "solo_sdd", "validate", "--all"], cwd=e.proj, capture_output=True,
                               text=True, stdin=subprocess.DEVNULL, env=dict(os.environ, PYTHONPATH=REPO))
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def test_repeat(self):
        with Env() as e:
            e.init()
            before = snapshot(e.proj)
            code, out = e.init()
            self.assertEqual(code, 0)
            self.assertEqual(snapshot(e.proj), before)
            self.assertNotIn("created", out)
            self.assertEqual(out.splitlines()[-1], "next: /project-init")

    def test_not_repo(self):
        with Env(git=False) as e:
            code, out = e.init()
            self.assertEqual(code, 1)
            self.assertIn("not a git repository: git init", out.splitlines())
            self.assertEqual(snapshot(e.proj), {})

    def test_openspec_project(self):
        with Env() as e:
            e.write("openspec/config.yaml", "schema: solo\n")
            before = snapshot(e.proj)
            code, out = e.init()
            self.assertEqual(code, 0)
            self.assertEqual(snapshot(e.proj), before)
            self.assertIn("solo-sdd import openspec", out)
            self.assertFalse([l for l in out.splitlines() if l.startswith("created ")], out)

    def test_openspec_next_to_solo_sdd(self):
        with Env() as e:
            e.write("openspec/config.yaml", "schema: solo\n")
            e.write("solo-sdd/project.md", "# Own\n")
            code, out = e.init()
            self.assertEqual(code, 0)
            self.assertEqual(snapshot(e.proj)["solo-sdd/project.md"], b"# Own\n")
            self.assertIn("created solo-sdd/specs/", out.splitlines())

    def test_cli_arguments(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main(["init", "a", "b"]), 2)

    @marks.slow
    @settings(max_examples=marks.examples(40), deadline=None)
    @given(st.dictionaries(st.sampled_from(FILES), st.text()))
    def test_project_init_tree_property(self, existing):
        """Project init tree: an existing file keeps every byte, a second run creates and changes nothing."""
        with Env() as e:
            for rel, text in existing.items():
                e.write(rel, text)
            before = snapshot(e.proj)
            self.assertEqual(e.init()[0], 0)
            first = snapshot(e.proj)
            for rel, data in before.items():
                self.assertEqual(first[rel], data, rel)
            code, out = e.init()
            self.assertEqual(code, 0)
            self.assertNotIn("created", out)
            self.assertEqual(snapshot(e.proj), first)


BLOCK = "# solo-sdd:begin\n.claude/worktrees/\n.env\n.env.*\n!.env.example\n# solo-sdd:end\n"


class WorktreeFolderIgnored(unittest.TestCase):
    """Requirement: Built-in worktree folder ignored (solo-sdd init)."""

    def gitignore(self, e):
        with open(os.path.join(e.proj, ".gitignore"), encoding="utf-8", newline="") as f:
            return f.read()

    def test_no_line_then_a_repeat(self):
        with Env() as e:
            e.write(".gitignore", "node_modules\n")
            self.assertEqual(e.init()[0], 0)
            self.assertEqual(self.gitignore(e), "node_modules\n" + BLOCK)
            r = subprocess.run(["git", "-C", e.proj, "check-ignore", ".claude/worktrees/a"], capture_output=True,
                               text=True, stdin=subprocess.DEVNULL)
            self.assertEqual(r.stdout, ".claude/worktrees/a\n")
            code, out = e.init()
            self.assertEqual((code, self.gitignore(e).count(".claude/worktrees/\n")), (0, 1), out)

    def test_the_rule_already_exists_as_another_line(self):
        with Env() as e:
            e.write(".gitignore", ".claude/\n")
            self.assertEqual(e.init()[0], 0)
            self.assertNotIn(".claude/worktrees/", self.gitignore(e))

    def test_a_broken_block_in_init(self):
        with Env() as e:
            e.write(".gitignore", "a\n# solo-sdd:begin\nx\n")
            code, out = e.init("--yes")
            self.assertEqual(code, 1)
            self.assertIn(".gitignore:2", out)
            self.assertFalse(os.path.lexists(os.path.join(e.proj, "solo-sdd")))
            self.assertEqual(self.gitignore(e), "a\n# solo-sdd:begin\nx\n")


def config_values(text):
    from solo_sdd import settings as conf
    return conf.parse_settings(text)


class QuestionsAndFlags(unittest.TestCase):
    """Requirement: Questions and flags; Requirement: Proposed settings (the written comments)."""

    def test_non_interactive(self):
        with Env() as e:
            code, out = e.init("--team", "--agents", "claude", "--set", "dispatch.limit=3")
            self.assertEqual(code, 0, out)
            self.assertNotIn("[", out)
            v = config_values(e.config())
            self.assertEqual((v["mode"], v["agents"], v["dispatch.limit"]), ("team", "claude, other", "3"))

    def test_closed_stdin_cli(self):
        """stdin closed (sys.stdin is None) and, below, stdin from /dev/null: no question, no crash."""
        with Env() as e:
            p = subprocess.run(["/bin/sh", "-c", 'exec "$0" -m solo_sdd init --solo <&-', sys.executable], cwd=e.proj,
                               capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=REPO), timeout=60)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertNotIn("[", p.stdout)
            self.assertIn("mode: solo\n", e.config())
        with Env() as e:
            p = subprocess.run([sys.executable, "-m", "solo_sdd", "init"], cwd=e.proj, capture_output=True, text=True,
                               stdin=subprocess.DEVNULL, env=dict(os.environ, PYTHONPATH=REPO), timeout=60)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertNotIn("[", p.stdout)

    def test_only_git_and_gh(self):
        """Project detection calls no program besides git and gh: the Env guard records them and refuses any other."""
        with Env() as e:
            subprocess.run(["git", "remote", "add", "origin", "https://example.com/x.git"], cwd=e.proj, check=True,
                           stdin=subprocess.DEVNULL)
            self.assertEqual(e.init()[0], 0)
            self.assertEqual(sorted({c[0] for c in e.calls}), ["gh", "git"])
            self.assertIn("branch protection unknown", e.config())
        with Env() as e, mock.patch.object(init.setup_detect, "_out", lambda cmd, cwd: subprocess.run(["ls"])):
            self.assertRaises(AssertionError, e.init)

    def test_proposals_with_reasons(self):
        with Env() as e:
            self.assertEqual(e.init()[0], 0)
            text = e.config()
            self.assertIn("# mode: authors unknown, no CODEOWNERS, no remote\nmode: solo\n", text)
            self.assertIn("# agents: other: always\nagents: other\n", text)
            self.assertIn("# delivery.mode: no remote\ndelivery.mode: local\n", text)

    def ci_project(self, e, workflow):
        subprocess.run(["git", "remote", "add", "origin", "https://example.com/x.git"], cwd=e.proj, check=True,
                       stdin=subprocess.DEVNULL)
        if workflow:
            e.write(".github/workflows/test.yml", "on: push\n")

    def test_a_remote_with_ci(self):
        with Env() as e:
            self.ci_project(e, True)
            code, out = e.init("--yes")
            self.assertEqual(code, 0, out)
            self.assertIn("# delivery.mode: remote origin, CI .github/workflows/test.yml\ndelivery.mode: pr\n", e.config())
            self.assertNotIn("CI workflow", out)

    def test_a_remote_without_ci(self):
        with Env() as e:
            self.ci_project(e, False)
            code, out = e.init("--yes")
            self.assertEqual(code, 0, out)
            self.assertIn("# delivery.mode: remote origin, no CI workflow in .github/workflows\ndelivery.mode: local\n",
                          e.config())
            self.assertIn(init.NO_CI, out)

    def test_pr_chosen_without_ci(self):
        with Env() as e:
            self.ci_project(e, False)
            code, out = e.init("--yes", "--delivery", "pr")
            self.assertEqual(code, 0, out)
            self.assertIn("# delivery.mode: chosen; proposed local: remote origin, no CI workflow in .github/workflows\n"
                          "delivery.mode: pr\n", e.config())
            self.assertIn(init.NO_CI, out)

    def test_yes_on_terminal(self):
        with Env() as e:
            code, out = e.init("--yes", answers=["team"])
            self.assertEqual(code, 0)
            self.assertNotIn("[", out)
            self.assertIn("mode: solo\n", e.config())

    def test_questions(self):
        with Env() as e:
            code, out = e.init(answers=["cloud", "team", "", "pr"])
            self.assertEqual(code, 0, out)
            for prompt in ("mode (solo, team) [solo]: ", "agents (claude, codex, cursor, other) [other]: ",
                           "delivery.mode (local, pr) [local]: "):
                self.assertIn(prompt, out)
            self.assertIn("mode takes solo, team, not 'cloud'", out)
            self.assertIn("mode: proposed solo (authors unknown, no CODEOWNERS, no remote)", out)
            text = e.config()
            self.assertIn("# mode: chosen; proposed solo: authors unknown, no CODEOWNERS, no remote\nmode: team\n", text)
            self.assertIn("delivery.mode: pr\n", text)

    def test_flag_answers_its_question(self):
        with Env() as e:
            code, out = e.init("--delivery", "pr", answers=[])
            self.assertEqual(code, 0)
            self.assertNotIn("delivery.mode (local, pr)", out)
            self.assertIn("mode (solo, team) [solo]: ", out)

    def test_wrong_values(self):
        cases = ((["--set", "delivery.mode=cloud"], "local, pr"), (["--set", "colour=red"], "unknown key colour"),
                 (["--solo", "--team"], "mode given twice"), (["--agents", "vim"], "unknown agent vim"),
                 (["--set", "dispatch.limit"], "--set takes key=value"), (["--set", "dispatch.limit=0"], "whole number"))
        for flags, words in cases:
            with Env() as e:
                code, out = e.init(*flags)
                self.assertEqual(code, 1, flags)
                self.assertIn(words, out)
                self.assertEqual(snapshot(e.proj), {}, flags)

    def test_openspec_no_questions(self):
        with Env() as e:
            e.write("openspec/config.yaml", "schema: solo\n")
            code, out = e.init(answers=[])
            self.assertEqual(code, 0)
            self.assertNotIn("[", out)
            self.assertIn("solo-sdd import openspec", out)

    def test_bad_arguments(self):
        with contextlib.redirect_stdout(io.StringIO()):
            for argv in (["init", "--agents"], ["init", "--colour"], ["init", "a", "b"]):
                self.assertEqual(cli.main(argv), 2, argv)

    def test_terminal_pty(self):
        """The terminal case through a pseudo-terminal: three questions, Enter, Enter, pr."""
        import pty
        with Env() as e:
            master, slave = pty.openpty()
            p = subprocess.Popen([sys.executable, "-m", "solo_sdd", "init"],
                                 cwd=e.proj, stdin=slave, stdout=slave, stderr=slave, env=dict(os.environ, PYTHONPATH=REPO))
            os.close(slave)
            out, sent, end = b"", False, time.time() + 60
            while time.time() < end:
                if not sent and out.count(b"]: ") >= 1:
                    os.write(master, b"\n\npr\n")
                    sent = True
                r, _, _ = select.select([master], [], [], 0.2)
                if r:
                    try:
                        chunk = os.read(master, 4096)
                    except OSError:
                        break
                    if not chunk:
                        break
                    out += chunk
                elif p.poll() is not None:
                    break
            p.wait(10)
            os.close(master)
            self.assertEqual(p.returncode, 0, out)
            for prompt in (b"mode (solo, team) [solo]: ", b"agents (", b"delivery.mode (local, pr) [local]: "):
                self.assertIn(prompt, out)
            self.assertIn("delivery.mode: pr\n", e.config())


class RepeatAndReconfigure(unittest.TestCase):
    """Requirement: Repeat and reconfigure."""

    TEXT = "# own comment\nmode: solo\r\nagents: claude, other\n# tail\n"

    def test_repeat_with_flags(self):
        with Env() as e:
            e.write(CONFIG, self.TEXT)
            code, out = e.init("--team", answers=["team"])
            self.assertEqual(code, 0)
            self.assertIn("solo-sdd/config kept, the flags are not applied: solo-sdd init --reconfigure", out)
            self.assertNotIn("[", out)
            with open(os.path.join(e.proj, CONFIG), "rb") as f:
                self.assertEqual(f.read(), self.TEXT.encode())

    def test_reconfigure_mode_only(self):
        with Env() as e:
            e.write(CONFIG, self.TEXT)
            code, out = e.init("--reconfigure", answers=["team", "", ""])
            self.assertEqual(code, 0, out)
            self.assertIn("mode (solo, team) [solo]: ", out)
            self.assertIn("dispatch.limit (a whole number from 1) [2]: ", out)
            self.assertIn("changed solo-sdd/config", out)
            with open(os.path.join(e.proj, CONFIG), "rb") as f:
                self.assertEqual(f.read(), self.TEXT.replace("mode: solo", "mode: team").encode())

    def test_a_symlinked_config(self):
        """Requirement: Settings file writes: refused before any file changes; nothing to change is no refusal."""
        for text in (None, self.TEXT):
            with Env() as e:
                target, cfg = os.path.join(e.tmp.name, "outside"), os.path.join(e.proj, CONFIG)
                os.makedirs(os.path.dirname(cfg))
                if text is not None:
                    with open(target, "w", encoding="utf-8", newline="") as f:
                        f.write(text)
                os.symlink(target, cfg)
                code, out = e.init("--reconfigure", "--yes", "--team")
                self.assertEqual(code, 1, out)
                self.assertIn("solo-sdd/config is a symlink", out)
                self.assertEqual(os.readlink(cfg), target)
                self.assertEqual(os.path.exists(target), text is not None, "a dangling target is not created")
                self.assertEqual(os.listdir(os.path.dirname(cfg)), ["config"], "refused before the tree is written")
                self.assertFalse(os.path.exists(os.path.join(e.proj, "AGENTS.md")))
                if text is not None:
                    code, out = e.init("--yes")
                    self.assertEqual(code, 0, out)
                    with open(target, encoding="utf-8", newline="") as f:
                        self.assertEqual((os.readlink(cfg), f.read()), (target, text))

    def test_first_config_refuses_a_line_separator(self):
        with Env() as e:
            code, out = e.init("--yes", "--set", "delivery.owner-only=a\x0bdelivery.mode:pr")
            self.assertEqual(code, 1, out)
            self.assertIn("line separator", out)
            self.assertFalse(os.path.exists(os.path.join(e.proj, "solo-sdd")))

    def test_reconfigure_enter_keeps(self):
        with Env() as e:
            e.write(CONFIG, self.TEXT)
            code, out = e.init("--reconfigure", answers=[""] * 7)
            self.assertEqual(code, 0)
            self.assertNotIn("changed", out)
            with open(os.path.join(e.proj, CONFIG), "rb") as f:
                self.assertEqual(f.read(), self.TEXT.encode())

    def test_reconfigure_flags(self):
        with Env() as e:
            e.write(CONFIG, self.TEXT)
            self.assertEqual(e.init("--reconfigure", "--yes", "--set", "dispatch.limit=4", "--solo")[0], 0)
            with open(os.path.join(e.proj, CONFIG), "rb") as f:
                self.assertEqual(f.read(), (self.TEXT + "dispatch.limit: 4\r\n").encode())

    def test_reconfigure_agents_same_names(self):
        for text in ("agents: codex\n", "agents: other, codex\n", "agents:codex\n", "agents: other,codex\n"):
            with Env() as e:
                e.write(CONFIG, text)
                code, out = e.init("--reconfigure", "--yes", "--agents", "codex")
                self.assertEqual(code, 0)
                self.assertNotIn("changed", out)
                self.assertEqual(e.config(), text)
                for answers in (["", "other,codex"], [""] * 7):
                    code, out = e.init("--reconfigure", answers=answers)
                    self.assertNotIn("changed", out)
                    self.assertEqual(e.config(), text)

    def test_reconfigure_against_the_delivery_section(self):
        """The value in effect includes the AGENTS.md «Delivery» item: an answer that differs from it is written."""
        with Env() as e:
            e.write(CONFIG, self.TEXT)
            e.write("AGENTS.md", "## Delivery\n\n- Mode: pr\n")
            self.assertEqual(e.init("--reconfigure", "--yes", "--delivery", "local")[0], 0)
            self.assertIn("delivery.mode: local", e.config())

    def test_reconfigure_broken(self):
        with Env() as e:
            e.write(CONFIG, "mode solo\n")
            code, out = e.init("--reconfigure", "--yes")
            self.assertEqual(code, 1)
            self.assertIn("solo-sdd/config:1", out)
            self.assertNotIn("created", out)

    def test_config_not_utf8(self):
        # bug: a refactor lost the catch of a non-UTF-8 config around the integration sections
        with Env() as e:
            e.write("solo-sdd/project.md", "x\n")
            with open(os.path.join(e.proj, CONFIG), "wb") as f:
                f.write(b"mode: solo\n# caf\xe9\n")
            code, out = e.init()
            self.assertEqual(code, 1)
            self.assertEqual(out, "solo-sdd/config: not UTF-8; nothing written\n")

    FLAGS = (["--solo"], ["--team"], ["--yes"], ["--agents", "claude"], ["--delivery", "pr"],
             ["--set", "dispatch.limit=5"], ["--set", "delivery.mode=cloud"], ["--set", "reply.language=en"])
    LINE = st.one_of(st.sampled_from(["mode: solo", "mode: team", "delivery.mode: pr", "dispatch.limit: 7",
                                      "agents: codex", "# note", "", "broken line", "colour: red"]), st.text(max_size=20))

    @marks.slow
    @settings(max_examples=marks.examples(60), deadline=None)
    @given(st.lists(LINE, max_size=6), st.sampled_from(["\n", "\r\n", ""]),
           st.lists(st.sampled_from(range(8)), max_size=5), st.lists(st.sampled_from(["", "team", "pr", "x"]), max_size=4))
    def test_repeat_and_reconfigure_property(self, lines, end, picks, answers):
        """Repeat and reconfigure: with any flags or answers and no --reconfigure, an existing config keeps every byte."""
        text = end.join(lines)
        with Env() as e:
            e.write(CONFIG, text)
            flags = [f for i in picks for f in self.FLAGS[i]]
            e.init(*flags, answers=answers)
            with open(os.path.join(e.proj, CONFIG), "rb") as f:
                self.assertEqual(f.read(), text.encode())


def body():
    with open(os.path.join(REPO, "global/AGENTS.md"), encoding="utf-8", newline="") as f:
        return rules_block.norm(f.read())


class RefusedLikeConfigSet(unittest.TestCase):
    """Requirement: Questions and flags (a flag or answer `config set` would refuse in this project)."""

    def project(self, e, branches=("change/a",), config=None):
        """The project of e with the branches, the open change a, the capability notes and the config text."""
        ident = ("-c", "user.name=t", "-c", "user.email=t@t")
        for args in (("commit", "-q", "--allow-empty", "-m", "x"),) + tuple(("branch", b) for b in branches):
            subprocess.run(["git", *ident, "-C", e.proj, *args], check=True, capture_output=True, stdin=subprocess.DEVNULL)
        for rel in ("solo-sdd/changes/a", "solo-sdd/specs/notes"):
            os.makedirs(os.path.join(e.proj, rel))
        if config is not None:
            e.write(CONFIG, config)

    def config_set(self, e, key, value):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = project_settings.run(["set", key, value], e.proj)
        return code, out.getvalue()

    def refused(self, key, value, words, config):
        with self.subTest(key=key, value=value, config=config), Env() as e:
            self.project(e, config=config)
            before = snapshot(e.proj)
            code, text = self.config_set(e, key, value)
            self.assertEqual((code, snapshot(e.proj)), (1, before), text)
            code, out = e.init("--yes", *([] if config is None else ["--reconfigure"]), "--set", "%s=%s" % (key, value))
            self.assertEqual((code, snapshot(e.proj)), (1, before), out)
            self.assertIn(text, out)
            for word in words:
                self.assertIn(word, out)
            self.assertNotIn("next:", out)

    def test_refused_before_any_file(self):
        for key, value, words, own in (
                ("delivery.branch-prefix", "feat/", ["change/a"], "mode: solo\n"),
                ("git.ignore", "notes/", ["solo-sdd/specs/notes/"], "mode: solo\n"),
                ("git.ignore", "notes/", ["solo-sdd/specs/notes/"], "git.ignore: notes/\n"),
                ("delivery.plan-prefix", "change/", ["delivery.branch-prefix", "delivery.plan-prefix"], "mode: solo\n")):
            self.refused(key, value, words, None)
            self.refused(key, value, words, own)

    @unittest.skipIf(os.geteuid() == 0, "root lists any folder")
    def test_changes_that_cannot_be_listed(self):
        with Env() as e:
            self.project(e)
            changes = os.path.join(e.proj, "solo-sdd", "changes")
            os.chmod(changes, 0)
            try:
                results = [self.config_set(e, "delivery.branch-prefix", "feat/"),
                           e.init("--yes", "--set", "delivery.branch-prefix=feat/")]
            finally:
                os.chmod(changes, 0o755)
            for code, out in results:
                self.assertEqual(code, 1, out)
                self.assertRegex(out, r"cannot list .*solo-sdd/changes.*: Permission denied")
            self.assertEqual(sorted(snapshot(e.proj)), ["solo-sdd", "solo-sdd/changes", "solo-sdd/changes/a",
                                                        "solo-sdd/specs", "solo-sdd/specs/notes"])

    def test_two_prefixes_swapped_at_once(self):
        with Env() as e:
            code, out = e.init("--yes", "--set", "delivery.branch-prefix=plan/", "--set", "delivery.plan-prefix=change/")
            self.assertEqual(code, 0, out)
            self.assertIn("delivery.branch-prefix: plan/\n", e.config())
            self.assertIn("delivery.plan-prefix: change/\n", e.config())

    def test_an_emptied_ignore_list(self):
        with Env() as e:
            self.project(e, config="git.ignore: notes/\n")
            code, out = e.init("--yes", "--reconfigure", "--set", "git.ignore=")
            self.assertEqual((code, e.config()), (0, "git.ignore: \n"), out)

    def test_an_answer(self):
        asked = [*init.QUESTIONS, *(k for k in project_settings.REGISTRY if k not in init.QUESTIONS)]
        for key, answer, value, config in (("delivery.branch-prefix", "feat/", "feat/", "mode: solo\n"),
                                           ("git.ignore", "notes/", "notes/", "mode: solo\n"),
                                           ("git.ignore", "notes/", "notes/", "git.ignore: notes/\n"),
                                           ("git.ignore", "", "notes/", "git.ignore: notes/\n")):
            with self.subTest(key=key, answer=answer, config=config), Env() as e:
                self.project(e, config=config)
                before = snapshot(e.proj)
                code, out = e.init("--reconfigure", answers=[answer if k == key else "" for k in asked])
                self.assertEqual((code, snapshot(e.proj)), (1, before), out)
                self.assertIn(self.config_set(e, key, value)[1], out)
                self.assertIn("integrations.off (", out)  # every question was asked first

    PREFIX = st.sampled_from(["change/", "plan/", "feat/", "p.lock/", "feat/*"])
    CASES = st.tuples(st.sampled_from(project_settings.BRANCH_KEYS), PREFIX) | st.tuples(
        st.just(project_settings.IGNORE_KEY), st.sampled_from(["notes/", "NOTES", "a/", "*.md", "dist/", "!notes/", ""]))
    BRANCHES = st.lists(st.sampled_from(["change/a", "change/b", "feat/a"]), unique=True)
    CONFIGS = st.sampled_from([None, "", "mode: team\n", "delivery.branch-prefix: feat/\n", "git.ignore: notes/\n"])

    def check(self, case, branches, config):
        with Env() as e:
            self.project(e, branches, config)
            before = snapshot(e.proj)
            flags = [] if config is None else ["--reconfigure"]
            code, out = e.init("--yes", "--agents", "other", *flags, "--set", "%s=%s" % case)
            after = snapshot(e.proj)
            shutil.rmtree(os.path.join(e.proj, "solo-sdd"))
            for rel in ("solo-sdd/changes/a", "solo-sdd/specs/notes"):
                os.makedirs(os.path.join(e.proj, rel))
            if config is not None:
                e.write(CONFIG, config)
            want, text = self.config_set(e, *case)
            if want:
                assert (code, after) == (1, before) and text in out, (case, branches, config, out)
            else:
                assert "solo-sdd/project.md" in after, (case, branches, config, out)

    @marks.slow
    @settings(max_examples=marks.examples(100, 40), deadline=None)
    @given(CASES, BRANCHES, CONFIGS)
    def test_questions_and_flags_property(self, case, branches, config):
        """Questions and flags: init refuses exactly when config set does, and a refusal leaves every file as it was."""
        self.check(case, branches, config)

    def test_init_that_asks_nothing_fails_the_property(self):
        real = project_settings.project_refusal

        def not_asked_by_init(*args):
            return None if sys._getframe(1).f_code is init.run.__code__ else real(*args)
        with mock.patch.object(project_settings, "project_refusal", not_asked_by_init):
            with self.assertRaises(AssertionError):
                self.check(("git.ignore", "notes/"), [], None)


class ProjectFilesStayInTheProject(unittest.TestCase):
    """Requirement: Project files stay in the project (init; the other writers are in their own test files)."""

    def linked(self, e, rel, target):
        """rel of the project as a link to target; the outside folder of the environment with one file."""
        out = os.path.join(e.tmp.name, "out")
        os.makedirs(os.path.join(out, "dir"), exist_ok=True)
        with open(os.path.join(out, "rules.md"), "w") as f:
            f.write("mine\n")
        os.makedirs(os.path.dirname(os.path.join(e.proj, rel)), exist_ok=True)
        os.symlink(target.replace("OUT", out), os.path.join(e.proj, rel))
        return out

    def state(self, e, out):
        with open(os.path.join(e.proj, ".git", "config"), "rb") as f:
            return snapshot(out), sorted(os.path.join(d, n) for d, dirs, names in os.walk(e.proj)
                                         if ".git" not in d for n in dirs + names), f.read()

    def test_refused_before_the_first_write(self):
        rows = [("AGENTS.md", "OUT/rules.md"), ("AGENTS.md", "OUT/none"), ("AGENTS.md", "AGENTS.md"),
                ("docs", "OUT/dir"), ("docs", "OUT/none"), ("docs", "docs"), ("solo-sdd", "OUT/dir"),
                (".gitignore", "OUT/rules.md"), (".gitignore", ".git/config")]
        rows += [("solo-sdd/rules-block", "OUT/rules.md"), ("solo-sdd/rules-block", "OUT/none"),
                 ("solo-sdd/rules-block", "rules-block"), ("solo-sdd/config", "config")]
        with Env() as e:
            if os.path.exists(os.path.join(e.proj, ".GIT")):
                rows.append((".gitignore", ".GIT/config"))
        for rel, target in rows:
            with self.subTest(rel=rel, target=target), Env() as e:
                out = self.linked(e, rel, target)
                before = self.state(e, out)
                code, printed = e.init("--yes")
                self.assertEqual(code, 1, printed)
                self.assertIn("%s is a link to " % rel, printed)
                self.assertIn(os.path.basename(target), printed)
                self.assertEqual(self.state(e, out), before)

    def test_a_link_through_a_missing_folder(self):
        """Requirement: A link through a missing folder is refused."""
        for target in ("a/../b", "a/x", "f/../b", "new/"):
            for command in ("init", "ignore"):
                with self.subTest(target=target, command=command), Env() as e:
                    e.write("f", "keep\n")
                    os.symlink("nowhere", os.path.join(e.proj, "a"))
                    out = self.linked(e, ".gitignore", target)
                    before = self.state(e, out)
                    if command == "init":
                        code, printed = e.init("--yes")
                    else:
                        with contextlib.redirect_stdout(io.StringIO()) as buf:
                            code = cli.ignore(e.proj, write=True)
                        printed = buf.getvalue()
                    self.assertEqual((code, self.state(e, out), self.read(e.proj, "f")), (1, before, "keep\n"), printed)
                    self.assertIn(".gitignore is a link to %s that" % target, printed)

    def test_a_link_to_a_new_file_or_folder(self):
        """Requirement: A link to a new file or folder is written through."""
        with Env() as e:
            os.mkdir(os.path.join(e.proj, "docs"))
            os.symlink("docs/new.md", os.path.join(e.proj, "c"))
            os.symlink("c", os.path.join(e.proj, ".gitignore"))
            code, printed = e.init("--yes")
            self.assertEqual(code, 0, printed)
            self.assertIn("solo-sdd", self.read(e.proj, "docs/new.md"))
            self.assertEqual(os.readlink(os.path.join(e.proj, ".gitignore")), "c")
        for target in ("area", "area/"):
            with self.subTest(target=target), Env() as e:
                os.symlink(target, os.path.join(e.proj, "docs"))
                code, printed = e.init("--yes")
                self.assertEqual(code, 0, printed)
                self.assertEqual(self.read(e.proj, "area/waiting.md"), self.read(e.proj, "docs/waiting.md"))

    def test_reconfigure_names_a_loop(self):
        for rel in ("solo-sdd/config", "AGENTS.md"):
            with self.subTest(rel), Env() as e:
                e.init("--yes")
                os.unlink(os.path.join(e.proj, rel))
                out = self.linked(e, rel, os.path.basename(rel))
                before = self.state(e, out)
                code, printed = e.init("--yes", "--reconfigure", "--team")
                self.assertEqual((code, self.state(e, out)), (1, before), printed)
                self.assertRegex(printed, "%s is a (sym)?link to %s" % (rel, os.path.basename(rel)))

    def test_a_solo_sdd_folder_outside_that_lacks_only_a_folder(self):
        with Env() as e:
            e.init("--yes")
            out = self.linked(e, "x", "OUT/dir")
            os.rename(os.path.join(e.proj, "solo-sdd"), os.path.join(out, "tree"))
            os.rmdir(os.path.join(out, "tree", "specs"))
            os.symlink(os.path.join(out, "tree"), os.path.join(e.proj, "solo-sdd"))
            before = self.state(e, out)
            code, printed = e.init("--yes")
            self.assertEqual((code, self.state(e, out)), (1, before), printed)
            self.assertIn("solo-sdd is a link to ", printed)

    def test_links_that_keep_working(self):
        with Env() as e:  # inside the project, and the project itself behind a link
            e.write("AGENTS.md", "own\n")
            os.symlink("AGENTS.md", os.path.join(e.proj, "CLAUDE.md"))
            os.symlink(e.proj, os.path.join(e.tmp.name, "way"))
            real, e.proj = e.proj, os.path.join(e.tmp.name, "way")
            code, printed = e.init("--yes")
            self.assertEqual(code, 0, printed)
            self.assertEqual(os.readlink(os.path.join(real, "CLAUDE.md")), "AGENTS.md")
            self.assertEqual(self.read(real, "AGENTS.md"), "own\n\n" + rules_block.block(body()))
        with Env() as e:  # a linked file init does not write
            out = self.linked(e, "CLAUDE.md", "OUT/rules.md")
            before = snapshot(out)
            code, printed = e.init("--yes")
            self.assertEqual((code, snapshot(out)), (0, before), printed)
            self.assertTrue(os.path.islink(os.path.join(e.proj, "CLAUDE.md")))

    @staticmethod
    def read(root, rel):
        with open(os.path.join(root, rel), encoding="utf-8") as f:
            return f.read()

    TARGETS = ("DIR", "a", "b", "c", "../a", "../b", "b/c", "a/../b", ".", "..", "../..", "../out", "../../out", "OUT",
               "OUT/f", "OUT/none", ".git", ".git/config", "../.git/config", ".GIT/config", "PROJ/b", "none",
               "none/", "b/", "a/none", "none/../b")

    @given(tops=st.tuples(*[st.sampled_from(TARGETS)] * 3), subs=st.tuples(*[st.sampled_from(TARGETS)] * 2),
           rel=st.lists(st.sampled_from("abc"), min_size=1, max_size=3).map("/".join))
    @example(tops=("none", "none", "a/../b"), subs=("DIR", "DIR"), rel="c")
    @settings(max_examples=300, deadline=None)
    def test_project_files_stay_in_the_project_property(self, tops, subs, rel):
        """A write changes nothing outside the project or in its .git, and one it refuses changes nothing at all.
        A link through a missing folder is refused; A link to a new file or folder is written through: a refused path
        inside the project is one the system cannot open for a write either."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp = os.path.realpath(tmp)
            proj, out = os.path.join(tmp, "proj"), os.path.join(tmp, "out")
            for d in (os.path.join(proj, ".git"), out):
                os.makedirs(d)
            for f in (os.path.join(proj, ".git", "config"), os.path.join(out, "f")):
                with open(f, "w") as h:
                    h.write("keep\n")

            def put(folder, names, targets):
                for name, target in zip(names, targets):
                    path = os.path.join(folder, name)
                    if target == "DIR":
                        os.mkdir(path)
                        if folder == proj:
                            put(path, "bc", subs)
                    else:
                        os.symlink(target.replace("OUT", out).replace("PROJ", proj), path)
            put(proj, "abc", tops)

            def state(root):
                return {os.path.join(d, n): os.readlink(p) if os.path.islink(p) else os.path.isdir(p) or self.read(d, n)
                        for d, dirs, names in os.walk(root) for n in dirs + names for p in [os.path.join(d, n)]}
            kept = [out, os.path.join(proj, ".git")]
            before, whole = [state(k) for k in kept], state(tmp)
            real = os.path.realpath(os.path.join(proj, rel))
            with mock.patch.object(project_settings, "git", lambda root, *a: (0, proj + "\n", "")):
                try:
                    project_settings.write_file(proj, rel, "new\n")
                    wrote = True
                except project_settings.SettingsError:
                    wrote = False
                except OSError:  # the path is a folder, or a file stands where a folder should
                    wrote = None
            self.assertEqual([state(k) for k in kept], before)
            if wrote:
                self.assertEqual(self.read(proj, rel), "new\n")
            elif wrote is False:
                self.assertEqual(state(tmp), whole)
                if os.path.join(real, "").startswith(proj + os.sep) and ".git" not in real.lower():
                    with self.assertRaises(OSError):
                        open(os.path.join(proj, rel), "a").close()
            else:
                self.assertTrue(real.startswith(proj), "an outside path is refused by the check, not by the system")


def whole(root):
    """Every file, folder and link under root (no .git): {path: bytes, None or the link's text}."""
    out = {}
    for d, dirs, names in os.walk(root):
        dirs[:] = [x for x in dirs if x != ".git"]
        for p in (os.path.join(d, n) for n in dirs + names):
            if os.path.islink(p) or os.path.isdir(p):
                out[os.path.relpath(p, root)] = os.readlink(p) if os.path.islink(p) else None
            else:
                with open(p, "rb") as f:
                    out[os.path.relpath(p, root)] = f.read()
    return out


class BlockedPaths(unittest.TestCase):
    """Requirement: A path blocked by a file; Requirement: Rules through a link to a new file; Requirement: A link to a
    path init lays out; Requirement: Unreadable files refused before the first write; Requirement: Two files of init in
    one."""

    def project(self, e, links=(), files=()):
        for rel in files:
            e.write(rel, "keep\n")
        for rel, target in dict(links).items():
            os.makedirs(os.path.dirname(os.path.join(e.proj, rel)), exist_ok=True)
            os.symlink(target, os.path.join(e.proj, rel))

    def test_a_path_blocked_by_a_file(self):
        for rel in ("docs", "solo-sdd", "solo-sdd/specs", "solo-sdd/changes"):
            up = "../" * rel.count("/")
            for links, files in (({}, [rel]), ({rel: up + "f"}, ["f"]), ({rel: up + "c", "c": "f"}, ["f"])):
                with self.subTest(rel=rel, links=links), Env() as e:
                    self.project(e, links, files)
                    before = whole(e.proj)
                    self.assertEqual(e.init("--yes"), (1, "%s is not a folder: not written; nothing written\n" % rel))
                    self.assertEqual(whole(e.proj), before)

    def test_a_folder_link_through_a_file_a_missing_folder_or_in_a_loop(self):
        for rel in init.FOLDERS:
            missing = "through a missing folder or a file"
            for target, why in (("f/", missing), ("f/x", missing), ("none/x", missing), ("CLAUDE.md/x", missing),
                                (os.path.basename(rel), "in a loop")):
                with self.subTest(rel=rel, target=target), Env() as e:
                    target = target if "loop" in why else "../" * rel.count("/") + target
                    self.project(e, {rel: target}, ["f"])
                    before = whole(e.proj)
                    code, out = e.init("--yes")
                    self.assertEqual((code, whole(e.proj)), (1, before), out)
                    self.assertIn("%s is a link to %s that leads %s" % (rel, target, why), out)

    def test_a_link_to_a_file_outside_keeps_its_message(self):
        with Env() as e:
            with open(os.path.join(e.tmp.name, "f"), "w") as f:
                f.write("keep\n")
            self.project(e, {"docs": "../f"})
            code, out = e.init("--yes")
            self.assertEqual((code, whole(e.proj)), (1, {"docs": "../f"}), out)
            self.assertRegex(out, "^docs is a link to .*, outside the project")

    def test_a_link_to_a_new_folder_in_place_of_changes(self):
        for rel in ("solo-sdd/specs", "solo-sdd/changes"):
            with self.subTest(rel), Env() as e:
                self.project(e, {rel: "nowhere"})
                code, out = e.init("--yes")
                after = whole(e.proj)
                self.assertEqual((code, after[rel]), (0, "nowhere"), out)
                self.assertNotIn("solo-sdd/nowhere", after)

    def test_rules_through_a_link_to_a_new_file(self):
        for target, links in (("newfile", {}), ("CLAUDE.md", {}), ("c", {"c": "CLAUDE.md"}),
                              ("newfile", {"CLAUDE.md": "newfile"})):
            with self.subTest(target=target, links=links), Env() as e:
                self.project(e, dict(links, **{"AGENTS.md": target}))
                code, out = e.init("--yes")
                self.assertEqual(code, 0, out)
                after = whole(e.proj)
                self.assertEqual(after["AGENTS.md"], target)
                self.assertEqual(after[links.get(target, target)].decode(), rules_block.block(body()))
                if target == "newfile" and not links:
                    self.assertEqual(after["CLAUDE.md"], b"@AGENTS.md\n")
                self.assertEqual((e.init("--yes")[0], whole(e.proj)), (0, after))

    def test_a_link_to_a_path_init_lays_out(self):
        rows = [("solo-sdd/specs", "../CLAUDE.md"), ("solo-sdd/changes", "../AGENTS.md"), ("solo-sdd/changes", "project.md"),
                ("solo-sdd/specs", "config"), ("docs", ".gitignore"), (".gitignore", "docs"),
                ("CLAUDE.md", "docs"), ("CLAUDE.md", "solo-sdd")]
        for rel, target in rows:
            with self.subTest(rel=rel, target=target), Env() as e:
                self.project(e, {rel: target})
                before = whole(e.proj)
                code, out = e.init("--yes")
                self.assertEqual((code, whole(e.proj)), (1, before), out)
                self.assertIn("%s is a link to %s, a path init lays out" % (rel, target), out)

    def test_agents_md_leads_to_a_path_init_lays_out(self):
        rows = [("docs", {}, ()), ("solo-sdd", {}, ()), (".gitignore", {}, ()), ("docs/waiting.md", {}, ["docs/x"]),
                ("solo-sdd/config", {}, ["solo-sdd/x"]), ("c", {"c": "docs"}, ()), ("area", {"docs": "area"}, ())]
        for target, links, files in rows:
            with self.subTest(target=target, links=links), Env() as e:
                self.project(e, dict(links, **{"AGENTS.md": target}), files)
                before = whole(e.proj)
                code, out = e.init("--yes")
                self.assertEqual((code, whole(e.proj)), (1, before), out)
                self.assertIn("AGENTS.md is a link to %s, a path init lays out" % target, out)

    def test_agents_md_leads_to_a_new_file_outside(self):
        with Env() as e:
            self.project(e, {"AGENTS.md": "../newfile"})
            code, out = e.init("--yes")
            self.assertEqual((code, whole(e.proj), os.path.lexists(os.path.join(e.tmp.name, "newfile"))),
                             (1, {"AGENTS.md": "../newfile"}, False), out)
            self.assertIn("AGENTS.md is a link to ", out)

    def test_two_files_that_are_not_one_for_init(self):
        """Two files of init in one: a hard link is no link, and under rules.scope global AGENTS.md does not count."""
        with Env() as e:
            e.write("docs/waiting.md", "keep\n")
            os.link(os.path.join(e.proj, "docs/waiting.md"), os.path.join(e.proj, ".gitignore"))
            code, out = e.init("--yes")
            self.assertEqual((code, whole(e.proj)["docs/waiting.md"]), (0, b"keep\n"), out)
        for flags, want in (((), 1), (("--set", "rules.scope=global"), 0)):
            with self.subTest(flags=flags), Env() as e:
                self.project(e, {"AGENTS.md": "docs/waiting.md"}, ["docs/waiting.md"])
                code, out = e.init("--yes", *flags)
                self.assertEqual((code, whole(e.proj)["docs/waiting.md"]), (want, b"keep\n"), out)

    # absent, there (a folder, for a path init needs as a file a file), a file, a folder, a file not UTF-8, or a link to
    # one of these paths
    PATHS = init.FOLDERS + ("AGENTS.md", "CLAUDE.md", ".gitignore", CONFIG, init.RECORD)
    KIND = st.sampled_from(["absent", "there", "file", "folder", "bytes", CONFIG, init.RECORD, "docs/waiting.md", "f", "f/", "new", "new2", "docs", "CLAUDE.md", "AGENTS.md",
                            ".gitignore", "solo-sdd/project.md", "CLAUDE.md/x",
                            "CLAUDE.md/../new", "new/x", "../out", "../none"])

    FILES = FILES + (CONFIG, init.RECORD, ".gitignore", "AGENTS.md")  # CLAUDE.md may be one with AGENTS.md

    def check(self, kinds):
        kinds += ("absent",) * (len(self.PATHS) - len(kinds))
        with Env() as e:
            for d in (e.proj, os.path.join(e.tmp.name, "out")):
                os.makedirs(d, exist_ok=True)
            e.write("f", "# keep\n")  # a comment: also a solo-sdd/config a link leads to has no broken line
            for rel, kind in zip(self.PATHS, kinds):
                path = os.path.join(e.proj, rel)
                up = "../" * rel.count("/")
                parent = os.path.dirname(path)
                if rel in (CONFIG, init.RECORD) and kind != "absent" and not os.path.lexists(parent):
                    os.mkdir(parent)
                if kind in ("absent", rel) or os.path.islink(parent) or not os.path.isdir(parent):
                    continue
                if kind == "file" or kind == "there" and rel not in init.FOLDERS:
                    e.write(rel, "# own\n")
                elif kind == "bytes":
                    with open(path, "wb") as f:
                        f.write(b"# \xe9\n")
                elif kind in ("there", "folder"):
                    os.mkdir(path)
                else:
                    os.symlink(up + kind, path)
            before, out = whole(e.tmp.name), os.path.join(e.tmp.name, "out")
            code, printed = e.init("--yes")
            after = whole(e.tmp.name)
            assert os.listdir(out) == [], (kinds, printed)
            if code:
                assert after == before, (kinds, printed)
            else:
                again, printed = e.init("--yes")
                assert (again, whole(e.tmp.name)) == (0, after), (kinds, printed)
                there = [os.path.join(e.proj, rel) for rel in self.FILES if os.path.exists(os.path.join(e.proj, rel))]
                assert len({os.path.realpath(p) for p in there}) == len(there), (kinds, printed)

    @marks.slow
    @settings(max_examples=marks.examples(200, 60), deadline=None)
    @given(st.tuples(*[KIND] * 9))
    @example(("absent", "f") + ("absent",) * 5)
    @example(("absent",) * 4 + ("CLAUDE.md", "absent", "absent"))
    @example(("there", "absent", "CLAUDE.md") + ("absent",) * 4)
    @example(("there", "absent", "CLAUDE.md/x") + ("absent",) * 4)
    @example(("there", "absent", "absent", "CLAUDE.md") + ("absent",) * 3)
    def test_blocked_paths_property(self, kinds):
        """A path blocked by a file; Rules through a link to a new file; A link to a path init lays out; Unreadable
        files refused before the first write; Two files of init in one: a refused init changes nothing, after a finished
        one a second init changes nothing and no two files of init are one."""
        self.check(kinds)

    def test_init_without_the_folder_check_fails_the_property(self):
        with mock.patch.object(project_settings, "folder_refusal", lambda *a: None), self.assertRaises(AssertionError):
            self.check(("absent", "f") + ("absent",) * 5)

    def test_init_without_the_late_checks_fails_the_property(self):
        def first(result, real):  # the check before the first write says nothing is wrong, the later calls are real
            answers = iter([result])
            return lambda *a, **k: next(answers, None) or real(*a, **k)
        for obj, name, fake, place, kind in (
                (init, "_one_file", lambda *a: False, ".gitignore", "docs/waiting.md"),
                (init, "rules_state", first(("keep", None, "", None), init.rules_state), "AGENTS.md", "folder"),
                (cli, "ignore_read", first("x", cli.ignore_read), ".gitignore", "bytes")):
            kinds = tuple("there" if rel == "docs" else kind if rel == place else "absent" for rel in self.PATHS)
            with self.subTest(name):
                self.check(kinds)
                with mock.patch.object(obj, name, fake), self.assertRaises(AssertionError):
                    self.check(kinds)


class ProjectRules(unittest.TestCase):
    """Requirement: Project rules block; Requirement: Rules scope setting."""

    def read(self, e, rel):
        with open(os.path.join(e.proj, rel), "rb") as f:
            return f.read().decode()

    def test_no_file(self):
        with Env() as e:
            code, out = e.init()
            self.assertEqual(code, 0, out)
            self.assertEqual(self.read(e, "AGENTS.md"), rules_block.block(body()))
            self.assertEqual(self.read(e, "CLAUDE.md"), "@AGENTS.md\n")

    def test_own_text_kept_block_at_end(self):
        with Env() as e:
            e.write("AGENTS.md", "# Team rules\r\nown line")
            e.write("CLAUDE.md", "# own claude file\n")
            self.assertEqual(e.init()[0], 0)
            text = self.read(e, "AGENTS.md")
            self.assertTrue(text.startswith("# Team rules\r\nown line\n\n"))
            self.assertEqual(rules_block.parse(text), ("# Team rules\r\nown line\n\n", body(), ""))
            self.assertEqual(self.read(e, "CLAUDE.md"), "# own claude file\n")

    def test_edited_block_is_drift(self):
        with Env() as e:
            e.write("AGENTS.md", "own\n")
            e.init()
            edited = self.read(e, "AGENTS.md").replace("\n", "\nedited line\n", 4)
            e.write("AGENTS.md", edited)
            code, out = e.init("--reconfigure", "--yes")
            self.assertEqual(code, 0)
            self.assertIn("drift   AGENTS.md — the solo-sdd block was edited in place, kept as is", out)
            self.assertEqual(self.read(e, "AGENTS.md"), edited)

    def test_older_block_is_updated(self):
        with Env() as e:
            old = "own\n\n" + rules_block.block("old rules\n")
            e.write("AGENTS.md", old)
            e.write(init.RECORD, init._digest("old rules\n") + "\n")
            code, out = e.init()
            self.assertEqual(code, 0)
            self.assertIn("updated the solo-sdd rules block in AGENTS.md", out)
            self.assertEqual(self.read(e, "AGENTS.md"), "own\n\n" + rules_block.block(body()))
            self.assertEqual(self.read(e, init.RECORD), init._digest(body()) + "\n")

    def test_crlf_checkout_is_not_drift(self):
        """A Windows checkout turns the whole file into CRLF: the same block is ok, an older one is updated with CRLF."""
        with Env() as e:
            e.write("AGENTS.md", "own\n")
            e.init()
            crlf = self.read(e, "AGENTS.md").replace("\n", "\r\n")
            e.write("AGENTS.md", crlf)
            code, out = e.init()
            self.assertEqual(code, 0)
            self.assertNotIn("drift", out)
            self.assertEqual(self.read(e, "AGENTS.md"), crlf)
        with Env() as e:
            e.write("AGENTS.md", ("own\n\n" + rules_block.block("old rules\n")).replace("\n", "\r\n"))
            e.write(init.RECORD, init._digest("old rules\n") + "\n")
            code, out = e.init()
            self.assertIn("updated the solo-sdd rules block in AGENTS.md", out)
            self.assertEqual(self.read(e, "AGENTS.md"), ("own\n\n" + rules_block.block(body())).replace("\n", "\r\n"))

    def test_crlf_rules_source(self):
        """A CRLF clone of the package gives the same LF block and no drift on a repeat."""
        with Env() as e:
            root = os.path.join(e.tmp.name, "pkg")
            os.makedirs(os.path.join(root, "global"))
            shutil.copytree(os.path.join(REPO, "templates"), os.path.join(root, "templates"))
            with open(os.path.join(root, "global/AGENTS.md"), "w", encoding="utf-8", newline="") as f:
                f.write(body().replace("\n", "\r\n"))
            with mock.patch.object(init.resources, "ROOT", root):
                e.init()
                code, out = e.init()
            self.assertEqual(code, 0)
            self.assertNotIn("drift", out)
            self.assertEqual(self.read(e, "AGENTS.md"), rules_block.block(body()))

    def test_unrecorded_other_block_and_broken_or_erased_markers(self):
        b, end = rules_block.BEGIN, rules_block.END
        for text, note in (("x\n" + rules_block.block("someone's rules\n"), "edited in place"),
                           ("x\n%s\n" % b, "broken solo-sdd markers"), ("%s\n%s\n" % (end, b), "broken solo-sdd markers")):
            with Env() as e:
                e.write("AGENTS.md", text)
                code, out = e.init()
                self.assertEqual(code, 0)
                self.assertIn(note, out)
                self.assertEqual(self.read(e, "AGENTS.md"), text)
                self.assertFalse(os.path.exists(os.path.join(e.proj, init.RECORD)))
        with Env() as e:
            e.init()
            e.write("AGENTS.md", "markers gone\n")
            code, out = e.init()
            self.assertIn("the solo-sdd markers were erased", out)
            self.assertEqual(self.read(e, "AGENTS.md"), "markers gone\n")

    def test_scope_global(self):
        with Env() as e:
            code, out = e.init("--set", "rules.scope=global")
            self.assertEqual(code, 0, out)
            self.assertFalse(os.path.exists(os.path.join(e.proj, "AGENTS.md")))
            self.assertIn("rules.scope: global, AGENTS.md gets no block; the rules come from the global block", out)
            self.assertIn("rules.scope: global\n", e.config())
        with Env() as e:
            e.init()
            before = self.read(e, "AGENTS.md")
            code, out = e.init("--reconfigure", "--yes", "--set", "rules.scope=global")
            self.assertIn("AGENTS.md gets no block (an existing one is kept)", out)
            self.assertEqual(self.read(e, "AGENTS.md"), before)
        with Env() as e:
            e.write("AGENTS.md", "own\n")
            code, out = e.init("--set", "rules.scope=global")
            self.assertIn("AGENTS.md gets no block; the rules", out)
            self.assertEqual(self.read(e, "AGENTS.md"), "own\n")

    def test_scope_project(self):
        with Env() as e:
            e.write("AGENTS.md", "own\n")
            self.assertEqual(e.init("--set", "rules.scope=project")[0], 0)
            self.assertEqual(rules_block.parse(self.read(e, "AGENTS.md"))[1], body())
        with Env() as e:
            code, out = e.init("--set", "rules.scope=team")
            self.assertEqual(code, 1)
            self.assertIn("rules.scope takes project, global", out)

    def check_block_property(self, text):
        with Env() as e:
            e.write("AGENTS.md", text)
            self.assertEqual(e.init()[0], 0)
            first = snapshot(e.proj)
            new = first["AGENTS.md"].decode()
            self.assertTrue(new.startswith(text))
            before, got, after = rules_block.parse(new)
            self.assertEqual((before.rstrip("\n") == text.rstrip("\n"), got, after), (True, body(), ""))
            code, out = e.init()
            self.assertEqual((code, snapshot(e.proj)), (0, first), out)

    TEXT = st.one_of(st.text(st.characters(blacklist_categories=("Cs",))),
                     st.lists(st.sampled_from(["# Rules", "line", "", "\r", "  "]), max_size=6).map("\n".join),
                     st.text("ab\n\r", max_size=12))

    @marks.slow
    @settings(max_examples=marks.examples(50), deadline=None)
    @given(TEXT)
    def test_project_rules_block_property(self, text):
        """Project rules block: for an AGENTS.md without markers, init keeps every byte outside the block, a repeat changes nothing."""
        if rules_block.parse(text) is not None:
            return
        self.check_block_property(text)

    def test_property_catches_trimmed_newlines(self):
        real = rules_block.append

        def trimmed(text, b):
            return real(text.rstrip("\n"), b)
        with mock.patch.object(init.rules_block, "append", trimmed):
            self.assertRaises(AssertionError, self.check_block_property, "own\n\n\n")


if __name__ == "__main__":
    unittest.main()
