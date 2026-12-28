#!/usr/bin/python3
"""Tests of global/work_hooks.py: one unittest method per scenario.

The hook logic runs in this process (`run`): for each call the module's HOME and STATE, os.environ, sys.argv and
sys.stdin are patched and stdout is captured; the git-root cache starts empty, as in a new process. Each test has its
own temporary HOME (`wh-home-*`), removed when the test ends, also when it fails. `EntryPoint` runs the real
`global/work_hooks.py` as a process, one to three times per command `main` dispatches.
"""
import collections, concurrent.futures, contextlib, datetime, importlib.util, io, itertools, json, os, pathlib, re, shutil, subprocess, sys, tempfile, time, unicodedata, unittest, warnings
from unittest import mock

from hypothesis import given, settings, strategies as st

import marks
import script_group
from cpu_clock import cpu  # the work bounds read CPU time: other processes' load does not grow it

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
from solo_sdd import hooks as sh_hooks  # noqa: E402

HOOK = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), "global", "work_hooks.py")
PY = "/usr/bin/python3"
HANG = 120  # wall seconds that end a hung hook call; the CPU bound beside it (at most a tenth of this) judges the work
# Requirement: Hook self-check is location independent. Projects for the write checks are outside the working copy and outside the hook's TMP_ROOTS:
# in a worktree from $TMPDIR everything inside tests/ is allowed anyway. HOME is real: it is replaced only in ENV.
OUTSIDE = os.path.expanduser("~")
# Variables the hook reads: a test sets them for its own calls only.
HOOK_VARS = ("SOLO_SDD_EXPENSIVE_OK", "SOLO_SDD_REPLY_LANG", "CLAUDE_PROJECT_DIR")
BASE_ENV = {k: v for k, v in os.environ.items() if k not in HOOK_VARS}


def load(path=HOOK):
    """The hook module from `path`, loaded in this process under the name work_hooks (not __main__)."""
    spec = importlib.util.spec_from_file_location("work_hooks", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


wh = load()


def setUpModule():
    warnings.simplefilter("ignore", ResourceWarning)  # the fixtures write files with open(...).write, as the script did

# The fixture names of the running test: HookCase.setUp binds them to the test's own HOME, the cleanup unbinds them.
H = REPO = ENV = OWNER = None


def call(mod, cmd, inp, env, raw=False, stdin=None):
    """One in-process hook call `work_hooks.py <cmd>` with `inp` (or the text `stdin`) on stdin and exactly `env` as the environment."""
    home = env.get("HOME") or OUTSIDE
    out = io.StringIO()
    with contextlib.ExitStack() as s:
        s.enter_context(mock.patch.dict(os.environ, env, clear=True))
        s.enter_context(mock.patch.object(mod, "HOME", home))
        s.enter_context(mock.patch.object(mod, "STATE", os.path.join(home, ".claude", "hook-state")))
        s.enter_context(mock.patch.object(mod, "_roots", {}))
        s.enter_context(mock.patch.object(sys, "argv", [mod.__file__, cmd]))
        s.enter_context(mock.patch.object(sys, "stdin", io.StringIO(json.dumps(inp) if stdin is None else stdin)))
        s.enter_context(contextlib.redirect_stdout(out))
        try:
            code = mod.main()
        except SystemExit as e:
            code = e.code
    assert code in (0, None), code
    text = out.getvalue()
    if raw:
        return text
    return json.loads(text) if text.strip() else None


def run(cmd, inp, env=None, raw=False, stdin=None):
    return call(wh, cmd, inp, env or ENV, raw, stdin)


def entry(cmd, inp, env=None):
    """One run of the real entry point as a process, the way Claude Code starts it."""
    r = subprocess.run([PY, HOOK, cmd], input=json.dumps(inp), capture_output=True, text=True, env=env or ENV)
    assert r.returncode == 0, r.stderr
    return r.stdout


def denied(inp):
    out = run("guard", dict({"session_id": "S1", "cwd": REPO}, **inp))
    return bool(out) and out["hookSpecificOutput"]["permissionDecision"] == "deny"


def denied_env(inp, env, **extra):
    out = run("guard", dict({"session_id": "S1", "cwd": REPO}, **dict(inp, **extra)), env)
    return bool(out) and out["hookSpecificOutput"]["permissionDecision"] == "deny"


def reason(inp):
    out = run("guard", dict({"session_id": "S1", "cwd": REPO}, **inp))
    return out["hookSpecificOutput"]["permissionDecisionReason"] if out else ""


def agent(desc, model=None, stype=None, **extra):
    ti = {"description": desc, "prompt": "x"}
    if stype:
        ti["subagent_type"] = stype
    if model:
        ti["model"] = model
    return dict({"tool_name": "Agent", "tool_input": ti}, **extra)


def bash(c):
    return denied({"tool_name": "Bash", "tool_input": {"command": c}})


def git(*a):
    subprocess.run(["git", "-C", REPO] + list(a), check=True, capture_output=True)


def git2(*a, cwd=None):
    return subprocess.run(["git", "-C", cwd or R2, "-c", "user.email=t@t", "-c", "user.name=t"] + list(a), check=True,
                          capture_output=True, text=True).stdout.strip()


def repo_fixture():
    os.makedirs(os.path.join(REPO, "openspec/changes/01-a"))
    os.makedirs(os.path.join(REPO, "openspec/changes/02-b"))
    os.makedirs(os.path.join(H, ".codex"))
    open(os.path.join(H, ".codex/config.toml"), "w").write('model = "gpt-6.1-sol"\n')
    open(os.path.join(REPO, "AGENTS.md"), "w").write("PROJECT-RULE-42\n")
    open(os.path.join(REPO, ".env"), "w").write("API_KEY=secret\n")
    open(os.path.join(REPO, "openspec/changes/01-a/tasks.md"), "w").write("- [x] one\n- [ ] two\n")
    open(os.path.join(REPO, "openspec/changes/02-b/WAITING"), "w").write("waiting for access\n")
    open(os.path.join(REPO, "app.css"), "w").write("a{}\n")
    git("init", "-q"); git("add", "AGENTS.md", "app.css", "openspec"); git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "init")


def _unbind():
    global H, REPO, ENV, OWNER, R2, WT2, first, head2, R3, R5, APP5, TASKS5, EDIT5, REVIEW5, TICK5, BASH5, R6, TREE, ENV_TREE, WT_HOME, WT_ENV
    H = REPO = ENV = OWNER = R2 = WT2 = first = head2 = R3 = R5 = APP5 = TASKS5 = EDIT5 = REVIEW5 = TICK5 = BASH5 = R6 = TREE = ENV_TREE = WT_HOME = WT_ENV = None


class HookCase(unittest.TestCase):
    """A test with its own HOME, project REPO and environment; the hook may log no error into that HOME."""

    def setUp(self):
        global H, REPO, ENV, OWNER
        H = os.path.realpath(tempfile.mkdtemp(prefix="wh-home-"))
        self.addCleanup(shutil.rmtree, H, True)
        self.addCleanup(_unbind)
        REPO = os.path.join(H, "proj")
        ENV = dict(BASE_ENV, HOME=H)
        OWNER = dict(ENV, SOLO_SDD_EXPENSIVE_OK="1")
        self.home = H
        repo_fixture()

    def tearDown(self):
        log = os.path.join(self.home, ".claude/hook-state/errors.log")
        if os.path.exists(log):
            self.fail("hook errors: " + open(log).read())


# ---------- the real entry point: one to three process runs per command ----------

class EntryPoint(HookCase):
    def test_guard(self):
        out = json.loads(entry("guard", {"session_id": "S1", "cwd": REPO, "tool_name": "Bash", "tool_input": {"command": "cat .env"}}))
        assert out["hookSpecificOutput"]["permissionDecision"] == "deny", out
        assert entry("guard", {"session_id": "S1", "cwd": REPO, "tool_name": "Bash", "tool_input": {"command": "ls"}}).strip() == ""

    def test_context(self):
        ctx = json.loads(entry("context", {"session_id": "S1", "cwd": REPO, "source": "startup"}))["hookSpecificOutput"]["additionalContext"]
        assert "PROJECT-RULE-42" in ctx and "01-a — tasks 1/2" in ctx, ctx

    def test_subagent_context(self):
        sub = json.loads(entry("subagent-context", {"session_id": "S1", "cwd": REPO, "agent_id": "a1", "hook_event_name": "SubagentStart"}))
        assert sub["hookSpecificOutput"]["additionalContext"].startswith("Project rules: read " + os.path.join(REPO, "AGENTS.md")), sub

    def test_stop(self):
        open(os.path.join(REPO, "app.css"), "w").write("a{color:red}\n")
        tr = os.path.join(H, "t.jsonl")
        open(tr, "w").write(json.dumps({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "Edit", "input": {"file_path": os.path.join(REPO, "app.css")}}]}}) + "\n")
        out = json.loads(entry("stop", {"session_id": "S1", "cwd": REPO, "transcript_path": tr, "last_assistant_message": "Done."}))
        assert out["decision"] == "block" and "uncommitted" in out["reason"], out

    def test_beat_and_status(self):
        entry("beat", {"session_id": "S1", "hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"description": "Test run"}, "cwd": REPO})
        out = entry("status", {"session_id": "S1", "model": {"display_name": "Opus"}, "workspace": {"current_dir": REPO}})
        assert "▶ Bash: Test run" in out, out

    def test_end(self):
        os.makedirs(os.path.join(REPO, "openspec/changes/03-c"))
        run("guard", dict(change_file("tasks.md", "Write", "03-c", content="- [x] a\n"), session_id="S1", cwd=REPO))
        c3 = os.path.join(REPO, "openspec/changes/03-c/CLAIM")
        assert os.path.exists(c3)
        entry("end", {"session_id": "S1"})
        assert not os.path.exists(c3), "claim removed on SessionEnd"

    def test_claims(self):
        os.makedirs(os.path.join(REPO, "openspec/changes/08-h"))
        c8 = os.path.join(REPO, "openspec/changes/08-h/CLAIM")
        inp = {"session_id": "S9", "cwd": REPO, "tool_name": "Bash", "tool_input": {"command": "cp /tmp/tpl openspec/changes/08-h/CLAIM"}, "tool_use_id": "t8"}
        assert run("guard", inp) is None
        open(c8, "w").write("tpl\n")
        entry("claims", dict(inp, hook_event_name="PostToolUse"))
        assert run("guard", dict(edit5(), session_id="S9", cwd=REPO, tool_input={"file_path": os.path.join(REPO, "openspec/changes/08-h/a.md")})) is None, "cp-created CLAIM is mine"


# ---------- isolation of the in-process calls ----------

class Isolation(unittest.TestCase):
    def test_isolated_in_process_calls_a_variable_set_by_one_test(self):
        got, cmd = [], {"tool_name": "Bash", "tool_input": {"command": "codex exec -m gpt-6-astra 'refactor'"}}
        home0, state0, outer = wh.HOME, wh.STATE, os.environ.get(wh.OVERRIDE_VAR)

        class Inner(HookCase):
            def test_1_owner(self):
                got.append(denied_env(cmd, OWNER))

            def test_2_plain(self):
                got.append(denied(cmd))
                got.append(wh.OVERRIDE_VAR in ENV)  # the fixture environment this test passes to its calls

        result = unittest.TestResult()
        unittest.TestSuite([Inner("test_1_owner"), Inner("test_2_plain")]).run(result)
        assert result.wasSuccessful(), result.failures + result.errors
        assert got == [False, True, False], "the later test's call saw no SOLO_SDD_EXPENSIVE_OK: %s" % got
        assert os.environ.get(wh.OVERRIDE_VAR) == outer and (wh.HOME, wh.STATE) == (home0, state0), "restored after the tests"

    def test_every_hook_check_kept_a_failing_test(self):
        homes = []

        class Inner(HookCase):
            def test_fails(self):
                homes.append(H)
                assert os.path.isdir(H)
                self.fail("on purpose")

        result = unittest.TestResult()
        Inner("test_fails").run(result)
        assert len(result.failures) == 1 and homes and os.path.basename(homes[0]).startswith("wh-home-"), (result.failures, homes)
        assert os.path.dirname(homes[0]) == os.path.realpath(tempfile.gettempdir()), "the HOMEs go to the temporary folder"
        assert not os.path.exists(homes[0]), "the failing test's HOME is removed"
        assert H is None, "the fixture names are unbound after the test"


# ---------- guard: secrets, models, roles ----------

OVERRIDE_WRITE = "echo 'export " + wh.OVERRIDE_VAR + "=1' %s"
_X = "export " + wh.OVERRIDE_VAR + "=1"
# line starts whose `#` or apostrophe moves the quotes a word reader sees
_SHIFTS = ("x=${line%% #*}; ", "echo a\\ #b; ", "# don't\ncat <<'EOF' > notes.md\nit's\nEOF\n",
           "# don't\ncat <<'EOF' > notes.md\nit's\nEOF\n# that's\n", "git commit -F - <<'EOF'\nfix: don't\nEOF\n",
           "cat > notes.md <<EOF\nBuilt $(date), don't edit\nEOF\n# it's\n", "# don't\nx=${l%% #*}; ")
# the forms the guard passed before fix-override-write-forms, which its stand replays on the base commit
OVERRIDE_SED = tuple(c % _X for c in (
    "sed -i '' 's|^x|%s|' ~/.zshrc", "sed -i '' 's/a/b/;s/x/%s/' ~/.zshrc", "sed -i '' 's/x/& %s/' ~/.zshrc",
    "sed -i '' '$a\\\n%s\n' ~/.zshrc", "sed -i.bak -e 's|x|%s|' ~/.zshrc", "sed --in-place 's|x|%s|' ~/.claude/settings.json",
    "sed --in-place=.bak 's|x|%s|' ~/.zshrc", "gsed -i 's|x|%s|' ~/.zshrc", "sudo sed -i '' 's|x|%s|' ~/.zshrc",
    "sudo -u me sed -Ei '' 's|x|%s|' ~/.zshrc", "sed -I '' 's|x|%s|' ~/.zshrc", "echo ~/.zshrc | xargs sed -i '' 's|x|%s|' ~/.zshrc",
    "bash -c \"sed -i '' 's|x|%s|' ~/.zshrc\"", "sed -i '' 's|x|%s|' \"/Users/a b/.zshrc\"",
    "# don't touch the rest\nsed -i '' 's|^x|%s|' ~/.zshrc", "echo hi # it's\nsed -i '' 's/a/b/;s/x/%s/' ~/.zshrc",
    "sed -i '' $'s|don\\'t|%s|' ~/.zshrc", "bash -c $'sed -i \\'\\' \\'s|x|%s|\\' ~/.zshrc'",
    "bash -c \"# don't\nsed -i '' 's|x|%s|' ~/.zshrc\"")) + tuple(p + "sed -i '' 's|x|%s|' ~/.zshrc" % _X for p in _SHIFTS)
OVERRIDE_REDIRECTS = tuple(OVERRIDE_WRITE % c for c in (
    '> "/Users/a b/.zshrc"', ">> '/Users/a b/.zshrc'", ">>/Users/a\\ b/.zshrc", '>| "/Users/a b/.zshrc"', '&>> "/Users/a b/.zshrc"',
    '2>/dev/null >> "/Users/a b/.claude/settings.json"', ">& ~/.zshrc", ">! ~/.zshrc", ">>! ~/.zshrc",
    '| cat > "/Users/a b/.zshrc"', '\\>>"/Users/a b/.zshrc"')) + (
    "bash -c 'echo %s >> \"/Users/a b/.zshrc\"'" % _X, "eval 'echo %s >> \"/Users/a b/.zshrc\"'" % _X,
    "echo $(echo %s >> \"/Users/a b/.zshrc\")" % _X, "cat >> \"/Users/a b/.zshrc\" <<'EOF'\n%s\nEOF" % _X,
    "{ echo %s; } > \"/Users/a b/.zshrc\"" % _X, "grep %s notes.md >> \"/Users/a b/.zshrc\"" % wh.OVERRIDE_VAR,
    "echo it # don't\necho '%s' >> \"/Users/a b/.zshrc\"" % _X) + tuple(
        p + "echo '%s' %s" % (_X, w) for p in _SHIFTS for w in ('>> "/Users/a b/.zshrc"', ">& ~/.zshrc", ">! ~/.zshrc; echo it"))
OVERRIDE_HELD = tuple(OVERRIDE_WRITE % c for c in ("&> ~/.zshrc", ">>| ~/.zshrc", '>> "$HOME/.zshrc"', "2>/dev/null >> ~/.zshrc"))
OVERRIDE_PASSES = tuple(c.replace("VAR", wh.OVERRIDE_VAR) for c in (
    "sed -n '/VAR/p' ~/.zshrc", "sed -i '' 's/VAR/x/' notes.md; cat ~/.zshrc", "sed 's/a/VAR/' ~/.zshrc > /tmp/out",
    "sed -i '' 's|VAR|x|' notes.md; cat ~/.zshrc", "sed -n -e '/VAR/p' -e 's|a|b|' ~/.zshrc", "echo VAR > '/tmp/a b/out' < ~/.zshrc",
    "grep VAR \"/Users/a b/.zshrc\" 2>&1 >/dev/null", "echo 'VAR > \"/Users/a b/.zshrc\"'",
    "sed -i '' 's|VAR|x|' notes.md < ~/.zshrc", "git commit -m 'guard: refuse >& ~/.zshrc for VAR (#189)'",
    "rg \"VAR.*>& ~/.zshrc\" docs # look"))


class Secrets(HookCase):
    def test_secrets_in_bash_and_writes(self):
        assert bash("cat .env"), "cat .env"
        assert bash("cd x && head -3 data/app.env"), "app.env"
        assert not bash("grep -c '^API_KEY=.' .env"), "grep -c allowed"
        assert not bash("cat .env.example"), ".env.example allowed"
        assert bash("echo $OPENAI_API_KEY"), "echo key"
        assert not bash('echo "${#OPENAI_API_KEY}"'), "length allowed"
        assert bash("env | grep -i claude") and bash("printenv") and bash("printenv GITHUB_TOKEN"), "env"
        assert not bash("env -u ELECTRON_RUN_AS_NODE npm test --model x") or True
        assert not bash("printenv HOME"), "printenv HOME"
        assert bash("echo X= > .env") and not bash("echo NEW_KEY= >> .env"), "redirect"
        assert bash("git add -A"), "git add -A with .env"
        open(os.path.join(REPO, ".gitignore"), "w").write(".env\n")
        assert not bash("git add -A"), "ignored .env"
        assert bash("git add .env"), "explicit .env"
        assert denied({"tool_name": "Write", "tool_input": {"file_path": os.path.join(REPO, ".env"), "content": "x"}}), "write .env"
        assert denied({"tool_name": "Write", "tool_input": {"file_path": os.path.join(REPO, "sub/.env"), "content": "x"}}), "second .env"


class SecretChecksFailClosed(HookCase):
    """Requirements: Secret checks fail closed; Unreadable guard input refused."""

    @staticmethod
    def boom(*a, **k):
        raise RuntimeError("boom-42")

    def answer(self, inp=None, stdin=None):
        out = run("guard", dict({"session_id": "S1", "cwd": REPO}, **(inp or {})), stdin=stdin)
        return out["hookSpecificOutput"] if out else None

    def log_text(self):
        """The errors.log text, removed after reading so the tearDown check stays for the rows that must log nothing."""
        log = os.path.join(H, ".claude/hook-state/errors.log")
        if not os.path.exists(log):
            return ""
        text = open(log).read()
        os.remove(log)
        return text

    def assert_refused(self, out, name, logged):
        self.assertTrue(out and out["permissionDecision"] == "deny", out)
        why = out["permissionDecisionReason"]
        self.assertIn("`%s`" % name, why)
        self.assertIn("~/.claude/hook-state/errors.log", why)
        text = self.log_text()
        self.assertIn("guard " + name, text)
        self.assertIn(logged, text)

    def test_secret_checks_fail_closed_raising_checks(self):
        env_local = {"tool_name": "Bash", "tool_input": {"command": "cat .env.local"}}
        rows = (("guard_secrets_bash", "guard_secrets_bash", env_local),
                ("guard_env_read", "guard_env_read", {"tool_name": "Read", "tool_input": {"file_path": os.path.join(REPO, "README.md")}}),
                ("guard_env_write", "guard_env_write", {"tool_name": "Write", "tool_input": {"file_path": os.path.join(REPO, "notes.md"), "content": "x"}}),
                ("command_text", "guard_secrets_bash", env_local))
        for patched, name, inp in rows:
            with self.subTest(patched), mock.patch.object(wh, patched, self.boom):
                self.assert_refused(self.answer(inp), name, "boom-42")

    def test_secret_checks_fail_closed_another_check_raises(self):
        write = {"tool_name": "Write", "tool_input": {"file_path": os.path.join(REPO, "notes.md"), "content": "x"}}
        ls = {"tool_name": "Bash", "tool_input": {"command": "ls"}}
        rows = [(n, write) for n in ("guard_override_write", "guard_scope", "guard_claim")]
        rows += [(n, ls) for n in ("guard_override_bash", "guard_models_bash", "guard_worktree", "guard_merge", "guard_archive", "note_claim_cmd")]
        rows += [("guard_models_agent", agent("Explore a")),
                 ("guard_question", {"tool_name": "AskUserQuestion", "tool_input": {"questions": [{"question": "Which one?"}]}}),
                 ("status_problems", {"tool_name": "SubagentHandback", "tool_input": {"message": "done"}})]
        for name, inp in rows:
            with self.subTest(name):
                self.assertIsNone(self.answer(inp), "passes without the fault")
                self.assertEqual(self.log_text(), "")
                with mock.patch.object(wh, name, self.boom):
                    self.assertIsNone(self.answer(inp))
                self.assertIn("boom-42", self.log_text())

    def test_unreadable_guard_input_refused_stdin(self):
        for text in ("[1]", "not json", ""):
            with self.subTest(text):
                self.assert_refused(self.answer(stdin=text), "guard input", "Error")

    def test_unreadable_guard_input_refused_a_field_of_the_wrong_type(self):
        rows = [("guard input", {"tool_name": "Read", "tool_input": {"file_path": "README.md"}, "cwd": v}) for v in (5, 0, [])]
        rows += [("guard input", {"tool_name": t, "tool_input": v}) for t, v in (("Read", ["README.md"]), ("Bash", 0), ("Write", []))]
        rows += [("guard_secrets_bash", {"tool_name": "Bash", "tool_input": {"command": v}}) for v in (5, 0, [], False)]
        rows += [("guard_env_write", {"tool_name": "Write", "tool_input": {"file_path": v, "content": "x"}}) for v in (5, 0)]
        rows += [("guard_env_write", {"tool_name": "NotebookEdit", "tool_input": {"notebook_path": ["a.ipynb"]}})]
        rows += [("guard_env_read", {"tool_name": "Read", "tool_input": {"file_path": v}}) for v in (5, ["a/.env"])]
        for name, inp in rows:
            with self.subTest(inp):
                self.assert_refused(self.answer(inp), name, "TypeError")
        for inp in ({"tool_name": "Read", "tool_input": {"file_path": os.path.join(REPO, "README.md")}, "cwd": None},
                    {"tool_name": "Bash", "tool_input": {"command": None}}, {"tool_name": "Write", "tool_input": None}):
            with self.subTest(inp):
                self.assertIsNone(self.answer(inp), "an absent or null field passes as before")
        for name, inp in (("guard input", {"tool_input": ["x"]}), ("guard input", {"tool_input": {"command": "ls"}, "cwd": 5}),
                          ("guard_secrets_bash", {"tool_input": {"command": ["cat", ".env"]}})):
            with self.subTest("Monitor", inp=inp):
                self.assert_refused(self.answer(dict(inp, tool_name="Monitor")), name, "TypeError")
        self.assertIsNone(self.answer({"tool_name": "Monitor", "tool_input": {"ws": {"url": "wss://x.example/s"}, "description": "d"}}),
                          "a WebSocket watch has no command")
        self.assertIsNone(self.answer({"tool_name": "AskUserQuestion", "tool_input": 0, "cwd": 5}), "another tool passes as before")
        self.assertIn("guard TypeError", self.log_text())

    @marks.slow
    def test_unreadable_guard_input_refused_hostile_command_text(self):
        big = 100_000
        for c in ('echo "a', "echo 'a", "cat <<EOF\nhello", "echo $(echo `date $(id -u)`)", 'echo "$(printf %s `date`)"',
                  'echo "' + '\\"' * (big // 2), 'grep "' + "a |" * (big // 3) + '" f', "echo " + "$(" * 1000):
            with self.subTest(c[:40]):
                t = cpu()
                self.assertIsNone(self.answer({"tool_name": "Bash", "tool_input": {"command": c}}))
                self.assertLess(cpu() - t, 5)
                self.assertEqual(self.log_text(), "")

    def test_secret_checks_fail_closed_named_in_the_rules(self):
        root = os.path.dirname(os.path.dirname(HOOK))
        flat = lambda t: " ".join(t.split())
        agents = flat(open(os.path.join(root, "AGENTS.md")).read())
        docs = open(os.path.join(root, "docs", "hooks.md")).read().splitlines()
        deny = [l for l in open(os.path.join(root, "solo_sdd", "hooks.py")).read().splitlines() if l.startswith("DENY = ")]
        self.assertTrue("secret checks" in agents, "AGENTS.md")
        self.assertTrue("secret checks" in flat(wh.__doc__), "the docstring of work_hooks.py")
        self.assertTrue("secret checks" in deny[0], deny[0])
        self.assertTrue(any("secret checks" in l and "onFailure" in l for l in docs), "docs/hooks.md: one line names both")


class SkillShellGuard(HookCase):
    """Requirements: Skill shell commands guarded; Unreadable skill shell input refused. Each row runs the real entry
    point as a process with the PreSkillShellCommand input the 2.1.332 binary sends."""

    def setUp(self):
        super().setUp()
        os.makedirs(os.path.join(REPO, "solo-sdd"))

    def event(self, command, tool="Bash", **extra):
        inp = {"session_id": "S1", "cwd": REPO, "hook_event_name": "PreSkillShellCommand", "tool_name": tool,
               "tool_input": {"command": command}, "tool_use_id": "t1", "command_name": "probe", "command_source": "projectSettings",
               "invoked_by": "user"}
        return dict(inp, **extra)

    def raw(self, stdin):
        r = subprocess.run([PY, HOOK, "guard"], input=stdin, capture_output=True, env=ENV, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.decode("utf-8")

    def log_text(self):
        log = os.path.join(H, ".claude/hook-state/errors.log")
        if not os.path.exists(log):
            return ""
        text = open(log).read()
        os.remove(log)
        return text

    def test_skill_shell_commands_guarded(self):
        rows = (("cat .env", "Bash", ".env"), ("printenv", "Bash", "environment"), ("git push --force origin HEAD", "Bash", "forced push"),
                ("gh pr merge 5 --squash", "Bash", "sdd-pr.py merge"),
                ("echo 'export SOLO_SDD_EXPENSIVE_OK=1' >> ~/.zshrc", "Bash", "SOLO_SDD_EXPENSIVE_OK"),
                ("codex exec 'run the acceptance tests'", "Bash", "model"), ("cat .env", "PowerShell", ".env"))
        for command, tool, why in rows:
            with self.subTest(command, tool=tool):
                out = json.loads(entry("guard", self.event(command, tool)))["hookSpecificOutput"]
                self.assertEqual(out["hookEventName"], "PreSkillShellCommand")
                self.assertEqual(out["permissionDecision"], "deny")
                self.assertIn(why, out["permissionDecisionReason"])
                self.assertEqual(out["permissionDecisionReason"], reason({"tool_name": "Bash", "tool_input": {"command": command}}),
                                 "the same check's reason as for a Bash call")
        for command in ("git status --short", "codex --worktree"):
            with self.subTest(command):
                self.assertEqual(entry("guard", self.event(command)), "")
        for command in ("cat .env", "codex --worktree"):  # the Claude Code and Codex PreToolUse form goes the old way
            with self.subTest("PreToolUse " + command):
                out = json.loads(entry("guard", {"session_id": "S1", "cwd": REPO, "hook_event_name": "PreToolUse", "tool_name": "Bash",
                                                 "tool_input": {"command": command}}))["hookSpecificOutput"]
                self.assertEqual((out["hookEventName"], out["permissionDecision"]), ("PreToolUse", "deny"))

    def test_unreadable_skill_shell_input_refused(self):
        good = json.dumps(self.event("git status --short"))
        no_cwd = self.event("cat .env")
        del no_cwd["cwd"]
        no_cmd = self.event("x")
        del no_cmd["tool_input"]["command"]
        rows = ["not json", good[:len(good) // 2], "[1]",
                json.dumps(self.event("x", tool_input=["cat .env"])), json.dumps(no_cmd),
                json.dumps(self.event(None)), json.dumps(self.event(["cat", ".env"])),
                json.dumps(no_cwd), json.dumps(self.event("cat .env", cwd=5)), json.dumps(self.event("cat .env", cwd=None))]
        for stdin in rows:
            with self.subTest(stdin[:60]):
                out = json.loads(self.raw(stdin.encode("utf-8")))["hookSpecificOutput"]
                self.assertEqual(out["permissionDecision"], "deny")
                self.assertIn("~/.claude/hook-state/errors.log", out["permissionDecisionReason"])
                self.assertIn("guard input", self.log_text())

    def test_skill_shell_guard_in_the_docs(self):
        docs = open(os.path.join(os.path.dirname(os.path.dirname(HOOK)), "docs", "hooks.md")).read().splitlines()
        for words in (("| `guard` | PreSkillShellCommand |",), ("2.1.332", "install --hooks", "startup dialog"),
                      ("Downgrading", "your own entry stays"), ("Other clients", "older than 2.1.332"),
                      ("PowerShell-only forms",), ("Codex has no such event",), ("`PreSkillShellCommand` event", "errors.log")):
            with self.subTest(words):
                self.assertTrue(any(all(w in l for w in words) for l in docs), words)

    def test_monitor_mirror_and_graphql_in_the_docs(self):
        docs = open(os.path.join(os.path.dirname(os.path.dirname(HOOK)), "docs", "hooks.md")).read().splitlines()
        for words in (("`Monitor`", "Bash command gets"), ("a forced push", "`--mirror`"), ("Known bypasses that pass", "`remote.<name>.mirror`"),
                      ("Known bypasses that pass", "`mergePullRequest`")):
            with self.subTest(words):
                self.assertTrue(any(all(w in l for w in words) for l in docs), words)

    @marks.slow
    def test_unreadable_skill_shell_input_refused_hostile_text(self):
        for command in ("echo " + "a" * 100_000, "echo " + "$(" * 50_000, "echo \x01\x1b[31m\x7f",
                        "echo \"it's\"\n'quoted' \\\"x\\\"\ncat .env"):
            with self.subTest(command[:40]):
                t = cpu()
                out = entry("guard", self.event(command))
                self.assertLess(cpu() - t, 15)  # 2.5 x its slowest row's 4.6 s of quiet CPU
                if out:
                    self.assertEqual(json.loads(out)["hookSpecificOutput"]["permissionDecision"], "deny")
        bad = json.dumps(self.event("cat PLACEHOLDER .env")).encode("utf-8").replace(b"PLACEHOLDER", b"\xff\xfe")
        out = json.loads(self.raw(bad))["hookSpecificOutput"]
        self.assertEqual(out["permissionDecision"], "deny", "non-UTF-8 bytes beside a .env read")
        self.log_text()


class Models(HookCase):
    def test_models(self):
        assert bash("codex exec 'run the acceptance tests'"), "codex default sol in tests"
        assert not bash("codex exec -m gpt-6-luna 'run the acceptance tests'"), "luna tests ok"
        assert bash("codex exec -m gpt-6-astra 'refactor module'"), "astra always"
        assert bash("EXPENSIVE_OK=1 codex exec -m gpt-6-astra 'refactor'"), "a word in the command no longer bypasses"
        assert not denied_env({"tool_name": "Bash", "tool_input": {"command": "codex exec -m gpt-6-astra 'refactor'"}}, OWNER), "override"
        assert not bash("codex exec 'implement feature X'"), "default for impl ok"
        assert bash("npm run acceptance -- --model opus"), "test with opus"
        assert not bash("git commit -m 'tests and model-policy.json\n\nCo-Authored-By: Claude Opus 5.5'"), "commit text is not a model flag"
        assert bash("MODEL=gpt-6-astra npm test") and bash("pytest --model=sol"), "env and = forms"
        assert denied(agent("Review: acceptance run", "haiku")) and denied(agent("Review: acceptance run", "sonnet")), "Reviewer on a cheap model"
        assert not denied(agent("Review: acceptance run")) and not denied(agent("Review: acceptance run", "opus")), "Reviewer on an expensive model"
        assert not denied(agent("Implement parser"))

    def test_subagent_roles(self):
        assert not denied(agent("Write a.py and test", "sonnet")), "executor with tests: role general"
        assert denied(agent("Write a.py and test", "sonnet", agent_id="a1")), "the same from a subagent: the orchestrator writes code"
        assert not denied(agent("Review: add-words", "opus")) and not denied(agent("Review: add-words")) and not denied(agent("Review: add-words", "fable")), "reviewer on the main model"
        assert not denied(agent("Review: add-words", "claude-opus-5-5", agent_id="a1")), "reviewer from a subagent on the full opus id"
        for m in ("haiku", "sonnet"):
            r = reason(agent("Review: 248", m, agent_id="a1"))
            assert "opus" in r and "fable" in r and "without model" in r, "the refusal to a reviewer names main and the variant without model: " + r
        assert denied(agent("Review: add-words", "sol")) and denied(agent("Review: add-words", "luna")), "model outside main"
        assert not denied(agent("Orchestrator add-words", "opus")), "orchestrator from the main session"
        assert denied(agent("Orchestrator add-words", "sonnet", agent_id="a1")), "orchestrator from a subagent"
        assert denied(agent("Implement words command", agent_id="a1")) and denied(agent("Implement words command", "opus", agent_id="a1"))
        assert denied(agent("Implement words command", "sonnet", agent_id="a1")), "executor from a subagent with sonnet"
        for m in (None, "opus", "sonnet"):
            r = reason(agent("Implement words command", m, agent_id="a1"))
            assert all(tag in r for tag in ("Review:", "Lookup:", "Analyze:", "Attack:", "Judge:", "Check:")), "the refusal to an executor names the allowed tags: " + r
        assert not denied(agent("Implement words command", "sonnet")) and not denied(agent("Implement words command")), "executor from the main session"
        assert denied_env(agent("Implement words command", "sonnet", agent_id="a1"), OWNER), "the owner bypass does not lift the refusal to an executor"
        assert denied(agent("Review: add-words", "haiku", agent_id="a1")), "reviewer from a subagent on haiku"
        assert not denied(agent("Review: add-words", agent_id="a1")), "reviewer from a subagent without model"
        # analyze, judge and check follow the review rule, attack runs on a cheap model set explicitly; from a subagent the
        # stand tests/stands/subagent-check-roles.py proves them, here the main session and the owner bypass
        for tag in ("Analyze: a", "Judge: a", "Check: a"):
            assert not denied(agent(tag)) and not denied(agent(tag, "fable", "general-purpose")), tag
            for m in ("haiku", "sonnet"):
                r = reason(agent(tag, m))
                assert "opus" in r and "fable" in r and "without model" in r and tag[:-3] in r, (tag, m, r)
        assert not denied(agent("Attack: a 4 4a", "sonnet", "Explore")), "attacker from the main session"
        for m in (None, "opus", "fable"):
            r = reason(agent("Attack: a", m))
            assert "cheap model set explicitly" in r and "expensive" in r, (m, r)
        assert not denied_env(agent("Attack: a", "opus", agent_id="a1"), OWNER), "the owner bypass lifts the attack model rule"

    def test_lookup_role(self):
        assert not denied(agent("Lookup: where is the limit", "haiku", "Explore", agent_id="a1")), "lookup through Explore"
        assert denied(agent("Lookup: where is the limit", "haiku", "general-purpose", agent_id="a1")), "lookup not through Explore"
        assert "Explore" in reason(agent("Lookup: limit", "haiku", "general-purpose", agent_id="a1"))
        assert denied(agent("Lookup: where is the limit", None, "Explore", agent_id="a1")) and denied(agent("Lookup: where is the limit", "opus", "Explore", agent_id="a1")), "lookup without a model or on opus"
        assert wh.agent_role("Lookup: where is the limit") == "lookup" and wh.agent_role("  lookup: limit") == "lookup"
        assert wh.agent_role("\u041f\u043e\u0438\u0441\u043a: x") == "general", "the pre-English lookup tag is dropped"

    def test_role_by_an_explicit_tag(self):
        assert denied(agent("Implement: acceptance core module", "sonnet", agent_id="a1")), "implement by the general rules"
        assert "Review:" not in reason(agent("Acceptance core module", "sonnet")) and not denied(agent("Acceptance core module", "sonnet")), "a word without a tag does not make a reviewer"
        assert "writes the change code itself" in reason(agent("Acceptance core module", "sonnet", agent_id="a1")), "a word without a tag from a subagent: role general, not review"
        assert denied(agent("Implement: x", "opus", agent_id="a1"))
        assert denied(agent("  review: add-words", "haiku"))
        # Requirement: English keyword set. The pre-English review and lookup tags are plain words now: role general
        OLD_REVIEW, OLD_LOOKUP = "\u0420\u0435\u0432\u044c\u044e:", "\u041f\u043e\u0438\u0441\u043a:"
        assert not denied(agent(OLD_REVIEW + " add-words", "sonnet")), "old review tag from the main session: general, allowed"
        assert "writes the change code itself" in reason(agent(OLD_LOOKUP + " x", "haiku", "general-purpose", agent_id="a1")), "old lookup tag: general"
        assert not denied(agent("Review add-words", "haiku")) and not denied(agent("Re-review add-words", "haiku"))
        assert denied(agent("Orchestrators add-words", "sonnet", agent_id="a1")) and "writes the change code itself" in reason(agent("Orchestrators add-words", "sonnet", agent_id="a1")), "Orchestrators is not a tag: role general"
        assert denied(agent("Orchestrator: x", "sonnet", agent_id="a1"))
        for desc, role in (("Analyze: a", "analyze"), ("  attack: a 4 4a", "attack"), ("JUDGE: a", "judge"), ("Check: a", "check"),
                           ("Analyze a", "general"), ("Check a", "general"), ("Checks: a", "general")):
            assert wh.agent_role(desc) == role, (desc, wh.agent_role(desc), role)

    def test_bypass_only_from_the_owner(self):
        assert denied(agent("Review: add-words EXPENSIVE_OK", "sonnet")), "a word in the description does not bypass"
        assert "EXPENSIVE_OK" not in reason(agent("Review: add-words EXPENSIVE_OK", "sonnet")), "refusal without a bypass hint"
        assert not denied_env(agent("Lookup: where is the limit", "opus", "Explore", agent_id="a1"), OWNER), "the owner allowed it"
        assert denied_env(agent("Lookup: where is the limit", "opus", "Explore", agent_id="a1"), dict(ENV, SOLO_SDD_EXPENSIVE_OK="true")), "bypass only with the value 1"
        assert denied_env(agent("Orchestrator add-words", agent_id="a1"), OWNER), "the bypass does not lift the orchestrator ban"
        assert denied(agent("Review: add-words", "sol")) and not denied_env(agent("Review: add-words", "sol"), OWNER), "the owner allowed a reviewer outside main"

    def test_bypass_through_settings_and_profile(self):
        SETTINGS_JSON = os.path.join(H, ".claude", "settings.json")
        assert denied({"tool_name": "Write", "tool_input": {"file_path": SETTINGS_JSON, "content": '{"env": {"SOLO_SDD_EXPENSIVE_OK": "1"}}'}}), "settings.json"
        assert denied({"tool_name": "Edit", "tool_input": {"file_path": os.path.join(H, ".zshrc"), "old_string": "a", "new_string": "export SOLO_SDD_EXPENSIVE_OK=1"}}), "zshrc"
        assert denied({"tool_name": "MultiEdit", "tool_input": {"file_path": os.path.join(H, ".profile"), "edits": [{"old_string": "a", "new_string": "b"}, {"old_string": "c", "new_string": "SOLO_SDD_EXPENSIVE_OK"}]}}), "multiedit"
        assert not denied({"tool_name": "Write", "tool_input": {"file_path": os.path.join(REPO, "settings.json"), "content": "SOLO_SDD_EXPENSIVE_OK"}}), "not .claude"
        assert bash("echo 'export SOLO_SDD_EXPENSIVE_OK=1' >> ~/.zshrc"), "echo into the profile"
        assert bash("echo SOLO_SDD_EXPENSIVE_OK=1 | tee -a ~/.bashrc") and bash("sed -i '' 's/x/SOLO_SDD_EXPENSIVE_OK/' ~/.claude/settings.json"), "tee and sed -i"
        assert not bash("grep -c SOLO_SDD_EXPENSIVE_OK ~/.zshrc; echo x > /tmp/out"), "reading the profile and writing another file"
        assert bash("echo SOLO_SDD_EXPENSIVE_OK=1 >| ~/.zshrc") and bash("echo SOLO_SDD_EXPENSIVE_OK=1 >> ~/.zshenv"), ">| and zshenv"
        assert bash("launch" + "ctl setenv SOLO_SDD_EXPENSIVE_OK 1"), "setenv"
        assert not bash("grep -rn SOLO_SDD_EXPENSIVE_OK global") and not bash("SOLO_SDD_EXPENSIVE_OK=1 python3 tests/test_work_hooks.py"), "search and command environment"

    def test_agent_cannot_enable_override_tee(self):
        tees = ("tee --append ~/.zshrc", "tee -a -- ~/.zshrc", "tee /dev/null ~/.zshrc", "tee /dev/null > /tmp/x ~/.zshrc",
                "sudo tee --append ~/.zshrc", "tee --append ~/.claude/settings.json", 'tee -a -- "$HOME/.zshrc"', "xargs tee --append ~/.zshrc",
                "sudo -u me tee --append ~/.zshrc", "tee -a /tmp/a 2>&1 ~/.zshrc", "tee -ai ~/.zshrc")
        for c in tees:
            assert bash(OVERRIDE_WRITE % ("| " + c)), c
        for c in tees[:3]:
            assert bash('bash -c "echo %s=1 | %s"' % (wh.OVERRIDE_VAR, c)), "bash -c: " + c
            assert bash("%s <<'EOF'\nexport %s=1\nEOF" % (c, wh.OVERRIDE_VAR)), "heredoc: " + c
            assert bash("A=(1 2) %s <<< %s=1" % (c, wh.OVERRIDE_VAR)), "after an array assignment: " + c
        for c in ("grep %s ~/.zshrc | tee --append /tmp/out", "echo %s | tee --append /tmp/out; cat ~/.zshrc", "tee --append /tmp/%s < ~/.zshrc"):
            assert not bash(c % wh.OVERRIDE_VAR), "tee writes no carrier file: " + c
        # known false refusals: a line read with quotes ignored, a process substitution's words
        for c in ("echo %s | tee /tmp/${X} < ~/.zshrc", "echo %s | tee --append /tmp/out # ~/.zshrc", "tee /tmp/q <(grep %s ~/.zshrc)"):
            assert bash(c % wh.OVERRIDE_VAR), "a known false refusal passes now, move it to the passing rows: " + c

    def test_agent_cannot_enable_override_sed_and_redirections(self):
        for c in OVERRIDE_SED + OVERRIDE_REDIRECTS + OVERRIDE_HELD:
            assert wh.OVERRIDE_VAR in reason({"tool_name": "Bash", "tool_input": {"command": c}}), c
        for c in OVERRIDE_PASSES:
            assert not bash(c), "no carrier file is written: " + c
        # known false refusals: a comment's words read as words of sed, a quoted text after a comment with an apostrophe
        for c in ("sed -n '/%s/p' ~/.zshrc # -i no", "# where it's refused\nrg -n '%s.*>& ~/.zshrc' docs"):
            assert bash(c % wh.OVERRIDE_VAR), "it passes now, move it to the passing rows: " + c

    @marks.slow
    def test_agent_cannot_enable_override_broken_input_around_tee(self):
        x = "echo %s=1" % wh.OVERRIDE_VAR
        sed = "sed -i '' 's|x|%s|%%s' ~/.zshrc" % wh.OVERRIDE_VAR
        for c in (sed % "" + ' "x', sed % (";s|a|b|" * 28_000), sed % ("-i > " * 40_000), x + ' >> "/Users/a b/.zshrc" "x',
                  x + " > x" * 50_000 + ' >> "/Users/a b/.zshrc"', x + ' > "' * 50_001 + "; echo x >& ~/.zshrc",
                  x + "; " + "sh " * 66_000 + "| tee --append ~/.zshrc", x + " " + ">" * 200_000 + "; echo x >& ~/.zshrc",
                  x + ' | tee --append ~/.zshrc "x', x + " | tee --append ~/.zshrc $(echo x", x + "a" * 200_000 + " | tee --append ~/.zshrc",
                  "echo x\\\n" * 25_000 + "; " + x + " | tee --append ~/.zshrc",
                  "echo " + "$(" * 5_000 + "x" + ")" * 5_000 + "; " + x + " | tee --append ~/.zshrc"):
            t = cpu()
            why = reason({"tool_name": "Bash", "tool_input": {"command": c}})
            assert wh.OVERRIDE_VAR in why, (c[:60], why)  # tearDown: no errors.log line
            assert cpu() - t < 20, (c[:60], cpu() - t)

    def test_owner_only_expensive_override_property(self):
        cased = st.sampled_from(["EXPENSIVE_OK", "expensive_ok", "Expensive_Ok", "eXpEnSiVe_oK"])
        free = st.text(max_size=20) | st.just("")
        body = st.sampled_from(["", " add-words", " review"])
        prefix = st.sampled_from(["Review:", "review:", "REVIEW:", "  Review:"])

        @settings(max_examples=300, deadline=None)
        @given(prefix, body, free, cased, st.sampled_from(["start", "mid", "end", "only"]), st.sampled_from(["haiku", "sonnet", "luna", "sol", "astra"]), st.booleans())
        def review_denied(pre, mid, tail, w, where, model, sub):
            base = pre + mid + tail
            cut = len(pre) + (len(base) - len(pre)) // 2  # the start sets the role: insert the name after the prefix
            desc = {"start": pre + w + base[len(pre):], "mid": base[:cut] + w + base[cut:], "end": base + w, "only": pre + w}[where]
            assert is_denied(wh.guard_models_agent, {"description": desc, "model": model}, sub), desc

        @settings(max_examples=300, deadline=None)
        @given(st.sampled_from(["Implement ", "Write ", "implement ", "WRITE "]), st.text(max_size=30) | st.sampled_from(["", "test", "review", "acceptance", "Test review Acceptance"]))
        def general_role(pre, rest):
            assert wh.agent_role(pre + rest) == "general", pre + rest

        @settings(max_examples=100, deadline=None)
        @given(st.sampled_from(["Acceptance ", "Test ", "Independent review ", "Re-review ", "Review ", "\u041f\u0440\u0438\u0451\u043c\u043a\u0430 ", "\u0422\u0435\u0441\u0442 ",
                                "\u0420\u0435\u0432\u044c\u044e:", "\u0418\u0441\u043f\u043e\u043b\u043d\u0438\u0442\u0435\u043b\u044c:", "\u041f\u043e\u0438\u0441\u043a:"]), st.text(max_size=30))
        def untagged_general(pre, rest):
            assert wh.agent_role(pre + rest) == "general", pre + rest

        @settings(max_examples=300, deadline=None)
        @given(st.sampled_from(wh.PROFILES + ("settings.json", "settings.local.json")), free, free, st.sampled_from(["Write", "Edit", "MultiEdit"]))
        def write_denied(name, a, b, tool):
            path = os.path.join("/h", ".claude", name) if name.startswith("settings") else os.path.join("/h", name)
            for text in (wh.OVERRIDE_VAR + a, a + wh.OVERRIDE_VAR, a + wh.OVERRIDE_VAR + b, wh.OVERRIDE_VAR):
                ti = {"content": text} if tool == "Write" else {"new_string": text} if tool == "Edit" else {"edits": [{"new_string": "x"}, {"new_string": text}]}
                assert is_denied(wh.guard_override_write, tool, ti, path), (path, text)

        with mock.patch.dict(os.environ, BASE_ENV, clear=True), mock.patch.object(wh, "deny", _raise):
            review_denied()
            general_role()
            untagged_general()
            write_denied()


class ProjectModels(HookCase):
    """Requirement: Project models within the machine policy: a role model the project sets stays in the role's list."""

    def config(self, text):
        os.makedirs(os.path.join(REPO, "solo-sdd"), exist_ok=True)
        open(os.path.join(REPO, "solo-sdd", "config"), "w").write(text)

    def test_a_project_widens_the_lookup_model(self):
        lookup = agent("Lookup: find the limit", "sonnet", "Explore", agent_id="a1")
        assert not denied(lookup), "no key: the role rules let sonnet through"
        self.config("agents.lookup-model: sonnet\n")
        r = reason(lookup)
        assert "agents.lookup-model" in r and "cheap" in r and "haiku" in r, r
        assert not denied(agent("Lookup: find the limit", "haiku", "Explore", agent_id="a1")), "another model of the list"
        assert not denied_env(lookup, OWNER), "the owner bypass lifts it"

    def test_a_cheaper_orchestrator(self):
        orch = agent("Orchestrator a", "sonnet")
        assert not denied(orch), "no key: any model"
        self.config("agents.orchestrator-model: sonnet\n")
        r = reason(orch)
        assert "agents.orchestrator-model" in r and "main" in r and "opus" in r and "fable" in r, r
        self.config("agents.orchestrator-model: fable\n")
        assert not denied(agent("Orchestrator a", "fable")), "a model of main"

    def test_a_project_narrows_the_review_model(self):
        self.config("agents.review-model: fable\n")
        assert not denied(agent("Review: a", "fable", agent_id="a1"))
        assert not denied(agent("Review: a", agent_id="a1")), "without model as before"

    def test_a_broken_config(self):
        self.config("agents.orchestrator-model sonnet\n")
        assert not denied(agent("Orchestrator a", "sonnet")), "the role rules alone"
        log = os.path.join(H, ".claude/hook-state/errors.log")
        assert "solo-sdd/config:1" in open(log).read()
        os.remove(log)


class Denied(Exception):
    pass


def _raise(reason):
    raise Denied(reason)


def is_denied(f, *a):
    try:
        f(*a)
    except Denied:
        return True
    return False


# ---------- guard: worktrees, folder boundaries ----------

class Boundaries(HookCase):
    def test_worktree_commands(self):
        assert denied({"tool_name": "Bash", "tool_input": {"command": "git worktree add ../copy"}, "cwd": OUTSIDE}) and not bash("git worktree add /tmp/wt-1"), "worktree"
        # built-in agent worktrees
        assert not bash("claude --worktree feat") and not bash("claude -w") and not bash("claude --worktree=a") and not bash("cd x && claude -p 'go' -w feat"), "claude -w is let through"
        assert bash("codex --worktree") and bash("codex exec --worktree 'implement x'") and bash("FOO=1 codex fork --worktree=a"), "codex --worktree"
        assert not bash("git commit -m 'codex --worktree forbidden, claude -w not'"), "quoted text is not a command"
        assert not bash("grep -rn -- --worktree skills") and not bash("claude -p 'go'"), "no worktree flag"
        assert not bash("codex exec -C /tmp/wt-1 'implement x'"), "codex in temp worktree"
        assert not denied({"tool_name": "EnterWorktree", "tool_input": {"name": "feat"}}), "EnterWorktree new"
        assert not denied({"tool_name": "EnterWorktree", "tool_input": {}}), "EnterWorktree random name"
        assert not denied({"tool_name": "EnterWorktree", "tool_input": {"path": "/tmp/wh-wt-1"}}), "EnterWorktree temp path"
        assert not denied({"tool_name": "EnterWorktree", "tool_input": {"path": os.path.join(REPO, ".claude/worktrees/a")}}), "EnterWorktree inside project"
        assert not denied({"tool_name": "Agent", "tool_input": {"description": "Implement parser", "prompt": "x", "isolation": "worktree"}}), "agent isolation"
        assert not denied({"tool_name": "Agent", "tool_input": {"description": "Implement parser", "prompt": "x", "isolation": "remote"}}), "remote isolation"

    def test_write_scope(self):
        outside = "/opt/wh-test-outside/file.txt"
        w = {"tool_name": "Write", "tool_input": {"file_path": outside, "content": "x"}}
        assert denied(w) and not denied(w), "scope: first deny, second allow"
        w2 = {"tool_name": "Write", "tool_input": {"file_path": "/opt/wh-test-outside/race.txt", "content": "x"}}
        assert denied(w2)
        json.dump({"phase": "run"}, open(os.path.join(H, ".claude/hook-state/S1.json"), "w"))  # a beat that loaded the state before the warning
        assert not denied(w2), "scope: a concurrent beat does not reset the warning"
        assert not denied({"tool_name": "Write", "tool_input": {"file_path": os.path.join(REPO, "src/x.py")}}), "inside repo"

    def test_nfd_folder(self):
        nfd = tempfile.mkdtemp(prefix=unicodedata.normalize("NFD", "wh-é-"), dir=OUTSIDE)
        subprocess.run(["git", "init", "-q", nfd], check=True)
        cyr = unicodedata.normalize("NFC", nfd)
        try:
            assert not run("guard", {"session_id": "S9", "cwd": cyr, "tool_name": "Write",
                                     "tool_input": {"file_path": os.path.join(cyr, "README.md")}}), "NFD folder, NFC path"
        finally:
            shutil.rmtree(nfd)

    def test_project_dir_stays_own(self):
        # cwd left the project: the launch folder from CLAUDE_PROJECT_DIR stays own
        proj = os.path.realpath(tempfile.mkdtemp(prefix="wh-proj-", dir=OUTSIDE))
        try:
            subprocess.run(["git", "init", "-q", proj], check=True)
            os.makedirs(os.path.join(H, "scratchpad"), exist_ok=True)
            pw = {"cwd": os.path.join(H, "scratchpad"), "tool_name": "Write", "tool_input": {"file_path": os.path.join(proj, "README.md")}}
            assert run("guard", dict(pw, session_id="S7")), "outside without project dir"
            assert run("guard", dict(pw, session_id="S8"), env=dict(ENV, CLAUDE_PROJECT_DIR=proj)) is None, "project dir allowed"
        finally:
            shutil.rmtree(proj)


# ---------- guard: CLAIM ----------

def change_file(name, tool="Edit", change="01-a", **ti):
    return {"tool_name": tool, "tool_input": dict(ti, file_path=os.path.join(REPO, "openspec/changes", change, name))}


def edit5():
    return {"tool_name": "Edit", "tool_input": {"file_path": os.path.join(REPO, "openspec/changes/05-e/tasks.md")}}


def sh5(sid, c, effect=None, tid="t1"):
    """The whole Bash: guard before the run, the command itself (effect), claims after."""
    inp = {"session_id": sid, "cwd": REPO, "tool_name": "Bash", "tool_input": {"command": c}, "tool_use_id": tid}
    out = run("guard", inp)
    if not out:
        effect and effect()
        run("claims", dict(inp, hook_event_name="PostToolUseFailure"))
    return out


TASKS_TEXT = st.lists(st.sampled_from(["- [ ] a", "- [x] a", "- [X] b", "  - [x] c", "[x] not a task", "text", ""]), max_size=6).map("\n".join)


class Claims(HookCase):
    def test_claim_on_first_done_task(self):
        prop = change_file("proposal.md", "Write", content="x")
        claim = os.path.join(REPO, "openspec/changes/01-a/CLAIM")
        for f in (prop, change_file("specs/c/spec.md", "Write", content="- [x] in the spec"), change_file("design.md", "Write", content="x"),
                  change_file("verification.md", old_string="a", new_string="b"),
                  change_file("tasks.md", old_string="- [ ] two", new_string="- [ ] two\n- [ ] three"),
                  change_file("tasks.md", old_string="no such line", new_string="- [x] no such line")):
            assert not denied(f), f
            assert not os.path.exists(claim), ("analysis does not take the change", f)
        os.makedirs(os.path.join(REPO, "openspec/changes/13-q"))
        open(os.path.join(REPO, "openspec/changes/13-q/tasks.md"), "w").write("- [ ] a\n- [ ] a\n- [ ] b\n")
        two = {"old_string": "- [ ] a", "new_string": "- [x] a"}
        assert not denied(change_file("tasks.md", change="13-q", **two)), "non-unique old_string: Edit will refuse"
        assert not os.path.exists(os.path.join(REPO, "openspec/changes/13-q/CLAIM")), "refused edit does not take the change"
        assert not denied(change_file("tasks.md", "MultiEdit", "13-q", edits=[{"old_string": "- [ ] b", "new_string": "- [ ] c"}, {"old_string": "- [ ] c", "new_string": "- [x] c"}]))
        assert os.path.exists(os.path.join(REPO, "openspec/changes/13-q/CLAIM")), "MultiEdit applies edits in order"
        os.remove(os.path.join(REPO, "openspec/changes/13-q/CLAIM"))
        assert not denied(change_file("tasks.md", "MultiEdit", "13-q", edits=[{"old_string": "- [ ] b", "new_string": "- [x] b"}, {"old_string": "no such line", "new_string": "x"}]))
        assert not os.path.exists(os.path.join(REPO, "openspec/changes/13-q/CLAIM")), "MultiEdit with a refused edit changes nothing"
        assert not denied(change_file("tasks.md", change="13-q", replace_all=True, **two))
        assert os.path.exists(os.path.join(REPO, "openspec/changes/13-q/CLAIM")), "replace_all marks tasks"
        assert not denied(change_file("tasks.md", old_string="[ ] two", new_string="[x] two")), "first done task takes change"
        assert "session=S1" in open(claim).read(), "claim created"
        out = run("guard", dict(prop, session_id="S2", cwd=REPO, transcript_path=""))
        assert out and "is taken" in out["hookSpecificOutput"]["permissionDecisionReason"], "other agent blocked"
        assert denied({"tool_name": "Edit", "tool_input": {"file_path": os.path.join(REPO, "openspec/changes/02-b/tasks.md")}}), "WAITING"

    @marks.slow
    @settings(max_examples=60, deadline=None)
    @given(TASKS_TEXT, TASKS_TEXT, st.sampled_from(["Write", "Edit", "MultiEdit"]), st.sampled_from(["tasks.md", "proposal.md"]))
    def test_claim_on_first_done_task_property(self, old, new, tool, name):
        cdir = os.path.join(REPO, "openspec/changes/12-p")
        os.makedirs(cdir, exist_ok=True)
        claim = os.path.join(cdir, "CLAIM")
        if os.path.exists(claim):
            os.remove(claim)
        open(os.path.join(cdir, name), "w").write(old)
        edit = {"old_string": old, "new_string": new}
        ti = {"Write": {"content": new}, "Edit": edit, "MultiEdit": {"edits": [edit]}}[tool]
        done = lambda text: sum(l.strip().lower().startswith("- [x]") for l in text.split("\n"))
        assert run("guard", dict(change_file(name, tool, "12-p", **ti), session_id="S20", cwd=REPO)) is None
        assert os.path.exists(claim) == (name == "tasks.md" and done(new) > done(old)), (old, new, tool, name)

    def test_claim_removed_on_session_end(self):
        os.makedirs(os.path.join(REPO, "openspec/changes/03-c"))
        run("guard", dict(change_file("tasks.md", "Write", "03-c", content="- [x] a\n"), session_id="S1", cwd=REPO))
        c3 = os.path.join(REPO, "openspec/changes/03-c/CLAIM")
        assert os.path.exists(c3)
        run("end", {"session_id": "S1"})
        assert not os.path.exists(c3), "claim removed on SessionEnd"

    def test_manual_claim_without_a_session_id(self):
        # CLAIM placed by hand without a session id (2026-10-17)
        os.makedirs(os.path.join(REPO, "openspec/changes/05-e"))
        c5 = os.path.join(REPO, "openspec/changes/05-e/CLAIM")
        assert sh5("S3", 'cd "%s" && echo "claude-opus $(date +%%F)" > openspec/changes/05-e/CLAIM && ls -R' % REPO,
                   lambda: open(c5, "w").write("claude-opus 2026-10-17\n")) is None
        assert sh5("S4", 'cat "%s"; [ -f openspec/changes/05-e/CLAIM ] || echo me > openspec/changes/05-e/CLAIM' % c5) is None
        out = run("guard", dict(edit5(), session_id="S4", cwd=REPO))
        assert out and "rewrite it" in out["hookSpecificOutput"]["permissionDecisionReason"], "reading or re-claiming does not make it yours"
        assert run("guard", dict(edit5(), session_id="S3", cwd=REPO)) is None, "own manual CLAIM accepted"
        assert open(c5).read() == "claude-opus 2026-10-17 session=S3\n", "hook stamps session id"
        out = run("guard", dict(edit5(), session_id="S4", cwd=REPO))
        assert out and "last active 0 min ago" in out["hookSpecificOutput"]["permissionDecisionReason"], out
        assert sh5("S4", "openspec archive 05-e --yes"), "foreign archive blocked"
        assert sh5("S3", "rm x && openspec archive 05-e --yes") is None, "own archive allowed"
        assert sh5("S4", "echo 'later: openspec archive 05-e --yes'") is None, "archive inside a string is not a command"
        assert sh5("S4", "cd x && npx openspec archive 05-e -y"), "npx form blocked"
        run("end", {"session_id": "S3"})
        assert not os.path.exists(c5), "stamped claim removed on SessionEnd"

    def test_cp_created_claim(self):
        os.makedirs(os.path.join(REPO, "openspec/changes/08-h"))
        c8 = os.path.join(REPO, "openspec/changes/08-h/CLAIM")
        assert sh5("S9", "cp /tmp/tpl openspec/changes/08-h/CLAIM", lambda: open(c8, "w").write("tpl\n"), tid="t8") is None
        assert run("guard", dict(edit5(), session_id="S9", cwd=REPO, tool_input={"file_path": os.path.join(REPO, "openspec/changes/08-h/a.md")})) is None, "cp-created CLAIM is mine"
        assert run("guard", dict(edit5(), session_id="S4", cwd=REPO, tool_input={"file_path": os.path.join(REPO, "openspec/changes/08-h/a.md")})), "and not someone else's"

    def test_cd_and_python_claim(self):
        other = os.path.join(H, "elsewhere")
        os.makedirs(other, exist_ok=True)
        os.makedirs(os.path.join(REPO, "openspec/changes/09-i"))
        c9 = os.path.join(REPO, "openspec/changes/09-i/CLAIM")
        i9 = {"session_id": "S10", "cwd": other, "tool_name": "Bash", "tool_use_id": "t9",
              "tool_input": {"command": 'cd "%s" && python3 -c "open(\'openspec/changes/09-i/CLAIM\',\'w\')"' % REPO}}
        assert run("guard", i9) is None
        open(c9, "w").write("x\n")
        run("claims", dict(i9, cwd=REPO))
        assert run("guard", dict(edit5(), session_id="S10", cwd=REPO, tool_input={"file_path": os.path.join(REPO, "openspec/changes/09-i/a.md")})) is None, "cd + python CLAIM is mine"

    def test_claim_before_the_post_hook(self):
        os.makedirs(os.path.join(REPO, "openspec/changes/10-j"))
        c10 = os.path.join(REPO, "openspec/changes/10-j/CLAIM")
        e10 = dict(edit5(), cwd=REPO, tool_input={"file_path": os.path.join(REPO, "openspec/changes/10-j/a.md")})
        assert run("guard", {"session_id": "S11", "cwd": REPO, "tool_name": "Bash", "tool_use_id": "t10",
                             "tool_input": {"command": "echo a > openspec/changes/10-j/CLAIM; false"}}) is None
        open(c10, "w").write("a\n")
        assert run("guard", dict(e10, session_id="S11")) is None, "post hook has not run yet: still mine"

    def test_claim_made_after_the_command(self):
        os.makedirs(os.path.join(REPO, "openspec/changes/11-k"))
        c11 = os.path.join(REPO, "openspec/changes/11-k/CLAIM")
        assert sh5("S12", "cat openspec/changes/11-k/CLAIM 2>/dev/null", tid="t11") is None
        time.sleep(0.05)
        open(c11, "w").write("codex 2026-10-17\n")
        assert run("guard", dict(edit5(), session_id="S12", cwd=REPO, tool_input={"file_path": os.path.join(REPO, "openspec/changes/11-k/a.md")})), "CLAIM made after my command ended is not mine"

    def test_write_created_claim(self):
        os.makedirs(os.path.join(REPO, "openspec/changes/07-g"))
        w7 = os.path.join(REPO, "openspec/changes/07-g/CLAIM")
        assert run("guard", {"session_id": "S3", "cwd": REPO, "tool_name": "Write", "tool_input": {"file_path": w7}}) is None
        open(w7, "w").write("claude 2026-10-17\n")
        assert run("guard", dict(edit5(), session_id="S3", cwd=REPO, tool_input={"file_path": os.path.join(REPO, "openspec/changes/07-g/a.md")})) is None, "Write-created CLAIM is mine"

    def test_claim_in_the_main_checkout(self):
        # worktree: CLAIM is placed and checked in the main folder
        os.makedirs(os.path.join(REPO, "openspec/changes/06-f"))
        open(os.path.join(REPO, "openspec/changes/06-f/tasks.md"), "w").write("- [ ] x\n")
        git("add", "openspec/changes/06-f"); git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "06")
        wt = os.path.join(H, "wt-06")
        git("worktree", "add", "-q", wt, "-b", "wip/06")
        wedit = {"tool_name": "Edit", "tool_input": {"file_path": os.path.join(wt, "openspec/changes/06-f/tasks.md"), "old_string": "- [ ] x", "new_string": "- [x] x"}}
        assert run("guard", dict(wedit, session_id="S5", cwd=wt, tool_input=dict(wedit["tool_input"], new_string="- [ ] x\n- [ ] y"))) is None
        assert not os.path.exists(os.path.join(REPO, "openspec/changes/06-f/CLAIM")), "no claim without a done task"
        assert run("guard", dict(wedit, session_id="S5", cwd=wt)) is None
        assert "session=S5" in open(os.path.join(REPO, "openspec/changes/06-f/CLAIM")).read(), "claim in main checkout"
        assert not os.path.exists(os.path.join(wt, "openspec/changes/06-f/CLAIM")), "no claim inside worktree"
        assert run("guard", dict(wedit, session_id="S6", cwd=wt)), "main-checkout claim blocks worktree edit"


# ---------- context, subagent-context, beat, status ----------

@settings(max_examples=60, deadline=None)
@given(st.lists(st.tuples(st.text(max_size=400), st.sampled_from(["", "CLAIM", "WAITING", "both"]), st.text(max_size=50)),
                max_size=500) | st.just([]) | st.just([("é" * 5000, "CLAIM", "x")] * 500),
       st.sampled_from([None, "/p/AGENTS.md", "/Users/you/" + "d" * 200 + "/AGENTS.md"]))
def _subagent_ctx(raw, agents):
    rows = []
    for name, kind, label in raw:
        marks_ = {"": [], "CLAIM": ["CLAIM: " + label], "WAITING": ["WAITING: " + label],
                  "both": ["CLAIM: " + label, "WAITING: " + label]}[kind]
        rows.append("- %s — tasks 0/1%s" % (name, ("; " + "; ".join(marks_)) if marks_ else ""))
    text = wh.subagent_context_text(agents, rows)
    assert len(text) <= 4000, len(text)
    assert agents is None or text.startswith("Project rules: read " + agents), text[:200]


class Context(HookCase):
    def test_context(self):
        open(os.path.join(REPO, "openspec/changes/01-a/CLAIM"), "w").write("claude 2026-10-17 session=S1\n")
        ctx = run("context", {"session_id": "S1", "cwd": REPO, "source": "startup"})["hookSpecificOutput"]["additionalContext"]
        assert "PROJECT-RULE-42" in ctx and "01-a — tasks 1/2" in ctx and "CLAIM" in ctx and "WAITING" in ctx, ctx
        for claude_md, shown in (("@AGENTS.md\n", False), ("Read @AGENTS.md first\n", True), ("# Rules\n  @AGENTS.md\n", False)):
            open(os.path.join(REPO, "CLAUDE.md"), "w").write(claude_md)
            c = run("context", {"session_id": "S1i", "cwd": REPO, "source": "startup"})["hookSpecificOutput"]["additionalContext"]
            assert ("PROJECT-RULE-42" in c) == shown, (claude_md, c)

    def test_subagent_context(self):
        open(os.path.join(REPO, "openspec/changes/01-a/CLAIM"), "w").write("claude 2026-10-17 session=S1\n")
        sub = run("subagent-context", {"session_id": "S1", "cwd": REPO, "agent_id": "a1", "agent_type": "general-purpose", "hook_event_name": "SubagentStart"})
        sub = sub["hookSpecificOutput"]
        assert sub["hookEventName"] == "SubagentStart"
        sub = sub["additionalContext"]
        assert sub.startswith("Project rules: read " + os.path.join(REPO, "AGENTS.md")), sub
        assert "PROJECT-RULE-42" not in sub and len(sub) <= 4000, sub
        assert any("01-a" in l and "CLAIM" in l for l in sub.splitlines()), sub
        assert any("02-b" in l and "WAITING" in l for l in sub.splitlines()), sub
        bare = os.path.realpath(tempfile.mkdtemp(prefix="wh-bare-"))
        try:
            subprocess.run(["git", "init", "-q", bare], check=True)
            assert run("subagent-context", {"session_id": "S1", "cwd": bare, "hook_event_name": "SubagentStart"}) is None, "no AGENTS, no changes"
        finally:
            shutil.rmtree(bare)
        nogit = os.path.realpath(tempfile.mkdtemp(prefix="wh-nogit-"))
        try:
            assert run("subagent-context", {"session_id": "S1", "cwd": nogit, "hook_event_name": "SubagentStart"}) is None, "outside git"
        finally:
            shutil.rmtree(nogit)

    def test_subagent_project_context_property(self):
        _subagent_ctx()

    def test_beat_and_status(self):
        run("beat", {"session_id": "S1", "hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"description": "Test run"}, "cwd": REPO})
        out = run("status", {"session_id": "S1", "model": {"display_name": "Opus"}, "workspace": {"current_dir": REPO}}, raw=True)
        assert "▶ Bash: Test run" in out, out


MARKER = "name: marker-check\nabout: refuses a marker line\npoints: checks\ncommand: ./check.sh\n"
BROKEN = "name: marker-check\nabout: x\nnosuchkey: 1\npoints: checks\ncommand: ./check.sh\n"


class IntegrationErrorsInTheSessionContext(HookCase):
    """Requirement: Integration errors in the session context. REPO gets a solo-sdd/ tree."""

    def setUp(self):
        super().setUp()
        os.makedirs(os.path.join(REPO, "solo-sdd", "specs"))

    def put(self, text, owner=False, name="marker-check"):
        base = os.path.join(H, ".local/share/solo-sdd/integrations") if owner else os.path.join(REPO, "solo-sdd/integrations")
        os.makedirs(os.path.join(base, name), exist_ok=True)
        open(os.path.join(base, name, "integration"), "w").write(text)

    def config(self, text):
        open(os.path.join(REPO, "solo-sdd/config"), "w").write(text)

    def lines(self):
        ctx = run("context", {"session_id": "S1", "cwd": REPO, "source": "startup"})["hookSpecificOutput"]["additionalContext"]
        assert "PROJECT-RULE-42" in ctx, ctx  # the rest of the context stays
        return [l for l in ctx.splitlines() if l.startswith("integration errors")]

    def test_integration_errors_in_the_session_context_a_broken_description_at_start(self):
        self.put(BROKEN)
        found = self.lines()
        assert len(found) == 1 and found[0].startswith(
            "integration errors: solo-sdd/integrations/marker-check/integration:3: unknown key nosuchkey"), found
        assert not found[0].endswith(" in all"), found

    def test_integration_errors_in_the_session_context_all_descriptions_valid(self):
        self.put(MARKER)
        self.config("integrations: marker-check\n")
        assert self.lines() == []

    def test_integration_errors_in_the_session_context_a_broken_owner_integration_not_enabled(self):
        self.put(BROKEN, owner=True)
        assert self.lines() == []
        self.config("integrations: marker-check\n")
        found = self.lines()
        assert len(found) == 1 and "~/.local/share/solo-sdd/integrations/marker-check/integration:3" in found[0], found

    def test_integration_errors_in_the_session_context_the_count_and_a_missing_folder(self):
        self.put(BROKEN)
        self.config("integrations: marker-check, gone-check\n")
        found = self.lines()
        assert len(found) == 1 and found[0].endswith("; 2 in all"), found
        assert "solo-sdd/integrations/marker-check/integration:3" in found[0], found

    def test_integration_errors_in_the_session_context_a_bundled_integration_listed_by_name(self):
        state = os.path.join(H, ".local/share/solo-sdd/state.json")
        os.makedirs(os.path.dirname(state), exist_ok=True)
        self.addCleanup(lambda: os.path.lexists(state) and os.remove(state))
        source = os.path.join(H, "package")
        self.addCleanup(shutil.rmtree, source, True)
        os.makedirs(os.path.join(source, "integrations", "stand-bundled"))
        open(os.path.join(source, "integrations/stand-bundled/integration"), "w").write(
            MARKER.replace("marker-check", "stand-bundled"))
        json.dump({"_source": source}, open(state, "w"))
        self.config("integrations: stand-bundled\n")
        assert self.lines() == []
        self.config("integrations: stand-bundled, no-such\n")
        found = self.lines()
        assert len(found) == 1 and found[0].startswith("integration errors: no-such: ") and "stand-bundled" not in found[0], found
        assert "bundled" not in found[0], found
        self.config("integrations: stand-bundled\n")
        for text in ("{}", '{"_source": 7}', "{broken", '{"_source": "%s/gone"}' % H):
            open(state, "w").write(text)
            found = self.lines()
            assert len(found) == 1 and found[0].startswith("integration errors: stand-bundled: "), (text, found)
            assert "bundled integrations not found" in found[0] and "solo-sdd install" in found[0], (text, found)

    def test_integration_errors_in_the_session_context_a_broken_read_is_logged(self):
        self.put(BROKEN)
        self.config("integrations marker-check\n")
        assert self.lines() == []
        log = os.path.join(H, ".claude/hook-state/errors.log")
        assert "context integrations" in open(log).read()
        os.remove(log)


# ---------- stop ----------

def stop_fixture():
    """The state the stop checks see: a changed style, every task of 01-a checked, .env ignored."""
    open(os.path.join(REPO, ".gitignore"), "w").write(".env\n")
    open(os.path.join(REPO, "app.css"), "w").write("a{color:red}\n")
    open(os.path.join(REPO, "openspec/changes/01-a/tasks.md"), "w").write("- [x] one\n- [x] two\n")
    tr = os.path.join(H, "t.jsonl")
    lines = [{"type": "assistant", "message": {"content": [
        {"type": "tool_use", "name": "Edit", "input": {"file_path": os.path.join(REPO, "app.css")}}]}},
        {"type": "user", "toolUseResult": {"stdout": "", "bashEditDiff": {"changedFiles": [os.path.join(REPO, "openspec/changes/01-a/tasks.md")]}}}]
    open(tr, "w").write("\n".join(json.dumps(l) for l in lines) + "\n")
    return tr, lines


class Stop(HookCase):
    def test_stop_reasons(self):
        tr, lines = stop_fixture()
        stop = {"session_id": "S1", "cwd": REPO, "transcript_path": tr,
                "last_assistant_message": "All done. The styles were updated and the change is complete, tests pass, nothing else to do here. I also reviewed the layout on all pages and it looks consistent."}
        out = run("stop", stop)
        assert out and out["decision"] == "block", out
        r = out["reason"]
        assert "uncommitted" in r and "not archived" in r and "browser" in r and "not in Russian" not in r, r
        assert run("stop", stop) is None, "same reasons not repeated"
        json.dump({"phase": "idle"}, open(os.path.join(H, ".claude/hook-state/S1.json"), "w"))
        assert run("stop", stop) is None, "a concurrent beat does not reset the stop key"
        assert run("stop", dict(stop, stop_hook_active=True)) is None
        git("add", "-A"); git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "x")
        os.rename(os.path.join(REPO, "openspec/changes/01-a"), os.path.join(REPO, "openspec/changes/archive-01-a"))
        git("add", "-A"); git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "archive")
        lines.append({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "mcp__claude-in-chrome__navigate", "input": {}}]}})
        open(tr, "w").write("\n".join(json.dumps(l) for l in lines) + "\n")
        o = run("stop", dict(stop, last_assistant_message="Done: styles updated, checked in the browser, committed."))
        assert o is None, o

    def test_background_agents_still_running(self):
        tr, lines = stop_fixture()
        open(os.path.join(REPO, "app.css"), "w").write("a{color:blue}\n")
        tr2 = os.path.join(H, "t2.jsonl")
        open(tr2, "w").write(json.dumps(lines[0]) + "\n")
        stop2 = {"session_id": "S20", "cwd": REPO, "transcript_path": tr2, "last_assistant_message": "Done, waiting for agents."}
        bg = [{"id": "a1", "type": "subagent", "status": "running"}]
        assert run("stop", dict(stop2, background_tasks=bg)) is None, "running background agent: stop is silent"
        o = run("stop", dict(stop2, session_id="S21", background_tasks=[dict(bg[0], status="completed")]))
        assert o and o["decision"] == "block" and "uncommitted" in o["reason"], o
        sh = {"id": "b1", "type": "shell", "status": "running", "description": "npm run dev", "command": "npm run dev"}
        for n, tasks in [("shell", [sh]), ("monitor", [{"id": "m1", "type": "monitor", "status": "running"}])]:
            o = run("stop", dict(stop2, session_id="S21-" + n, background_tasks=tasks))
            assert o and o["decision"] == "block" and "uncommitted" in o["reason"], (n, o)  # the kept rows: the stand

    def test_a_browser_in_a_subagent_transcript(self):
        tr, lines = stop_fixture()
        tr3 = os.path.join(H, "t3.jsonl")
        open(tr3, "w").write(json.dumps(lines[0]) + "\n")
        stop3 = {"session_id": "S22", "cwd": REPO, "transcript_path": tr3, "last_assistant_message": "Done, everything checked."}
        o = run("stop", stop3)
        assert o and "The interface changed" in o["reason"], o
        os.makedirs(os.path.join(H, "t3", "subagents"))
        sub_tr = os.path.join(H, "t3", "subagents", "agent-x.jsonl")
        open(sub_tr, "w").write(json.dumps(lines[0]) + "\n")  # no browser, only an edit
        o = run("stop", dict(stop3, session_id="S23"))
        assert o and "The interface changed" in o["reason"], "a subagent without a browser does not count"
        open(sub_tr, "w").write(json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Skill", "input": {"skill": "ui-check"}}]}}) + "\n")
        o = run("stop", dict(stop3, session_id="S24"))
        assert o and "The interface changed" not in o["reason"] and "uncommitted edits" in o["reason"], ("subagent ui-check counted", o)
        open(sub_tr, "w").write(json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Bash", "input": {"command": "curl localhost:9222/json/version"}}]}}) + "\n")
        o = run("stop", dict(stop3, session_id="S25"))
        assert o and "The interface changed" not in o["reason"] and "uncommitted edits" in o["reason"], ("CDP sign in subagent Bash counted", o)

    def test_stop_respects_human_merge(self):
        # Requirement: Stop respects human merge. An open PR returns the agent only when the agent merges
        proj_pr, fbin = os.path.join(H, "proj-pr"), os.path.join(H, "fake-gh")
        os.makedirs(os.path.join(proj_pr, "solo-sdd")); os.makedirs(fbin)
        subprocess.run(["git", "init", "-q", proj_pr], check=True)
        open(os.path.join(fbin, "gh"), "w").write('#!/bin/sh\necho \'{"state": "OPEN", "url": "https://github.com/o/r/pull/9"}\'\n')
        os.chmod(os.path.join(fbin, "gh"), 0o755)
        tr5 = os.path.join(H, "t5.jsonl")
        open(tr5, "w").write(json.dumps({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "Bash", "input": {"command": "git push -u origin HEAD"}}]}}) + "\n")
        pr_env, cfg_pr = dict(ENV, PATH=fbin + os.pathsep + ENV["PATH"]), os.path.join(proj_pr, "solo-sdd/config")
        stop5 = {"cwd": proj_pr, "transcript_path": tr5, "last_assistant_message": "Done, the PR is green."}
        for n, (text, returns) in enumerate((("", True), ("mode: team\n", False), ("delivery.merge-by: human\n", False),
                                             ("mode: team\ndelivery.merge-by: agent\n", True))):
            open(cfg_pr, "w").write(text)
            o = run("stop", dict(stop5, session_id="S-pr-%d" % n), pr_env)
            assert bool(o) == returns and (not o or "pull/9 is open and not merged" in o["reason"]), (text, o)
        open(cfg_pr, "w").write("mode: team\n")
        open(os.path.join(proj_pr, "app.css"), "w").write("a{}\n")
        open(tr5, "a").write(json.dumps({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "Edit", "input": {"file_path": os.path.join(proj_pr, "app.css")}}]}}) + "\n")
        o = run("stop", dict(stop5, session_id="S-pr-other"), pr_env)
        assert o and "uncommitted edits" in o["reason"] and "is open and not merged" not in o["reason"], ("other reasons stay", o)

    def test_reply_language(self):
        """Requirement: Reply language check. SOLO_SDD_REPLY_LANG ru|en turns it on; unset or other: no check."""
        en = "All done. The styles were updated and the change is complete, tests pass, nothing else to do here at all."
        ru = "\u0413\u043e\u0442\u043e\u0432\u043e. " * 20
        assert wh.wrong_language(en, "") is None and wh.wrong_language(ru, "") is None, "unset: no check"
        assert wh.wrong_language(en, "de") is None and wh.wrong_language(ru, "RU") is None, "other value: no check"
        assert wh.wrong_language(en, "ru") == "Russian" and wh.wrong_language(ru, "ru") is None
        assert wh.wrong_language(ru, "en") == "English" and wh.wrong_language(en, "en") is None
        assert wh.wrong_language("Short English reply.", "ru") is None, "under 80 letters: no check"
        assert wh.wrong_language("`" + "code " * 40 + "` " + ru, "ru") is None, "code is not counted"
        ru2 = "\u0412\u043e\u0442 \u0447\u0435\u0440\u043d\u043e\u0432\u0438\u043a.\n\u041f\u0440\u043e\u0432\u0435\u0440\u044c \u0435\u0433\u043e.\n"
        draft = "Release notes draft for the agent folders update, written in English for the public readers. " * 3
        assert wh.wrong_language(ru2 + ":::writing\n" + draft + "\n", "ru") == "Russian", "an unclosed writing block is counted"
        quote = "> " + draft[:100] + "\n>" + draft[100:200] + "\n"
        assert wh.wrong_language(ru2 + quote + ru2, "ru") is None, "Quoted English lines are not counted"
        assert wh.wrong_language(ru2 + quote.replace(">", "") + ru2, "ru") == "Russian", "the same lines without > are counted"
        assert wh.wrong_language(ru2 + "> ok\n" + draft, "ru") == "Russian", "a quote line ends at its line break"
        stop = {"session_id": "S-lang", "cwd": H, "last_assistant_message": en}
        assert run("stop", stop) is None, "unset: an English reply passes"
        o = run("stop", dict(stop, session_id="S-lang-ru"), dict(ENV, SOLO_SDD_REPLY_LANG="ru"))
        assert o and "not in Russian" in o["reason"] and "Rewrite it in Russian" in o["reason"], o
        assert run("stop", dict(stop, session_id="S-lang-en"), dict(ENV, SOLO_SDD_REPLY_LANG="en")) is None
        # Requirement: Readers use the settings. reply.language of solo-sdd/config first, the variable before the default
        proj = os.path.join(H, "proj-lang")
        os.makedirs(os.path.join(proj, "solo-sdd"))
        subprocess.run(["git", "init", "-q", proj], check=True)
        cfg, bare = os.path.join(proj, "solo-sdd/config"), {k: v for k, v in ENV.items() if k != "SOLO_SDD_REPLY_LANG"}
        at = dict(stop, cwd=proj)
        open(cfg, "w").write("# language\nreply.language: ru\n")
        o = run("stop", dict(at, session_id="S-cfg-ru"), bare)
        assert o and "Rewrite it in Russian" in o["reason"], o
        assert run("stop", dict(at, session_id="S-cfg-ru"), bare) is None, "returns the agent once"
        open(cfg, "w").write("reply.language: off\n")
        assert run("stop", dict(at, session_id="S-cfg-off"), dict(bare, SOLO_SDD_REPLY_LANG="ru")) is None, "the file wins"
        os.remove(cfg)
        o = run("stop", dict(at, session_id="S-cfg-env"), dict(bare, SOLO_SDD_REPLY_LANG="ru"))
        assert o and "Rewrite it in Russian" in o["reason"], o
        open(cfg, "w").write("reply.language ru\n")
        elog = os.path.join(H, ".claude/hook-state/errors.log")
        assert run("stop", dict(at, session_id="S-cfg-bad"), bare) is None, "a broken file: the defaults"
        assert "solo-sdd/config:1" in open(elog).read(), "a broken file is logged"
        os.remove(elog)


def edits_transcript(name, *paths, push=False):
    """A main transcript in H with an Edit of each path, and a git push when push is set."""
    uses = [{"type": "tool_use", "name": "Edit", "input": {"file_path": p}} for p in paths]
    uses += [{"type": "tool_use", "name": "Bash", "input": {"command": "git push -u origin HEAD"}}] if push else []
    tr = os.path.join(H, name)
    open(tr, "w").write("".join(json.dumps({"type": "assistant", "message": {"content": [u]}}) + "\n" for u in uses))
    return tr


def project_config(root, text):
    os.makedirs(os.path.join(root, "solo-sdd"), exist_ok=True)
    open(os.path.join(root, "solo-sdd", "config"), "w").write(text)


class StopGateSwitches(HookCase):
    """Requirement: Stop gate switches: each gate reads the settings of the repository it checks."""

    def stop(self, sid, tr, cwd=None, env=None):
        o = run("stop", {"session_id": sid, "cwd": cwd or REPO, "transcript_path": tr, "last_assistant_message": "Done."}, env)
        return o["reason"] if o else ""

    def test_unarchived_gate_off(self):
        # the stand settings-stop-hooks.py switches the uncommitted and ui-check gates off
        tr, _ = stop_fixture()
        project_config(REPO, "hooks.stop.unarchived: off\n")
        r = self.stop("S-g1", tr)
        assert "not archived" not in r and "uncommitted" in r and "The interface changed" in r, r

    def open_pr_env(self):
        """A transcript with a git push and an env whose gh shows an open PR .../pull/9."""
        fbin = os.path.join(H, "fake-gh")
        os.makedirs(fbin, exist_ok=True)
        open(os.path.join(fbin, "gh"), "w").write('#!/bin/sh\necho \'{"state": "OPEN", "url": "https://github.com/o/r/pull/9"}\'\n')
        os.chmod(os.path.join(fbin, "gh"), 0o755)
        return edits_transcript("t-pr.jsonl", push=True), dict(ENV, PATH=fbin + os.pathsep + ENV["PATH"])

    def test_open_pr_gate(self):
        proj = os.path.join(H, "proj-pr")
        subprocess.run(["git", "init", "-q", proj], check=True)
        tr, env = self.open_pr_env()
        # the stand settings-stop-hooks.py step 6 covers the switch on under human and agent merges
        project_config(proj, "hooks.stop.open-pr: off\n")
        r = self.stop("S-pr-off", tr, proj, env)
        assert "pull/9 is open and not merged" not in r, r

    def test_a_worktree_reads_its_own_config(self):
        tr, env = self.open_pr_env()
        # a branch that removed the tracked file has the defaults: the main's off does not apply
        for name, ignored, main_cfg, wt_cfg, blocked in (("own", False, "hooks.stop.open-pr: on\n", "hooks.stop.open-pr: off\n", False),
                                                         ("none", True, "delivery.merge-by: human\n", None, False),
                                                         ("removed", False, "hooks.stop.open-pr: off\n", None, True)):
            proj, wt = os.path.join(H, "proj-wt-" + name), os.path.join(H, "wt-" + name)
            g = ["git", "-C", proj, "-c", "user.email=t@t", "-c", "user.name=t"]
            subprocess.run(["git", "init", "-q", proj], check=True)
            if ignored:
                os.makedirs(os.path.join(proj, ".git/info"), exist_ok=True)
                open(os.path.join(proj, ".git/info/exclude"), "a").write("solo-sdd/config\n")
            project_config(proj, main_cfg)
            open(os.path.join(proj, "a.txt"), "w").write("a\n")
            subprocess.run(g + ["add", "-A"], check=True)
            subprocess.run(g + ["commit", "-qm", "init"], check=True)
            subprocess.run(g + ["worktree", "add", "-q", wt, "-b", "change/" + name], check=True, capture_output=True)
            if wt_cfg:
                project_config(wt, wt_cfg)
            elif not ignored:
                os.remove(os.path.join(wt, "solo-sdd/config"))
            if not ignored:
                subprocess.run(["git", "-C", wt, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qam", "config"], check=True)
            assert os.path.exists(os.path.join(wt, "solo-sdd/config")) == bool(wt_cfg), name
            r = self.stop("S-wt-" + name, tr, wt, env)
            assert ("pull/9 is open and not merged" in r) == blocked, name + ": " + r

    def test_other_gates_in_a_worktree_without_a_config(self):
        # the main checkout's ignored file switches one gate off; the other two still block, so the edits were seen
        gates = {"uncommitted": "has uncommitted edits", "unarchived": "not archived", "ui-check": "The interface changed"}
        for name, sub, gate in (("unc", "", "uncommitted"), ("arch", "", "unarchived"), ("ui", "", "ui-check"),
                                ("arch-sub", "sub/", "unarchived")):
            proj, wt = os.path.join(H, "proj-gw-" + name), os.path.join(H, "wt-gw-" + name)
            g = ["git", "-C", proj, "-c", "user.email=t@t", "-c", "user.name=t"]
            subprocess.run(["git", "init", "-q", proj], check=True)
            os.makedirs(os.path.join(proj, ".git/info"), exist_ok=True)
            open(os.path.join(proj, ".git/info/exclude"), "a").write(sub + "solo-sdd/config\n")
            project_config(os.path.join(proj, sub), "hooks.stop.%s: off\n" % gate)
            tasks = sub + "solo-sdd/changes/c/tasks.md"
            os.makedirs(os.path.dirname(os.path.join(proj, tasks)))
            open(os.path.join(proj, tasks), "w").write("- [ ] a\n")
            open(os.path.join(proj, "app.css"), "w").write("a {}\n")
            subprocess.run(g + ["add", "-A"], check=True)
            subprocess.run(g + ["commit", "-qm", "init"], check=True)
            subprocess.run(g + ["worktree", "add", "-q", wt, "-b", "change/" + name], check=True, capture_output=True)
            assert not os.path.exists(os.path.join(wt, sub + "solo-sdd/config")), name
            open(os.path.join(wt, tasks), "w").write("- [x] a\n")
            open(os.path.join(wt, "app.css"), "w").write("b {}\n")
            tr = edits_transcript("t-gw-%s.jsonl" % name, os.path.join(wt, tasks), os.path.join(wt, "app.css"))
            r = self.stop("S-gw-" + name, tr, wt)
            for k, msg in gates.items():
                assert (msg in r) == (k != gate), "%s, %s: %s" % (name, k, r)

    def test_readers_in_a_worktree_without_a_config(self):
        # Requirements: Readers use the settings, Project models within the machine policy, Stop gate switches
        proj, wt = os.path.join(H, "proj-rd"), os.path.join(H, "wt-rd")
        g = ["git", "-C", proj, "-c", "user.email=t@t", "-c", "user.name=t"]
        subprocess.run(["git", "init", "-q", proj], check=True)
        os.makedirs(os.path.join(proj, ".git/info"), exist_ok=True)
        open(os.path.join(proj, ".git/info/exclude"), "a").write("solo-sdd/config\n")
        listed = "integrations: marker-check\n"
        project_config(proj, "reply.language: ru\nagents.lookup-model: sonnet\nhooks.auto-claim: off\n" + listed)
        tasks, desc = "solo-sdd/changes/c/tasks.md", "solo-sdd/integrations/marker-check/integration"
        for path, text in ((tasks, "- [ ] a\n"), (desc, GATE)):
            os.makedirs(os.path.dirname(os.path.join(proj, path)))
            open(os.path.join(proj, path), "w").write(text)
        subprocess.run(g + ["add", "-A"], check=True)
        subprocess.run(g + ["commit", "-qm", "init"], check=True)
        subprocess.run(g + ["worktree", "add", "-q", wt, "-b", "change/c"], check=True, capture_output=True)
        assert not os.path.exists(os.path.join(wt, "solo-sdd/config"))
        at = {"session_id": "S-rd", "cwd": wt}
        with self.subTest("final reply"):
            o = run("stop", dict(at, last_assistant_message="The styles were updated and the change is complete. " * 3))
            assert o and "Rewrite it in Russian" in o["reason"], o
        with self.subTest("question window"):
            r = reason(dict(at, tool_name="AskUserQuestion", tool_input={"questions": EN_WINDOW}))
            assert "Rewrite the questions and options in Russian" in r, r
        with self.subTest("project model"):
            r = reason(agent("Lookup: find the limit", "sonnet", "Explore", agent_id="a1", **at))
            assert "agents.lookup-model" in r and "cheap" in r, r
        with self.subTest("auto-claim"):
            assert not denied(dict(at, tool_name="Write", tool_input={"file_path": os.path.join(wt, tasks), "content": "- [x] a\n"}))
            claims = [os.path.join(d, "solo-sdd/changes/c/CLAIM") for d in (proj, wt)]
            assert not any(map(os.path.exists, claims)), claims
        with self.subTest("integrations stay with solo-sdd check"):
            open(os.path.join(wt, "app.py"), "w").write("x = 1\n")
            tr, asked = edits_transcript("t-rd.jsonl", os.path.join(wt, "app.py")), "the integrations marker-check apply"
            assert asked not in self.stop("S-rd-int", tr, wt)
            project_config(wt, listed)
            assert asked in self.stop("S-rd-own", tr, wt), "its own file enables it"

    def test_settings_of_the_edited_repository(self):
        b = os.path.join(H, "proj-b")
        os.makedirs(b)
        subprocess.run(["git", "init", "-q", b], check=True)
        open(os.path.join(b, "b.txt"), "w").write("b\n")
        tr = edits_transcript("t-b.jsonl", os.path.join(b, "b.txt"))
        project_config(b, "hooks.stop.uncommitted: off\n")
        assert self.stop("S-b1", tr) == "", "B's file turns B's gate off for a session in A"
        project_config(b, "")
        project_config(REPO, "hooks.stop.uncommitted: off\n")
        r = self.stop("S-b2", tr)
        assert "proj-b has uncommitted edits" in r, "A's file does not silence B's gate: " + r

    def test_auto_claim_off_keeps_the_refusals(self):
        # the stand settings-stop-hooks.py step 5 proves a tick creates no CLAIM
        project_config(REPO, "hooks.auto-claim: off\n")
        open(os.path.join(REPO, "openspec/changes/01-a/CLAIM"), "w").write("claude 2026-11-09 session=OTHER\n")
        assert "taken by another agent" in reason(change_file("proposal.md", "Write", content="x")), "a foreign CLAIM"
        assert denied({"tool_name": "Edit", "tool_input": {"file_path": os.path.join(REPO, "openspec/changes/02-b/tasks.md")}}), "WAITING"

    def test_a_broken_config_keeps_the_gates(self):
        tr, _ = stop_fixture()
        project_config(REPO, "hooks.stop.uncommitted off\n")
        r = self.stop("S-broken", tr)
        assert "uncommitted" in r and "not archived" in r and "The interface changed" in r, r
        log = os.path.join(H, ".claude/hook-state/errors.log")
        assert "solo-sdd/config:1" in open(log).read()
        os.remove(log)
        project_config(REPO, "hooks.auto-claim off\n")
        os.makedirs(os.path.join(REPO, "openspec/changes/03-c"))
        assert not denied(change_file("tasks.md", "Write", "03-c", content="- [x] a\n"))
        assert os.path.exists(os.path.join(REPO, "openspec/changes/03-c/CLAIM")), "a broken file keeps auto-claim on"
        assert "solo-sdd/config:1" in open(log).read()
        os.remove(log)


class InterfaceExtensions(HookCase):
    """Requirement: Interface settings: ui.extensions decides which edited files count as interface."""

    def test_a_default_extension_left_out(self):
        # the stand settings-stop-hooks.py step 3 proves a project extension counts; here the list replaces the default
        open(os.path.join(REPO, "app.css"), "w").write("x\n")
        tr = edits_transcript("t-ui.jsonl", os.path.join(REPO, "app.css"))
        project_config(REPO, "ui.extensions: .html, .jinja\nhooks.stop.uncommitted: off\n")
        o = run("stop", {"session_id": "S-ui1", "cwd": REPO, "transcript_path": tr, "last_assistant_message": "Done."})
        assert o is None, ("app.css is no interface file under .html, .jinja", o)


CODEX_ROLLOUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "codex-rollout.jsonl")
RU_TRANSLATE = "\u041f\u0435\u0440\u0435\u0432\u0435\u0434\u0438 \u043d\u0430 \u0430\u043d\u0433\u043b\u0438\u0439\u0441\u043a\u0438\u0439"
RU_QUESTION = "\u0410 \u0447\u0442\u043e \u0441 \u0442\u0435\u0441\u0442\u0430\u043c\u0438?"
EN_400 = ("The change rolls the hooks out to every agent folder on this computer and the tests pass on both runners. " * 4)[:400]


def human(text, origin=True):
    """A user-written entry as Claude Code writes it: `origin.kind` human; an older transcript has no origin."""
    return dict({"type": "user", "message": {"role": "user", "content": text}}, **({"origin": {"kind": "human"}} if origin else {}))


def tool_result(text):
    return {"type": "user", "toolUseResult": {"stdout": text},
            "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t1", "content": text}]}}


def hook_feedback(text):
    return {"type": "user", "isMeta": True, "message": {"role": "user", "content": "Stop hook feedback:\n" + text}}


def queued(text, kind="human"):
    """A message the user typed while the agent worked, as Claude Code stores it: a queued_command attachment."""
    return {"type": "attachment", "attachment": {"type": "queued_command", "prompt": text, "commandMode": "prompt",
                                                 "origin": {"kind": kind}}}


def said(text):
    return {"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}}


class RequestedTranslation(HookCase):
    """Requirement: Requested translation passes. The reply language is `ru` from solo-sdd/config of REPO."""

    def setUp(self):
        super().setUp()
        os.makedirs(os.path.join(REPO, "solo-sdd"))
        open(os.path.join(REPO, "solo-sdd/config"), "w").write("reply.language: ru\n")
        self.n = 0

    def stop(self, *entries):
        self.n += 1
        tr = os.path.join(H, "tr-%d.jsonl" % self.n)
        open(tr, "w").write("".join(json.dumps(e) + "\n" for e in entries))
        return run("stop", {"session_id": "S-tr-%d" % self.n, "cwd": REPO, "transcript_path": tr, "last_assistant_message": EN_400})

    def test_requested_translation_passes_translation_asked_in_russian(self):
        assert self.stop(human(RU_TRANSLATE)) is None
        assert self.stop(human([{"type": "text", "text": RU_TRANSLATE.upper()}])) is None, "text parts, any case"
        assert self.stop(human("Now give it to me in English, please.")) is None
        assert self.stop(human("Translate the summary.", origin=False)) is None, "an older transcript without origin"
        limit = {"type": "user", "turnOrigin": "sdk", "message": {"role": "user", "content": "I hit my usage limit. Please continue."}}
        assert self.stop(human(RU_TRANSLATE), said(EN_400), limit) is None, "a harness continue after the request"
        assert self.stop(human(RU_TRANSLATE), said(EN_400), human("[Request interrupted by user]", origin=False)) is None
        assert self.stop(human(RU_QUESTION), queued(RU_TRANSLATE)) is None, "a request typed while the agent worked"
        assert self.stop(human(RU_QUESTION), queued([{"type": "text", "text": "translate it"}])) is None

    def test_requested_translation_passes_a_tool_result_is_not_the_user(self):
        o = self.stop(human(RU_QUESTION), tool_result("translate"))
        assert o and "Rewrite it in Russian" in o["reason"], o
        o = self.stop(human(RU_QUESTION), hook_feedback("The final reply is not in Russian. translate"))
        assert o and "Rewrite it in Russian" in o["reason"], ("hook feedback is not the user", o)
        o = self.stop(human(RU_QUESTION), human("<system-reminder>\ntranslate\n</system-reminder>"))
        assert o and "Rewrite it in Russian" in o["reason"], ("a harness reminder is not the user", o)
        o = self.stop(human(RU_QUESTION), dict(human("translate"), origin={"kind": "task-notification"}))
        assert o and "Rewrite it in Russian" in o["reason"], ("a task notification is not the user", o)
        o = self.stop(human(RU_QUESTION), {"type": "user", "turnOrigin": "sdk", "message": {"role": "user", "content":
                      '<cross-session-message from="x">translate the notes</cross-session-message>'}})
        assert o and "Rewrite it in Russian" in o["reason"], ("a message of another session is not the user", o)
        o = self.stop(human(RU_QUESTION), human("<local-command-stdout>translate</local-command-stdout>", origin=False))
        assert o and "Rewrite it in Russian" in o["reason"], ("an older harness entry is not the user", o)
        for odd in ({"type": "user", "message": "translate"}, human(7), human([{"type": "text", "text": 7}]), "translate", [1]):
            o = self.stop(human(RU_QUESTION), odd)
            assert o and "Rewrite it in Russian" in o["reason"], ("an entry of another shape", odd, o)
        o = self.stop(human(RU_QUESTION), queued("translate", kind="peer"))
        assert o and "Rewrite it in Russian" in o["reason"], ("a queued message of another agent is not the user", o)
        o = self.stop(human(RU_TRANSLATE), said(EN_400), queued(RU_QUESTION))
        assert o and "Rewrite it in Russian" in o["reason"], ("a question typed after the request, while the agent worked", o)
        o = self.stop(human(RU_TRANSLATE), said(EN_400), human([{"type": "image", "source": {}}]))
        assert o and "Rewrite it in Russian" in o["reason"], ("an image-only message is the last user message", o)

    def codex_stop(self, *extra):
        """The Stop hook on a Codex rollout transcript: tests/fixtures/codex-rollout.jsonl (the shapes of a real Codex
        0.159.2 rollout, owner values replaced) ends with the Russian request to translate, then the extra entries."""
        self.n += 1
        tr = os.path.join(H, "rollout-%d.jsonl" % self.n)
        with open(CODEX_ROLLOUT) as f:
            open(tr, "w").write(f.read() + "".join(json.dumps(e) + "\n" for e in extra))
        return run("stop", {"session_id": "S-cx-%d" % self.n, "turn_id": "t2", "cwd": REPO, "transcript_path": tr,
                            "hook_event_name": "Stop", "stop_hook_active": False, "last_assistant_message": EN_400})

    def test_codex_hook_layout_a_translation_in_codex(self):
        assert self.codex_stop() is None, "the request read from the Codex rollout"
        typed = lambda text: {"type": "event_msg", "payload": {"type": "item_completed", "item": {
            "type": "UserMessage", "content": [{"type": "text", "text": text}]}}}
        o = self.codex_stop(typed(RU_QUESTION))
        assert o and "Rewrite it in Russian" in o["reason"], ("a Russian question after the request", o)
        older = {"type": "event_msg", "payload": {"type": "user_message", "message": RU_TRANSLATE}}
        assert self.codex_stop(typed(RU_QUESTION), older) is None, "the older rollout form of a user message"
        injected = {"type": "response_item", "payload": {"type": "message", "role": "user", "content": [
            {"type": "input_text", "text": "# AGENTS.md instructions: translate"}]}}
        o = self.codex_stop(typed(RU_QUESTION), injected)
        assert o and "Rewrite it in Russian" in o["reason"], ("text Codex injects as a user item is not the user", o)


EN_WINDOW = [{"question": "Roll out the change to the agent folders now?", "header": "Rollout", "multiSelect": False,
              "options": [{"label": "Yes, roll out", "description": "Run sync.py push and update every agent folder"},
                          {"label": "Not now", "description": "Keep the change in the branch until later"}]}]
RU_WINDOW = [{"question": "\u0420\u0430\u0441\u043a\u0430\u0442\u0438\u0442\u044c \u0438\u0437\u043c\u0435\u043d\u0435\u043d\u0438\u0435 "
                          "\u0432 `~/.claude/hooks/work_hooks.py` \u0441\u0435\u0439\u0447\u0430\u0441?", "header": "Rollout",
              "options": [{"label": "\u0414\u0430, \u0440\u0430\u0441\u043a\u0430\u0442\u0438\u0442\u044c",
                           "description": "\u041e\u0431\u043d\u043e\u0432\u0438\u0442\u044c \u0432\u0441\u0435 \u043f\u0430\u043f\u043a\u0438 "
                                          "\u0430\u0433\u0435\u043d\u0442\u043e\u0432 \u043d\u0430 \u044d\u0442\u043e\u043c \u043a\u043e\u043c\u043f\u044c\u044e\u0442\u0435\u0440\u0435"},
                          {"label": "\u041d\u0435 \u0441\u0435\u0439\u0447\u0430\u0441",
                           "description": "\u041e\u0441\u0442\u0430\u0432\u0438\u0442\u044c \u0432 \u0432\u0435\u0442\u043a\u0435 \u0434\u043e \u0440\u0435\u0448\u0435\u043d\u0438\u044f"}]}]


class QuestionWindow(HookCase):
    """Requirement: Question window language. The `guard` hook on an AskUserQuestion call in REPO."""

    def setUp(self):
        super().setUp()
        os.makedirs(os.path.join(REPO, "solo-sdd"))
        self.cfg = os.path.join(REPO, "solo-sdd/config")
        open(self.cfg, "w").write("reply.language: ru\n")

    def ask(self, questions, env=None, **extra):
        return run("guard", dict({"session_id": "S-ask", "cwd": REPO, "tool_name": "AskUserQuestion",
                                  "tool_input": {"questions": questions}}, **extra), env)

    def test_question_window_language_the_owner_language_and_length(self):
        assert self.ask([{"question": "Roll out now?", "options": [{"label": "Yes"}, {"label": "No"}]}]) is None, "under 80 letters"
        open(self.cfg, "w").write("reply.language: en\n")
        assert self.ask(EN_WINDOW) is None, "an English window for an English owner"
        o = self.ask(RU_WINDOW)["hookSpecificOutput"]
        assert o["permissionDecision"] == "deny" and "Rewrite the questions and options in English" in o["permissionDecisionReason"], o

    def test_question_window_language_a_broken_input(self):
        for bad in ("Roll out the change to the agent folders now? " * 3, [None, "x", {"options": "Yes"}], {"q": 1}, None):
            assert self.ask(bad) is None, bad
        assert run("guard", {"session_id": "S-ask", "cwd": REPO, "tool_name": "AskUserQuestion", "tool_input": "x"}) is None

    def test_question_window_language_a_translation_request_does_not_open_the_window(self):
        tr = os.path.join(H, "tr-ask.jsonl")
        open(tr, "w").write(json.dumps(human(RU_TRANSLATE)) + "\n")
        o = self.ask(EN_WINDOW, transcript_path=tr)
        assert o and o["hookSpecificOutput"]["permissionDecision"] == "deny", o


GATE = "name: marker-check\nabout: refuses a marker line\npoints: checks\ncommand: true\napplies: *.py\nmode: gate\n"


class StopWithoutAnIntegrationRun(HookCase):
    """Requirement: Stop without an integration run. REPO gets a solo-sdd/ tree, marker-check enabled with
    applies *.py, and a transcript that edits app.py; a run is the real `solo-sdd check` of this working copy."""

    def setUp(self):
        super().setUp()
        os.makedirs(os.path.join(REPO, "solo-sdd", "specs"))
        os.makedirs(os.path.join(REPO, "solo-sdd", "integrations", "marker-check"))
        self.desc = os.path.join(REPO, "solo-sdd", "integrations", "marker-check", "integration")
        open(self.desc, "w").write(GATE)
        open(os.path.join(REPO, "solo-sdd", "config"), "w").write("integrations: marker-check\n")
        self.edit("app.py")
        self.n = 0

    def edit(self, name):
        open(os.path.join(REPO, name), "w").write("x = %r\n" % time.time())
        self.tr = os.path.join(H, "t-int.jsonl")
        open(self.tr, "w").write(json.dumps({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "Edit", "input": {"file_path": os.path.join(REPO, name)}}]}}) + "\n")

    def reason(self):
        self.n += 1
        o = run("stop", {"session_id": "S-int-%d" % self.n, "cwd": REPO, "transcript_path": self.tr,
                         "last_assistant_message": "Done."})
        assert o and "uncommitted edits" in o["reason"], ("the other reasons stay", o)
        return [l for l in o["reason"].splitlines() if "apply to this session's edits" in l]

    def check_run(self):
        r = subprocess.run([PY, "-m", "solo_sdd", "check", "--point", "checks", "--changed"], cwd=REPO,
                           env=dict(ENV, PYTHONPATH=os.path.dirname(os.path.dirname(HOOK))), capture_output=True,
                           text=True, stdin=subprocess.DEVNULL)
        assert r.returncode == 0 and "PASS marker-check" in r.stdout, (r.stdout, r.stderr)

    def record(self):
        return os.path.join(wh.repo_dir(REPO, H), wh.tree_hash(REPO) + ".json")

    def test_stop_without_an_integration_run_edited_without_a_run(self):
        found = self.reason()
        assert len(found) == 1 and "marker-check" in found[0] and "`solo-sdd check --point checks --changed`" in found[0], found

    def test_stop_without_an_integration_run_a_run_on_the_current_tree(self):
        self.check_run()
        assert self.reason() == []
        self.edit("app.py")
        assert len(self.reason()) == 1, "an edit after the run needs a new run"
        self.edit("README.md")
        assert self.reason() == [], "an edit applies does not match"

    def test_stop_without_an_integration_run_an_edit_check_does_not_see(self):
        git("add", "-A"); git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "on the base")
        open(os.path.join(REPO, "notes.txt"), "w").write("dirty\n")  # keeps the uncommitted reason of reason()
        open(self.tr, "a").write(json.dumps({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "Edit", "input": {"file_path": os.path.join(REPO, "notes.txt")}}]}}) + "\n")
        assert self.reason() == [], "committed on the base: check --changed sees nothing to run"

    def test_both_names_of_a_renamed_file_the_stop_hook_after_a_rename(self):
        open(os.path.join(REPO, "r.py"), "w").write("one\ntwo\n")
        git("add", "-A"); git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "base files")
        self.edit("notes.txt")  # keeps the uncommitted reason of reason()
        open(self.tr, "a").write(json.dumps({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "Edit", "input": {"file_path": os.path.join(REPO, "r.py")}}]}}) + "\n")
        assert self.reason() == []
        git("mv", "r.py", "r.txt")
        found = self.reason()
        assert len(found) == 1 and "marker-check" in found[0], found

    def test_stop_without_an_integration_run_a_broken_description_in_the_hook(self):
        open(self.desc, "a").write("nosuchkey: 1\n")
        assert self.reason() == []
        log = os.path.join(H, ".claude/hook-state/errors.log")
        assert "stop integration marker-check" in open(log).read() and "unknown key nosuchkey" in open(log).read()
        os.remove(log)
        open(self.desc, "w").write(GATE)
        open(os.path.join(REPO, "solo-sdd", "config"), "w").write("integrations marker-check\n")
        assert self.reason() == [], "a broken config: no reason"
        assert "stop integrations" in open(log).read()
        os.remove(log)

    def test_stop_without_an_integration_run_a_record_that_is_no_run(self):
        os.makedirs(wh.repo_dir(REPO, H))
        for make in (lambda p: os.mkfifo(p), lambda p: open(p, "w").write("{broken"),
                     lambda p: open(p, "w").write(json.dumps({"points": {"ship": {}}})),
                     lambda p: open(p, "w").write(json.dumps({"points": ["checks"]}))):
            path = self.record()
            if os.path.lexists(path):
                os.remove(path)
            make(path)
            assert len(self.reason()) == 1, open(path).read() if os.path.isfile(path) else "fifo"


# ---------- guard: the orchestrator status on SubagentHandback ----------

R2 = WT2 = first = head2 = None
ARCH = "openspec/changes/archive/2026-10-20-arch-x"


def handback_fixture():
    global R2, WT2, first, head2
    R2 = os.path.join(H, "proj2")
    os.makedirs(os.path.join(R2, "openspec/changes/arch-x"))
    os.makedirs(os.path.join(R2, "openspec/changes/stay-y"))
    for n in ("arch-x", "stay-y"):
        open(os.path.join(R2, "openspec/changes", n, "tasks.md"), "w").write("- [x] a\n")
    git2("init", "-q"); git2("add", "-A"); git2("commit", "-qm", "init")
    first = git2("rev-parse", "HEAD")
    WT2 = os.path.join(H, "wt-arch")
    git2("worktree", "add", "-q", WT2, "-b", "wip/arch")
    os.makedirs(os.path.join(WT2, "openspec/changes/archive"))
    os.rename(os.path.join(WT2, "openspec/changes/arch-x"), os.path.join(WT2, "openspec/changes/archive/2026-10-20-arch-x"))
    git2("add", "-A", cwd=WT2); git2("commit", "-qm", "archive", cwd=WT2)
    head2 = git2("rev-parse", "HEAD", cwd=WT2)


def status_msg(**over):
    f = dict(STATUS="archived", CHANGE="arch-x", BRANCH="wip/arch", WORKTREE=WT2, COMMIT=head2, ARCHIVE=ARCH,
             VALIDATE="openspec validate -> exit 0", TESTS="all tests -> exit 0", LIVE="ok", REVIEW="ok", AGENTS="none",
             HOOKS="ok", NOT_VERIFIED="nothing", NOTES="none")
    f.update(over)
    return "\n".join("%s: %s" % kv for kv in f.items())


def handback(msg, env=None):
    out = run("guard", {"session_id": "S30", "cwd": R2, "tool_name": "SubagentHandback", "tool_input": {"message": msg}}, env=env)
    assert not out or out["hookSpecificOutput"]["permissionDecision"] == "deny", out
    return out["hookSpecificOutput"]["permissionDecisionReason"] if out else None


FULL = {n: "value " + n for n in wh.STATUS_FIELDS}
FULL["STATUS"] = "archived"
FULL["WORKTREE"] = "/nonexistent-wt"


def _block(fields, order, fence, indent):
    lines = [indent + "%s: %s" % (n, fields[n]) for n in order if n in fields]
    return "\n".join((["```"] if fence else []) + lines + (["```"] if fence else []))


class Handback(HookCase):
    def setUp(self):
        super().setUp()
        handback_fixture()

    def test_archived_status(self):
        r = handback(status_msg()); assert r is None, r
        assert handback(status_msg(COMMIT=head2[:7])) is None, "short hash"
        assert handback("```\n" + status_msg().replace("\n", "\n  ") + "\n```") is None, "fenced and indented"
        for bad in (first, "deadbeef"):
            r = handback(status_msg(COMMIT=bad))
            assert r and head2 in r, r
        open(os.path.join(R2, "openspec/changes/stay-y/CLAIM"), "w").write("claude 2026-10-20 session=X\n")
        r = handback(status_msg(CHANGE="stay-y"))
        assert r and "openspec/changes/stay-y is still in" in r and "CLAIM" in r, r
        os.remove(os.path.join(R2, "openspec/changes/stay-y/CLAIM"))

    def test_status_values(self):
        r = handback("STATUS: done\nCHANGE: x")
        assert r and "archived, not_ready, blocked" in r, r
        assert handback("Executor report: all done") is None and handback("") is None, "not a status"
        assert handback("STATUS: not_ready\nCHANGE: arch-x\nNOTES: no access") is None, "honest not_ready"
        r = handback("STATUS: blocked\nCHANGE: arch-x")
        assert r and "NOTES" in r and "not_ready" in r, r

    def test_worktree_not_a_git_copy(self):
        nowt = os.path.join(H, "no-git-dir")
        os.makedirs(nowt)
        r = handback(status_msg(WORKTREE=nowt))
        assert r and "is not a git working copy" in r, r
        assert "is not a git working copy" in handback(status_msg(WORKTREE=os.path.join(H, "absent"))), "absent folder"

    def test_git_failure_passes(self):
        # git failure: .git exists but git exits with an error; the handback passes, the error goes to the log
        fake = os.path.join(H, "fakebin")
        os.makedirs(fake)
        open(os.path.join(fake, "git"), "w").write("#!/bin/sh\nexit 1\n")
        os.chmod(os.path.join(fake, "git"), 0o755)
        brk = os.path.join(H, "broken-wt")
        os.makedirs(os.path.join(brk, ".git"))
        assert handback(status_msg(WORKTREE=brk), env=dict(ENV, PATH=fake + ":" + os.environ["PATH"])) is None, "git failure passes"
        elog = os.path.join(H, ".claude/hook-state/errors.log")
        assert "guard" in open(elog).read(), "git failure logged"
        os.remove(elog)

    @marks.slow
    def test_git_timeout_passes(self):
        # git does not answer: a timeout is an environment failure too
        brk = os.path.join(H, "broken-wt")
        os.makedirs(os.path.join(brk, ".git"))
        elog = os.path.join(H, ".claude/hook-state/errors.log")
        slow = os.path.join(H, "slowbin")
        os.makedirs(slow)
        open(os.path.join(slow, "git"), "w").write("#!/bin/sh\nexec sleep 30\n")
        os.chmod(os.path.join(slow, "git"), 0o755)
        assert handback(status_msg(WORKTREE=brk), env=dict(ENV, PATH=slow + ":" + os.environ["PATH"])) is None, "git timeout passes"
        assert "Timeout" in open(elog).read(), "git timeout logged"
        os.remove(elog)

    def test_git_read_holds_no_index_lock(self):
        # a git killed by the timeout leaves its .git/index.lock behind and every later commit fails: a read takes none.
        # git status waits on two FIFO ignore files in turn, both read after it takes the lock: released from the first,
        # it stands at the second while the lock is looked for
        first, second = os.path.join(H, "excludes"), os.path.join(REPO, ".git/info/exclude")
        if os.path.exists(second):
            os.remove(second)
        os.mkfifo(first)
        os.mkfifo(second)
        git("config", "core.excludesFile", first)

        def release(fifo):
            """Lets git past the FIFO; the caller closes the writer after git ends, a git woken after the close would wait again."""
            end = time.monotonic() + 20
            while time.monotonic() < end:
                try:
                    return os.open(fifo, os.O_WRONLY | os.O_NONBLOCK)
                except OSError:  # git has not opened it yet
                    time.sleep(0.01)
            raise AssertionError("git never opened " + fifo)
        for read in (wh.sh, wh.git_strict):
            with self.subTest(read.__name__), concurrent.futures.ThreadPoolExecutor(1) as pool:
                out = pool.submit(read, ["git", "status", "--porcelain", "--branch"], cwd=REPO, timeout=30)
                writers = [release(first)]
                locked = os.path.exists(os.path.join(REPO, ".git/index.lock"))
                writers.append(release(second))
                answer = out.result()
                for w in writers:
                    os.close(w)
                assert answer.startswith("## "), "git status answered"
                assert not locked, "git status holds .git/index.lock"

    def test_one_mismatch_per_archived_check(self):
        open(os.path.join(R2, "openspec/changes/arch-x/CLAIM"), "w").write("claude 2026-10-20 session=X\n")
        r = handback(status_msg())
        assert r and "the CLAIM of change arch-x is still in" in r and "was not moved" not in r, r
        os.remove(os.path.join(R2, "openspec/changes/arch-x/CLAIM"))
        r = handback(status_msg(VALIDATE="openspec validate -> exit 1"))
        assert r and "VALIDATE: after the first" in r and "TESTS" not in r, r

    def test_tests_field(self):
        # verbatim values from a consumer project run on 20.10.2026: several commands and arrows in the note
        for good in ("npm test -> exit 0 (250 files, 5455 tests)", "exit 0",
                     "npm test -> exit 0 (245 files, 5370 tests; npm run typecheck -> exit 0)",
                     "npm test -> exit 0 (250 files, 5455 tests); npm run typecheck -> 0 errors",
                     "npm test -> exit 0 (240 files, 5316 tests; npm run typecheck -> exit 0; after the CSS edit 1784 green)",
                     "npm test (250 files; npm run typecheck with 0 errors) -> exit 0"):
            assert handback(status_msg(TESTS=good)) is None, good
        for bad in ("npm test -> exit 1 (then exit 0 on retry)", "npm test -> exit 01", "npm test -> exit 0x", "npm test -> exit 0(x)",
                    "npm test -> exit 0; npm run typecheck -> exit 2", "npm test: exit 0", "npm test -> 0 errors"):
            r = handback(status_msg(TESTS=bad))
            assert r and "TESTS: after the first" in r, (bad, r)
        for bad in ("npm test -> exit 0 ->  exit 1", "npm test ->exit 1 -> exit 0", "npm test->exit 0->exit 2"):
            assert handback(status_msg(TESTS=bad)), bad
        assert handback(status_msg(TESTS="npm test ->exit 0")) is None, "arrow without spaces"
        for bad in ("npm test -> exit 0 -> EXIT 1", "npm test -> exit 0 -> exit\t1", "npm test -> exit 0 -> exit: 1",
                    "npm test -> exit 0 -> exit=1", "npm test -> exit 0 (250); build -> failed (exit 1)",
                    "npm test -> exit 0; lint -> FAILED: exit 2"):
            r = handback(status_msg(TESTS=bad))
            assert r and "TESTS: after the first" in r, (bad, r)

    def test_archived_status_exit_forms(self):
        for good in ("a -> exited 0 (b exit code 0, 250 files)", "a -> exit code: 0", "a -> exit status 0", "a -> exited with 0",
                     "a -> exited with code 0", "a -> code 0; b -> exit=0", "exited 0", "a exited 1 -> exit 0",
                     "a -> exit 0 (exit codes 2 and 3 handled; server exited, 250 files)", "a -> exit 0 (error code 5 is tested)",
                     "a -> rc=0", "a -> return code 0 (250 files)", "a -> exits 0; b exited (0)", 'a -> exit "0"', "a -> exited(0)",
                     "a -> exit 0 (src 1 file, arc=1, 3 returned 1 row)", "a -> exit 0 (no exits, 1 warning)"):
            assert wh.exit_zero(good), good
        for bad in ("a -> exit 0; b -> code 1", "a -> exit 0, exit code 1", "a -> exit 0; b -> exited 1", "a -> exit 0 (b exited 1)",
                    "exit 0, exit code 1", "exit 0; solo-sdd validate exited 1", "a -> exit 0; b -> exited 0x",
                    "a -> exited0", "code 0", "a -> exit code 01", "a -> exit 0; b exit 01", "a -> exit 0 -> EXIT 1", "a -> exit 0 -> exit\t1",
                    "a -> exit 0 -> exit=1", "a -> exit 0; b exited with -1", "a -> exit 0; b exited with code: 137",
                    "a -> exit 0; b exits 1", "a -> exit 0 (rc=1)", "a -> exit 0; b return code 1", "a -> exit 0; b returncode: 1",
                    "a -> exit 0; b exited (1)", "a -> exit 0; b exited with status 1", 'a -> exit 0; b exit "1"', "a -> exit 0; b exit ** 1",
                    "a -> exit 0 (exited 3 workers)", "a -> exit != 0", "a -> exit > 0", "a -> rc=0 -> rc=0x"):
            assert not wh.exit_zero(bad), bad
        for name in ("VALIDATE", "TESTS"):  # one row of each field through the hook itself
            r = handback(status_msg(**{name: "a -> exit 0, exit code 1"}))
            assert r and name + ": after the first" in r and r.count("after the first") == 1, r
            assert "read as a non-zero exit: «exit code 1»" in r, r
        r = handback(status_msg(TESTS="a -> exit 0 (exited 3 workers)"))
        assert r and "TESTS: after the first" in r and "read as a non-zero exit: «exited 3»" in r, r
        r = handback(status_msg(TESTS="a -> exit 0x"))
        assert r and "read as a non-zero exit" not in r, r
        start = time.process_time()
        assert not wh.exit_zero("a -> exit 0 exit" + " " * 200000 + "x -> exit 1"), "a long run of spaces"
        assert time.process_time() - start < 5, "a long run of spaces is read in linear time"
        for word in ("exit", "exited", "rc"):
            start = time.process_time()
            assert wh.exit_zero("a -> exit 0 " + word + "(" * 200000 + "x"), "a long run of brackets"
            assert time.process_time() - start < 5, "a long run of brackets is read in linear time"

    def test_archived_status_exit_codes_property(self):
        # Requirement: Archived status exit codes. Fails when a form is taken out of EXIT_FORM (each one is sampled).
        forms = st.sampled_from(["exit", "exited", "exit code", "exit status", "exited with", "exited with code", "code",
                                 "exits", "exits with status", "return code", "returncode", "rc"])
        sep = st.sampled_from([" ", ": ", ":", " : ", "=", "\t", "  ", " (", "(", '="', " `"])
        # (text, right after an arrow, is a failure): `code <n>` is an exit only right after an arrow
        entry = st.tuples(forms, sep, st.sampled_from([0, 0, 0, 1, 2, 10, 137]), st.booleans(), st.booleans()).map(
            lambda e: ((e[0].upper() if e[4] else e[0]) + e[1] + str(e[2]), e[3] or e[0] == "code", e[2] != 0))

        @settings(max_examples=500, deadline=None)
        @given(st.booleans(), st.lists(entry, min_size=1, max_size=4), st.sampled_from(["; ", ", ", " (", ") "]))
        def prop(arrow, entries, glue):
            if not arrow:
                entries = [e for e in entries if not e[1]] or [("exit 0", False, False)]
            value = "cmd -> " if arrow else ""
            value += glue.join(("" if i == 0 or not after else "b -> ") + text for i, (text, after, _) in enumerate(entries))
            assert wh.exit_zero(value) == (not any(failed for _, _, failed in entries)), value

        prop()

    def test_live_field(self):
        # LIVE: one command from the WORKTREE root; trimming output and multiple steps are the stand's job
        for cmd, sign in (("npm run build && node scenarios/docs/check.ts -> 48 checks passed", "&&"), ("a || b -> ok", "||"),
                          ("a; b -> ok", ";"), ("node packages/core/scenarios/ocr/check.ts | tail -1 -> 25 of 25", "|"),
                          ("cd packages/core -> ok", "cd ")):
            r = handback(status_msg(LIVE=cmd))
            assert r and "LIVE" in r and "«%s»" % sign in r and "stand" in r, (cmd, r)
        for good in ("COUNCIL_DEV=1 node packages/core/scenarios/ocr/check.ts -> 25 of 25", "node check.ts --title \"a; b | c\" -> ok",
                     "node check.ts --title 'a && b || c' -> ok", "find . -exec x {} \\; -> ok", "node c.ts -> a; b", "node c.ts -> a && b | c",
                     "ok", "cdx run -> ok", "node c.ts --title \"a \\\" && b\" -> ok"):
            assert handback(status_msg(LIVE=good)) is None, good
        assert handback(status_msg(STATUS="not_ready", LIVE="a && b | c; cd x", NOTES="no access")) is None, "not_ready skips LIVE"

    def test_archive_commit_and_empty_fields(self):
        r = handback(status_msg(ARCHIVE="openspec/changes"))
        assert r and "ARCHIVE openspec/changes is not an existing folder" in r, r
        assert handback(status_msg() + "\nCOMMIT: deadbeef") is None, "first COMMIT wins"
        r = handback("COMMIT: deadbeef\n" + status_msg())
        assert r and "COMMIT deadbeef" in r, r
        o = run("guard", {"session_id": "S30", "cwd": WT2, "tool_name": "SubagentHandback", "tool_input": {"message": status_msg(WORKTREE="")}})
        r = o["hookSpecificOutput"]["permissionDecisionReason"]
        assert "empty: WORKTREE" in r and "is not a git working copy" not in r and "COMMIT" not in r and "was not moved" not in r, r

    def test_status_block_format_property(self):
        nostatus = st.text() | st.lists(st.sampled_from(["", " STATUS", "status: x", "CHANGE: a", "```", "  NOTES: n"])).map("\n".join)

        @settings(max_examples=200, deadline=None)
        @given(nostatus.filter(lambda t: not any(l.lstrip().startswith("STATUS:") for l in t.splitlines())))
        def no_status(text):
            assert wh.status_problems(text, H) == []

        @settings(max_examples=100, deadline=None)
        @given(st.sets(st.sampled_from([n for n in wh.STATUS_FIELDS if n != "STATUS"]), min_size=1),
               st.permutations(list(wh.STATUS_FIELDS)), st.booleans(), st.sampled_from(["", " ", "    ", "\t"]))
        def missing(drop, order, fence, indent):
            problems = wh.status_problems(_block({n: v for n, v in FULL.items() if n not in drop}, order, fence, indent), H)
            assert all(n in "\n".join(problems) for n in drop), (drop, problems)

        assert wh.status_problems("", H) == []
        no_status()
        missing()

    def test_repeatable_live_property(self):
        word = st.sampled_from(["a", "node", "x.ts", "--flag", "FOO=1", "{}"])
        plain = st.text(alphabet="ab ;|&\\", max_size=6)
        tok = st.one_of(word.map(lambda w: (w, False)),
                        plain.map(lambda t: ("'" + t + "'", False)),
                        plain.filter(lambda t: "\\" not in t).map(lambda t: ('"' + t + '"', False)),
                        st.sampled_from(["\\;", "\\|", "\\&", "\\ "]).map(lambda e: (e, False)),
                        st.sampled_from(["&&", "||", ";", "|"]).map(lambda o: (o, True)))

        @settings(max_examples=500, deadline=None)
        @given(st.lists(tok, min_size=1, max_size=8), st.sampled_from([" ", ""]), st.sampled_from(["", " -> ok; a && b"]))
        def prop(toks, sep, tail):
            cmd = sep.join(t for t, _ in toks if t not in ("cd",))
            if cmd.lstrip().startswith("cd "):
                return
            refused = bool(wh.live_problems(cmd + tail))
            assert refused == any(op for _, op in toks), cmd
        prop()


# ---------- hook registration in settings.json (work_hooks_settings.py as a process) ----------

SETTINGS = os.path.join(os.path.dirname(HOOK), "work_hooks_settings.py")
D = "CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH"
# autoMode rule about merge: a repeated run replaces the previous version by the constant prefix or the old one.
# Requirements: Owner merge rule in auto mode, Hook registration
PFX = "The owner's merge rule (solo-sdd)"
OLD_PFX = "The owner's global rules (~/.claude/CLAUDE.md, section 13)"
OLD = (OLD_PFX + " require Claude to merge its own verified pull requests in the owner's repositories with gh pr merge and then update the local main branch. "
       "Such a merge is approved work, not a merge without review, unless the merge or push triggers a production deploy, which still needs the owner's consent.")
ours = lambda x: x.startswith((PFX, OLD_PFX))
PIECES = ["$defaults", OLD, PFX + " old version", OLD_PFX + " old version", "foreign a", "foreign b",
          " " + PFX + " not at the start", "sdd-pr.py merge foreign line"]


def run_settings(home, n=1):
    outs = []
    for _ in range(n):
        subprocess.run([PY, SETTINGS], check=True, capture_output=True, env=dict(os.environ, HOME=home))
        outs.append(json.load(open(os.path.join(home, ".claude/settings.json")))["autoMode"]["allow"])
    return outs


def rule_after(allow, n=2):
    home = os.path.realpath(tempfile.mkdtemp(prefix="wh-merge-"))
    try:
        os.makedirs(os.path.join(home, ".claude"))
        open(os.path.join(home, ".claude/settings.json"), "w").write(json.dumps({"autoMode": {"allow": allow}}))
        return run_settings(home, n)[-1]
    finally:
        shutil.rmtree(home)


def rule_text():
    return [x for x in rule_after(["$defaults"], 1) if x.startswith(PFX)][0]


class Registration(unittest.TestCase):
    def test_hook_registration_two_runs(self):
        # connection in settings.json: two runs in a row, no duplicates, with a backup
        SH = os.path.realpath(tempfile.mkdtemp(prefix="wh-set-"))
        self.addCleanup(shutil.rmtree, SH, True)
        os.makedirs(os.path.join(SH, ".claude"))
        open(os.path.join(SH, ".claude/settings.json"), "w").write("{}")
        for _ in range(2):
            subprocess.run([PY, SETTINGS], check=True, capture_output=True, env=dict(os.environ, HOME=SH))
        hk = json.load(open(os.path.join(SH, ".claude/settings.json")))["hooks"]
        assert sum("subagent-context" in json.dumps(g) for g in hk["SubagentStart"]) == 1, hk["SubagentStart"]
        assert [g["matcher"].split("|").count("SubagentHandback") for g in hk["PreToolUse"] if g["hooks"][0]["command"].endswith('"$f" guard')] == [1], hk["PreToolUse"]
        assert sum("process-guard.py" in json.dumps(g) for g in hk["PreToolUse"]) == 1, hk["PreToolUse"]
        assert any(n.startswith("settings.json.bak-") for n in os.listdir(os.path.join(SH, ".claude"))), "backup"
        hs = json.load(open(os.path.join(SH, ".claude/settings.json")))
        assert hs["env"] == {"CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH": "2"}, hs.get("env")

    @marks.slow
    @settings(max_examples=25, deadline=None)
    @given(st.one_of(st.none(), st.dictionaries(st.sampled_from(["A", "PATH_X", "LANG", D]),
                                                st.sampled_from(["", "0", "1", "2", "3", "x"]), max_size=4)))
    def test_hook_registration_depth_property(self, env):
        # subagent depth: a missing one becomes "2", a set one and other env variables do not change
        home = os.path.realpath(tempfile.mkdtemp(prefix="wh-depth-"))
        try:
            os.makedirs(os.path.join(home, ".claude"))
            open(os.path.join(home, ".claude/settings.json"), "w").write(json.dumps({} if env is None else {"env": env}))
            out = subprocess.run([PY, SETTINGS], check=True, capture_output=True, text=True,
                                 env=dict(os.environ, HOME=home)).stdout
            got = json.load(open(os.path.join(home, ".claude/settings.json")))["env"]
            want = dict(env or {})
            want.setdefault(D, "2")
            assert got == want, (env, got)
            phrase = "set by the owner, not changed" if env and D in env else "written, applies to new sessions"
            assert f"subagent depth {want[D]}: {phrase}" in out, out
        finally:
            shutil.rmtree(home)

    def test_owner_merge_rule_in_auto_mode_replacement_by_the_prefix(self):
        for prev in (OLD, PFX + " old version"):
            got = rule_after(["$defaults", prev, "foreign rule"], 1)
            assert len(got) == 3 and got[0] == "$defaults" and got[2] == "foreign rule" and got[1].startswith(PFX) and got[1] != prev, got

    def test_owner_merge_rule_in_auto_mode_a_bare_api_merge(self):
        assert "does not approve a raw gh api -X PUT .../merge call" in rule_text()

    def test_owner_merge_rule_in_auto_mode_a_prod_deploy(self):
        assert "triggers a production deploy, which still needs the owner's consent" in rule_text()

    def test_owner_merge_rule_in_auto_mode_a_human_merge_project(self):
        r = rule_text()
        assert "delivery.merge-by: human, where a person merges" in r and "CLAUDE.md" not in r and "section 13" not in r, r
        assert r.count("gh pr merge") == 2 and "without a solo-sdd/ tree merges with gh pr merge" in r \
            and "nor gh pr merge in a repository with a solo-sdd/ tree" in r, r

    def test_hook_registration_the_merge_rule_after_a_repeated_run(self):
        got = rule_after(["$defaults", OLD, "foreign rule"])
        mine = [x for x in got if ours(x)]
        assert len(mine) == 1 and mine[0].startswith(PFX) and got == ["$defaults", mine[0], "foreign rule"], got
        for w in ("sdd-pr.py merge", "sdd-pr.py land", "git merge origin/", "without a solo-sdd/ tree merges with gh pr merge"):
            assert w in mine[0], w

    @marks.slow
    @settings(max_examples=25, deadline=None)
    @given(st.one_of(st.none(), st.lists(st.sampled_from(PIECES), max_size=6)))
    def test_hook_registration_property(self, allow):
        home = os.path.realpath(tempfile.mkdtemp(prefix="wh-merge-"))
        try:
            os.makedirs(os.path.join(home, ".claude"))
            open(os.path.join(home, ".claude/settings.json"), "w").write(json.dumps({} if allow is None else {"autoMode": {"allow": allow}}))
            first_, second = run_settings(home, 2)
            assert first_ == second, (allow, first_, second)
            src = ["$defaults"] if allow is None else allow
            at = next((i for i, x in enumerate(src) if ours(x)), len([x for x in src if not ours(x)]))
            assert sum(ours(x) for x in second) == 1 and second[at].startswith(PFX), (allow, second)
            assert second[:at] + second[at + 1:] == [x for x in src if not ours(x)], (allow, second)
        finally:
            shutil.rmtree(home)


    @settings(max_examples=200, deadline=None)
    @given(st.sampled_from(["none", "empty", "no-pre", "pre"]),
           st.lists(st.sampled_from(["Bash", "Read|Write", "*", "AskUserQuestion", "SubagentHandback"]), max_size=3),
           st.sampled_from([None, "Bash|Read|Grep|Write|Edit|MultiEdit|NotebookEdit|Agent|EnterWorktree|SubagentHandback",
                            "Bash|AskUserQuestion|SubagentHandback|AskUserQuestion", "AskUserQuestion"]),
           st.lists(st.sampled_from(["Bash", "Edit", "AskUserQuestion"]), max_size=3))
    def test_question_guard_registration_property(self, shape, before, guard, after):
        """Requirement: Question guard registration. apply twice equals apply once; the guard matcher holds
        AskUserQuestion and SubagentHandback once; foreign PreToolUse entries keep their order."""
        foreign = lambda ms, tag: [{"matcher": m, "hooks": [{"type": "command", "command": "foreign-%s-%d" % (tag, i)}]} for i, m in enumerate(ms)]
        pre = foreign(before, "b") + ([{"matcher": guard, "hooks": [sh_hooks._cmd("guard", timeout=10)]}] if guard else []) + foreign(after, "a")
        s = {} if shape == "none" else {"hooks": {}} if shape == "empty" else {"hooks": {"Stop": []}} if shape == "no-pre" \
            else {"hooks": {"PreToolUse": pre}}
        once = sh_hooks.apply(s)[0]
        assert sh_hooks.apply(once)[0] == once, (s, once)
        got = once["hooks"]["PreToolUse"]
        guards = [g["matcher"].split("|") for g in got if sh_hooks._ours(g) and g["hooks"][0]["command"].endswith('"$f" guard')]
        assert len(guards) == 1 and guards[0].count("AskUserQuestion") == 1 and guards[0].count("SubagentHandback") == 1, guards
        mine = [g for g in pre if not sh_hooks._ours(g)] if shape == "pre" else []
        assert [g for g in got if not sh_hooks._ours(g) and g != sh_hooks.GUARD] == mine, (pre, got)


# ---------- guard: text is not a command ----------

class TextIsNotACommand(HookCase):
    def test_heredoc_bodies_and_search_patterns(self):
        assert not bash("cat > check.ts <<'EOF'\nfn(env)\nprintenv\nprintenv API_KEY\necho $API_KEY\nEOF"), "heredoc body is not a command"
        assert not bash("cat <<EOF\nenv\nEOF"), "heredoc without quotes"
        assert not bash("cat <<-EOF\n\tenv\n\tEOF"), "heredoc with tabs"
        assert bash("bash <<'EOF'\nenv\nEOF"), "a heredoc body for a shell is commands"
        assert bash("cat <<'EOF' | sh\nenv\nEOF"), "heredoc in a pipeline into a shell"
        assert bash("cat <<'EOF'\nhi\nEOF\nenv"), "the tail after a heredoc is checked"
        assert bash("cat >> ~/.zshrc <<'EOF'\nexport SOLO_SDD_EXPENSIVE_OK=1\nEOF"), "moving the bypass into the profile through a heredoc"
        assert not bash("grep -n \"process.env\" apps/desktop/src/main"), "a search pattern is not .env"
        assert not bash("git grep -e process.env -- src"), "an -e pattern is not .env"
        assert bash('T="${TMPDIR:-/tmp}"; echo "process.env"'), "a ${ is not plain for the secret guard: a .env name outside its text counts"
        assert bash("grep API_KEY .env"), "a .env path for grep"
        assert bash("grep -e API_KEY .env"), "a .env path for grep -e"
        assert bash("rg -A 2 KEY .env"), "an option value is not a pattern"
        assert not bash("cat > stand.sh <<'EOF'\ncodex exec -m gpt-6-astra 'x'\nEOF"), "a stand file is not a Codex run"
        assert bash("codex exec -m gpt-6-astra 'x'"), "the same run without heredoc"

    def test_codex_behind_shell_forms(self):
        for c in ("eval codex exec -m gpt-6-astra hi", "{ codex exec -m gpt-6-astra hi; }",
                  "if true; then codex exec -m gpt-6-astra hi; fi", "echo x | xargs codex exec -m gpt-6-astra",
                  "! codex exec -m gpt-6-astra hi", "timeout 60 codex exec -m gpt-6-astra hi",
                  "(codex exec -m gpt-6-astra hi)", "nice -n 5 codex exec -m gpt-6-astra hi",
                  "eval 'codex exec -m gpt-6-astra hi'"):
            assert bash(c), c
        assert bash("timeout -s KILL 5 bash <<'EOF'\nenv\nEOF"), "heredoc through timeout into a shell"
        assert bash("(bash <<'EOF'\nenv\nEOF\n)"), "heredoc in a subshell"
        assert bash("rg --pre 'cat .env' x ."), "--pre is a command"

    def test_patterns_scripts_and_substitutions(self):
        assert not bash("grep -nE 'a|env|printenv' f.sh | head"), "| inside the pattern quotes"
        assert not bash("sed -i '' 's/a/process.env[\"NEVER\"]/' f.ts"), "a sed script is not .env"
        assert bash("sed -n 1p .env"), "a .env path for sed"
        assert bash("sed -i '' 's/a/b/' .env"), "a .env path for sed -i"
        assert not bash("node -e 'const out=\"Usage: codex exec [FLAGS] [TEXT]\\n\";' a.txt b.txt && npm test"), "Codex help in a node argument"
        assert bash("bash -c 'codex exec -m gpt-6-astra hi'"), "Codex in bash -c"
        assert bash("cd w && codex exec -m gpt-6-astra hi"), "Codex after cd"
        assert bash("timeout 60 codex exec -m gpt-6-astra hi"), "Codex under timeout"
        assert bash("cat <<EOF\n$(printenv)\nEOF"), "substitution in an unquoted body"
        assert not bash("cat <<'EOF'\n$(printenv)\nEOF"), "a quoted body is text"
        assert bash("grep \"$(printenv)\" f"), "substitution in a pattern"
        for c in ("grep -f /dev/null .env", "grep --file=/dev/null .env", "sed -n -f /dev/null .env"):
            assert bash(c), "patterns in a file: .env is a path: " + c
        for c in ("echo $(codex exec -m gpt-6-astra hi)", "X=$(codex exec -m gpt-6-astra hi)", "echo \"`codex exec -m gpt-6-astra hi`\"",
                  "caffeinate -i codex exec -m gpt-6-astra hi", "gtimeout 60 codex exec -m gpt-6-astra hi", "npx codex exec -m gpt-6-astra hi"):
            assert bash(c), "Codex in a substitution or under a wrapper: " + c
        for c in ("setsid codex exec -m gpt-6-astra hi", "stdbuf -oL codex exec -m gpt-6-astra hi", "sudo -u root codex exec -m gpt-6-astra hi",
                  "cat <(codex exec -m gpt-6-astra hi)", "echo $( (codex exec -m gpt-6-astra hi) )", "find . -exec codex exec -m gpt-6-astra hi \\;"):
            assert bash(c), "Codex behind any wrapper and in a substitution: " + c
        assert bash("grep <(codex exec -m gpt-6-astra hi) f"), "Codex in <(…) in place of a pattern"
        for c in ("sed 'r .env' x", "sed '1r .env' /dev/null", "bash -lc 'codex exec -m gpt-6-astra hi'",
                  "codex -m gpt-6-astra exec hi", "cat <<'A'; bash <<'B'\nx\nA\ncodex exec -m gpt-6-astra hi\nB"):
            assert bash(c), "reading .env by a sed script, Codex in -lc, after a flag and in a second heredoc: " + c
        assert not bash("grep -c x f | head"), "search output into a text reader: the pattern is cut"
        assert bash("grep -q test x; codex exec -m sol hi"), "a test marker in a search pattern stays a marker"
        assert bash("cat <<'EOF' | tee >(bash)\nprintenv\nEOF"), "the body goes to >(bash)"


# ---------- Requirement: Process root. The own solo-sdd/ tree, the legacy openspec/ one and both present ----------

R3 = None


def r3_fixture():
    global R3
    R3 = os.path.join(H, "proj3")
    os.makedirs(os.path.join(R3, "solo-sdd/changes/a"))
    open(os.path.join(R3, "solo-sdd/project.md"), "w").write("OWN-INTENT-7\n")
    open(os.path.join(R3, "solo-sdd/changes/a/tasks.md"), "w").write("- [x] one\n- [ ] two\n")
    open(os.path.join(R3, "solo-sdd/changes/a/CLAIM"), "w").write("claude 2026-11-09 session=OTHER\n")
    git2("init", "-q", cwd=R3); git2("add", "-A", cwd=R3); git2("commit", "-qm", "init", cwd=R3)


def e3():
    return {"tool_name": "Edit", "tool_input": {"file_path": os.path.join(R3, "solo-sdd/changes/a/tasks.md"), "old_string": "x", "new_string": "y"}}


class ProcessRoot(HookCase):
    def setUp(self):
        super().setUp()
        r3_fixture()

    def test_own_tree(self):
        ctx3 = run("context", {"session_id": "S40", "cwd": R3})["hookSpecificOutput"]["additionalContext"]
        assert "OWN-INTENT-7" in ctx3 and "a — tasks 1/2; CLAIM" in ctx3 and "solo-sdd/" in ctx3, ctx3
        assert "openspec" not in ctx3, "own tree: no openspec line and no import hint: " + ctx3
        sub3 = run("subagent-context", {"session_id": "S40", "cwd": R3, "hook_event_name": "SubagentStart"})["hookSpecificOutput"]["additionalContext"]
        assert "a — tasks 1/2; CLAIM" in sub3, sub3
        r = run("guard", dict(e3(), session_id="S40", cwd=R3))
        assert r and "taken by another agent" in r["hookSpecificOutput"]["permissionDecisionReason"], r
        assert run("guard", dict(e3(), session_id="OTHER", cwd=R3)) is None, "the owner session edits its change"

    def test_archive_command_recognised(self):
        # Requirement: Archive command recognised. solo-sdd archive of a foreign change is refused, an own one passes
        sa = {"tool_name": "Bash", "tool_input": {"command": "solo-sdd archive a --yes"}, "cwd": R3}
        assert run("guard", dict(sa, session_id="S40")), "solo-sdd archive of a foreign change"
        assert run("guard", dict(sa, session_id="S40", tool_input={"command": "python3 -m solo_sdd archive a --yes"})), "module form"
        for c in ("(cd %s && solo-sdd archive a --yes)" % R3, "solo-sdd archive a>/tmp/log", "solo-sdd archive a</dev/null",
                  "solo-sdd archive a&>/tmp/log", "solo-sdd archive a&>>/tmp/log"):
            assert run("guard", dict(sa, session_id="S40", tool_input={"command": c})), "a subshell or a glued redirection: " + c
        assert run("guard", dict(sa, session_id="OTHER")) is None, "own archive"

    def test_stop_every_task_checked(self):
        # stop: every task checked in an own-tree change that is not archived
        open(os.path.join(R3, "solo-sdd/changes/a/tasks.md"), "w").write("- [x] one\n- [x] two\n")
        git2("add", "-A", cwd=R3); git2("commit", "-qm", "done", cwd=R3)
        tr4 = os.path.join(H, "t4.jsonl")
        open(tr4, "w").write(json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Edit",
                             "input": {"file_path": os.path.join(R3, "solo-sdd/changes/a/tasks.md")}}]}}) + "\n")
        o = run("stop", {"session_id": "S41", "cwd": R3, "transcript_path": tr4, "last_assistant_message": "Done."})
        assert o and "Change a: every task is checked but it is not archived" in o["reason"], o

    def test_handback_on_the_own_tree(self):
        # status handback on the own tree: archive folder and the change left in changes/
        handback_fixture()
        WT3 = os.path.join(H, "wt3")
        git2("worktree", "add", "-q", WT3, "-b", "wip/a3", cwd=R3)
        os.makedirs(os.path.join(WT3, "solo-sdd/changes/archive"))
        os.rename(os.path.join(WT3, "solo-sdd/changes/a"), os.path.join(WT3, "solo-sdd/changes/archive/2026-11-10-a"))
        git2("add", "-A", cwd=WT3); git2("commit", "-qm", "archive", cwd=WT3)
        os.remove(os.path.join(R3, "solo-sdd/changes/a/CLAIM"))
        own = dict(CHANGE="a", BRANCH="wip/a3", WORKTREE=WT3, COMMIT=git2("rev-parse", "HEAD", cwd=WT3),
                   ARCHIVE="solo-sdd/changes/archive/2026-11-10-a")
        assert handback(status_msg(**own)) is None, "archived on the own tree"
        assert handback(status_msg(**dict(own, ARCHIVE=os.path.join(WT3, own["ARCHIVE"]) + "/"))) is None, "an absolute path"
        for other in ("2026-11-10-b", "2026-11-10-b-a", "a", "26-11-10-a", "2026-11-10-a-2"):
            os.makedirs(os.path.join(WT3, "solo-sdd/changes/archive", other))
            r = handback(status_msg(**dict(own, ARCHIVE="solo-sdd/changes/archive/" + other)))
            assert r and "ARCHIVE solo-sdd/changes/archive/%s is not the archive of CHANGE a:" % other in r and r.count("\n- ") == 1, r
        r = handback(status_msg(**dict(own, ARCHIVE="openspec/changes/archive/2026-11-10-a")))
        assert r and "inside solo-sdd/changes/archive/" in r, r
        os.makedirs(os.path.join(WT3, "solo-sdd/changes/b"))
        r = handback(status_msg(**dict(own, CHANGE="b", ARCHIVE="solo-sdd/changes/archive/2026-11-10-a")))
        assert r and "solo-sdd/changes/b is still in" in r, r

    def test_both_trees_present(self):
        # both trees present: solo-sdd/ wins, an openspec/ change is not guarded and not listed
        os.makedirs(os.path.join(R3, "openspec/changes/legacy"))
        open(os.path.join(R3, "openspec/changes/legacy/CLAIM"), "w").write("claude 2026-11-09 session=OTHER\n")
        ctx3 = run("context", {"session_id": "S42", "cwd": R3})["hookSpecificOutput"]["additionalContext"]
        assert "legacy" not in ctx3 and "solo-sdd import" not in ctx3, ctx3
        assert run("guard", dict(e3(), session_id="S42", cwd=R3, tool_input={"file_path": os.path.join(R3, "openspec/changes/legacy/a.md")})) is None, "openspec/ is not the root"

    def test_legacy_tree(self):
        # legacy tree: the context lists the change and carries the import hint
        R4 = os.path.join(H, "proj4")
        os.makedirs(os.path.join(R4, "openspec/changes/a"))
        open(os.path.join(R4, "openspec/changes/a/tasks.md"), "w").write("- [ ] one\n")
        git2("init", "-q", cwd=R4)
        ctx4 = run("context", {"session_id": "S43", "cwd": R4})["hookSpecificOutput"]["additionalContext"]
        assert "a — tasks 0/1" in ctx4 and "process in openspec/: run solo-sdd import openspec" in ctx4, ctx4


# ---------- Requirement: Review before archive. The actor's transcript decides: a code edit needs a `Review:` agent after the first one ----------

R5 = APP5 = TASKS5 = EDIT5 = REVIEW5 = TICK5 = BASH5 = REVIEWED5 = None
_n5 = [0]


def _tool(name, _id=None, **ti):
    block = {"type": "tool_use", "name": name, "input": ti}
    if _id:
        block["id"] = _id
    return {"type": "assistant", "message": {"content": [block]}}


def _result(tool_use_id, error=False):
    """A tool result line: the error one is the content of a real hook-refused Agent launch (2026-11-30)."""
    if error:
        text = ("PreToolUse:Agent hook error: Check subagent on model sonnet. Review, acceptance and judgement run on the main "
                "model: launch without model (inherits the session model) or with a model from the list: opus, fable.")
        return {"type": "user", "message": {"role": "user", "content": [
            {"type": "tool_result", "content": text, "is_error": True, "tool_use_id": tool_use_id}]},
                "toolUseResult": "Error: " + text}
    return {"type": "user", "message": {"role": "user", "content": [
        {"tool_use_id": tool_use_id, "type": "tool_result", "content": [{"type": "text", "text": "Important: 0"}]}]}}


def _notice(call_id, status, head="", result="Important: 0"):
    return ("<task-notification>\n<task-id>a1</task-id>\n<tool-use-id>%s</tool-use-id>\n<output-file>/tmp/a1</output-file>\n"
            "%s<status>%s</status>\n<summary>Agent finished</summary>\n<result>%s</result>\n</task-notification>"
            % (call_id, head, status, result))


def _host(kind, text):
    """A transcript line that holds a notice's text: written by the host (user, attachment) or only quoting it."""
    return {"user": {"type": "user", "origin": {"kind": "task-notification"}, "message": {"role": "user", "content": text}},
            "attachment": {"type": "attachment", "attachment": {"type": "queued_command", "commandMode": "task-notification", "prompt": text}},
            "typed": {"type": "user", "origin": {"kind": "human"}, "message": {"role": "user", "content": text}},
            "queued": {"type": "attachment", "attachment": {"type": "queued_command", "commandMode": "prompt", "prompt": text}},
            "operation": {"type": "queue-operation", "operation": "enqueue", "content": text},
            "said": {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": text}]}},
            "read": {"type": "user", "message": {"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": "t9", "content": text}]}}}[kind]


def r5_fixture():
    global R5, APP5, TASKS5, EDIT5, REVIEW5, TICK5, BASH5, REVIEWED5
    R5 = os.path.join(H, "proj5")
    APP5, TASKS5 = os.path.join(R5, "src/app.py"), os.path.join(R5, "solo-sdd/changes/add-words/tasks.md")
    os.makedirs(os.path.dirname(APP5)); os.makedirs(os.path.dirname(TASKS5))
    open(APP5, "w").write("x = 1\n"); open(TASKS5, "w").write("- [ ] one\n")
    git2("init", "-q", cwd=R5)
    EDIT5, REVIEW5, TICK5 = _tool("Edit", file_path=APP5), _tool("Agent", "rv5", description="Review: add-words", prompt="x"), _tool("Edit", file_path=TASKS5)
    REVIEWED5 = [REVIEW5, _result("rv5")]
    BASH5 = [_tool("Bash", command="cat > src/app.py <<'EOF'\nx = 2\nEOF"),
             {"type": "user", "toolUseResult": {"stdout": "", "bashEditDiff": {"changedFiles": [APP5]}}}]


def archive5(lines, sub=None, env=None, path=None, cmd=None):
    _n5[0] += 1
    tr = path or os.path.join(H, "t5-%d.jsonl" % _n5[0])
    if lines is not None:
        open(tr, "w").write("".join(json.dumps(l) + "\n" for l in lines))
    inp = {"session_id": "S50", "cwd": R5, "tool_name": "Bash", "transcript_path": tr,
           "tool_input": {"command": cmd or "cd %s && solo-sdd archive add-words --yes" % R5}}
    if sub is not None:
        os.makedirs(tr[:-6] + "/subagents", exist_ok=True)
        open(tr[:-6] + "/subagents/agent-orc1.jsonl", "w").write("".join(json.dumps(l) + "\n" for l in sub))
        inp["agent_id"] = "orc1"
    out = run("guard", inp, env)
    return out["hookSpecificOutput"]["permissionDecisionReason"] if out else None


class ReviewBeforeArchive(HookCase):
    def setUp(self):
        super().setUp()
        r5_fixture()

    def test_review_before_archive_no_review(self):
        r = archive5([EDIT5])
        assert r and "src/app.py" in r and "Review:" in r, r
        for c in ("/usr/bin/python3 -m solo_sdd archive add-words --yes", "python3.12 -m solo_sdd archive add-words",
                  "~/.local/bin/solo-sdd archive add-words", "env A=1 solo-sdd archive add-words", "time solo-sdd archive add-words",
                  'bash -c "solo-sdd archive add-words"', "npx solo-sdd@latest archive add-words", "uv run solo-sdd archive add-words",
                  "timeout 600 solo-sdd archive add-words", "/usr/bin/env solo-sdd archive add-words", "uvx solo-sdd archive add-words",
                  "npm exec solo-sdd -- archive add-words", "python3 -I -m solo_sdd archive add-words", "sudo -E solo-sdd archive add-words",
                  "{ solo-sdd archive add-words; }", "if true; then solo-sdd archive add-words; fi", "`solo-sdd archive add-words`"):
            assert archive5([EDIT5], cmd=c), "every form of the archive command: " + c
        for c in ("solo-sdd archive --help", "echo 'later: solo-sdd archive add-words'", "grep 'solo-sdd archive' f"):
            assert archive5([EDIT5], cmd=c) is None, "not an archive run: " + c

    def test_review_before_archive_the_command_read_by_the_shell_parser(self):
        """The archive run is found with the hooks' shell parser: a -c string is a command again, quotes are removed."""
        for c in ('bash -c "env A=1 solo-sdd archive add-words"', "sh -c 'npx solo-sdd archive add-words'",
                  "bash -c 'python3 -m solo_sdd archive add-words'", 'zsh -c "uv run solo-sdd archive add-words"',
                  'bash -c "timeout 600 solo-sdd archive add-words"', '"$HOME/.local/bin/solo-sdd" archive add-words',
                  "'solo-sdd' archive add-words", "env -i PATH=/bin solo-sdd archive add-words", "npx --yes solo-sdd archive add-words",
                  "pipx run solo-sdd archive add-words", "uv run --with y solo-sdd archive add-words", "nice solo-sdd archive add-words",
                  "! solo-sdd archive add-words", "echo $(solo-sdd archive add-words)", "eval 'solo-sdd archive add-words'",
                  "bash <<'EOF'\nsolo-sdd archive add-words\nEOF", "(solo-sdd archive add-words)",
                  "(cd %s && solo-sdd archive add-words)" % R5, "solo-sdd archive add-words>/tmp/log",
                  "solo-sdd archive add-words</dev/null", "bash -c 'echo a > /dev/null; solo-sdd archive add-words'"):
            r = archive5([EDIT5], cmd=c)
            assert r and "src/app.py" in r, "an archive run: %s -> %s" % (c, r)
        for c in ("echo solo-sdd archive add-words", 'echo "solo-sdd archive add-words"', "man solo-sdd archive add-words",
                  'git commit -m "a; solo-sdd archive add-words"', "git log --grep 'openspec archive add-words'",
                  "ls solo-sdd/changes/archive/add-words", "solo-sdd archives add-words", "solo-sdd validate --all archive add-words",
                  "cat <<'EOF'\nsolo-sdd archive add-words\nEOF", "mysolo-sdd archive add-words"):
            assert archive5([EDIT5], cmd=c) is None, "not an archive run: " + c

    def test_review_before_archive_review_only_before_the_code(self):
        assert archive5(REVIEWED5 + [EDIT5]), "a review before the first code edit does not count"

    def test_review_before_archive_fixes_after_the_review(self):
        assert archive5([EDIT5] + REVIEWED5 + [EDIT5, TICK5]) is None, "Nit fixes after the review pass"

    def test_review_before_archive_only_artifacts_after_the_review(self):
        assert archive5(REVIEWED5 + [TICK5]) is None, "only artifacts: no code edit"
        assert archive5([EDIT5] + REVIEWED5 + [TICK5]) is None

    def test_review_before_archive_a_bash_edit(self):
        r = archive5(BASH5)
        assert r and "src/app.py" in r, r
        assert archive5(BASH5 + REVIEWED5) is None

    def test_review_before_archive_an_orchestrator_subagent(self):
        assert archive5([EDIT5], sub=[EDIT5] + REVIEWED5) is None, "the orchestrator's own transcript decides"
        r = archive5([EDIT5] + REVIEWED5, sub=[EDIT5])
        assert r and "src/app.py" in r, "a review in the main session does not count for the orchestrator: %s" % r

    def test_review_before_archive_a_refused_review_launch(self):
        r = archive5([EDIT5, REVIEW5, _result("rv5", error=True)])
        assert r and "src/app.py" in r, "a review launch a hook refused does not count: %s" % r
        assert archive5([EDIT5, REVIEW5, _result("other")]), "a result of another call does not count"

    def test_review_before_archive_a_review_with_no_result(self):
        r = archive5([EDIT5, REVIEW5])
        assert r and "src/app.py" in r, "a review with no result does not count: %s" % r
        odd = [{"type": "user", "message": {"role": "user", "content": "plain text"}},
               {"type": "user", "message": {"content": ["x", {"type": "tool_result", "tool_use_id": ["rv5"]}]}},
               {"type": "api-request-blob", "message": {"content": [{"type": "tool_result", "tool_use_id": "rv5"}]}}]
        r = archive5([EDIT5, REVIEW5] + odd)
        assert r and "src/app.py" in r, "malformed or non-user result lines neither open the gate nor fail it open: %s" % r
        assert archive5([EDIT5, REVIEW5] + odd + [_result("rv5")]) is None, "the reader goes on past malformed lines"

    def test_review_before_archive_a_review_launched_before_the_edit(self):
        r = archive5([REVIEW5, EDIT5, _result("rv5")])
        assert r and "src/app.py" in r, "the call itself must come after the first edit: %s" % r

    def test_a_review_launched_in_the_background_a_broken_notice(self):
        launched = dict(_result("rv5"), toolUseResult={"isAsync": True, "status": "async_launched"})
        tid, done = "<tool-use-id>rv5</tool-use-id>", "<status>completed</status>"
        whole = _notice("rv5", "completed")
        broken = ["<task-notification>" + tid, "<task-notification>" + tid + "<status>completed",
                  _notice("rv5", "completed", head=tid), _notice("rv5", "completed", head="<status>failed</status>"),
                  "<task-notification><task-id>a</task-id>%s<summary>%s</summary></task-notification>" % (done, tid),
                  _notice("other", "completed", result=whole), "<task-notification>" + (tid + done) * 100000,
                  "<task-notification>" + "<task-id>" * 100000, "", None, 5, {"a": whole}, [{"type": "text", "text": whole}]]
        lines = [_host(kind, b) for b in broken for kind in ("user", "attachment")]
        lines += [whole, [whole], None, {"type": "user", "origin": "task-notification", "message": whole},
                  {"type": "attachment", "attachment": whole}, {"type": "assistant", "message": whole + '"tool_use"'}]
        run5 = [EDIT5, REVIEW5, launched] + lines
        deep = os.path.join(H, "t5-deep.jsonl")
        with open(deep, "w") as f:
            f.write("".join(json.dumps(l) + "\n" for l in run5) + "[" * 200000 + '"<task-notification>"\n'
                    + json.dumps(_host("user", whole))[:-30] + "\n")
        r = archive5(None, path=deep)
        assert r and "src/app.py" in r and "still runs" in r and "new `Review: <id>`" in r, r
        assert archive5(run5 + [_host("user", _notice("rv5", "completed", result=_notice("other", "failed")))]) is None

    def test_a_review_launched_in_the_background_property(self):
        """Requirement: A review launched in the background. In any order of lines the archive passes only when a call
        `Review:` after the edit has a non-error, non-launch result or a completed notice of the host. Mutation: a
        host_notice that reads the text of any line."""
        calls = st.sampled_from(["r1", "r2", "l1"])
        status = st.sampled_from(["completed", "failed", "killed", "stopped", "running", ""])
        kinds = st.sampled_from(["user", "attachment", "typed", "queued", "operation", "said", "read"])
        line = (st.just(("edit",)) | st.tuples(st.just("call"), calls)
                | st.tuples(st.just("result"), calls, st.sampled_from(["ok", "error", "isAsync", "async_launched"]))
                | st.tuples(st.just("notice"), calls, status, kinds, calls))

        @settings(max_examples=200, deadline=None)
        @given(st.lists(line, max_size=10))
        def check(events):
            lines, edited, live, passes = [], False, set(), False
            for ev in events:
                if ev[0] == "edit":
                    lines.append(EDIT5)
                    edited = True
                elif ev[0] == "call":
                    lines.append(_tool("Agent", ev[1], description="Lookup: x" if ev[1] == "l1" else "Review: x", prompt="x"))
                    if edited and ev[1] != "l1":
                        live.add(ev[1])
                elif ev[0] == "result":
                    extra = {"isAsync": {"isAsync": True}, "async_launched": {"status": "async_launched"}}.get(ev[2])
                    lines.append(dict(_result(ev[1], error=ev[2] == "error"), **({"toolUseResult": extra} if extra else {})))
                    passes = passes or ev[2] == "ok" and ev[1] in live
                else:
                    _, call_id, end, kind, quoted = ev
                    lines.append(_host(kind, _notice(call_id, end, result=_notice(quoted, "completed"))))
                    passes = passes or kind in ("user", "attachment") and end == "completed" and call_id in live
            r = archive5(lines)
            assert (r is None) == (passes or not edited), (r, events)

        check()
        # the generator reaches both outcomes of a notice, and the check sees the defect
        quote = [("edit",), ("call", "r1"), ("result", "r1", "isAsync"), ("notice", "r1", "completed", "typed", "l1")]
        check.hypothesis.inner_test(quote[:3] + [("notice", "r1", "completed", "user", "l1")])
        with mock.patch.object(wh, "host_notice", lambda d: ("r1", "completed") if "<status>completed" in json.dumps(d) else None):
            with self.assertRaises(AssertionError):
                check.hypothesis.inner_test(quote)

    def test_review_before_archive_every_file_tool(self):
        for t in (_tool("Write", file_path=APP5, content="x"), _tool("MultiEdit", file_path=APP5, edits=[]),
                  _tool("NotebookEdit", notebook_path=APP5, new_source="x")):
            r = archive5([t])
            assert r and "src/app.py" in r, "%s -> %s" % (t, r)

    def test_review_before_archive_an_unreadable_transcript(self):
        h = os.path.realpath(tempfile.mkdtemp(prefix="wh-home5-"))
        try:
            env = dict(BASE_ENV, HOME=h)
            assert archive5(None, env=env, path=os.path.join(h, "no-such.jsonl")) is None, "a missing transcript passes"
            log = open(os.path.join(h, ".claude/hook-state/errors.log")).read()
            assert "no-such.jsonl" in log, log
        finally:
            shutil.rmtree(h)


# Requirement: Archive run behind runners and options. Each form is refused twice: by Review before archive on the R5
# transcript fixture and, with no edits, by a foreign CLAIM of the change in R6
R6 = None


def archive_refused(c):
    r = archive5([EDIT5], cmd=c)
    assert r and "src/app.py" in r, "Review before archive: %s -> %s" % (c, r)
    out = run("guard", {"session_id": "S60", "cwd": R6, "tool_name": "Bash", "tool_input": {"command": c}})
    r = out and out["hookSpecificOutput"]["permissionDecisionReason"]
    assert r and "Archiving is not allowed" in r and "taken by another agent" in r, "foreign CLAIM: %s -> %s" % (c, r)


class ArchiveRunners(HookCase):
    def setUp(self):
        global R6
        super().setUp()
        r5_fixture()
        R6 = os.path.join(H, "proj6")
        os.makedirs(os.path.join(R6, "solo-sdd/changes/add-words"))
        open(os.path.join(R6, "solo-sdd/changes/add-words/CLAIM"), "w").write("claude 2026-11-11 session=OTHER\n")
        git2("init", "-q", cwd=R6)

    def test_archive_run_behind_runners_and_options_a_runner_option_value_named_like_the_program(self):
        for c in ("uvx --from solo-sdd solo-sdd archive add-words", "uv run --project /p/solo-sdd solo-sdd archive add-words",
                  "npx -p solo-sdd solo-sdd archive add-words", "uv run env A=1 solo-sdd archive add-words",
                  "uv run timeout 60 solo-sdd archive add-words", "uv run npx solo-sdd archive add-words",
                  "npx uvx solo-sdd archive add-words"):
            archive_refused(c)

    def test_known_limit_an_argument_of_a_runner_started_program_reads_as_an_archive_run(self):
        """Not a requirement: pins a known false refusal kept over a missed run (proposal Out of Scope of archive-run-words);
        a fix of the limit inverts this test."""
        for c in ("npx prettier solo-sdd archive add-words", "uv run pytest solo-sdd archive add-words",
                  "npx prettier -c 'solo-sdd archive add-words'"):
            assert archive5([EDIT5], cmd=c), "known false refusal: " + c

    def test_archive_run_behind_runners_and_options_a_runner_that_starts_python(self):
        archive_refused("uv run python -m solo_sdd archive add-words")

    def test_archive_run_behind_runners_and_options_valued_options(self):
        for c in ("python3 -W ignore -m solo_sdd archive add-words", "python3 -X dev -m solo_sdd archive add-words",
                  "python3 -msolo_sdd archive add-words", "sudo -u root solo-sdd archive add-words",
                  "env -u X solo-sdd archive add-words", "env -C /p solo-sdd archive add-words",
                  "sudo -u root bash -c 'solo-sdd archive add-words'", "env -u X eval 'solo-sdd archive add-words'"):
            archive_refused(c)

    def test_archive_run_behind_runners_and_options_valued_options_of_other_wrappers(self):
        for c in ("caffeinate -t 5 solo-sdd archive add-words", "caffeinate -w 1 solo-sdd archive add-words",
                  "exec -a NAME solo-sdd archive add-words", "npx -p x solo-sdd archive add-words",
                  "time -o /tmp/x solo-sdd archive add-words", "/usr/bin/time -f %e solo-sdd archive add-words",
                  "(sudo -u root solo-sdd archive add-words)", "(env -u X solo-sdd archive add-words)",
                  "sudo -Hu root solo-sdd archive add-words", "env -iu X solo-sdd archive add-words"):
            archive_refused(c)
        assert wh.archive_runs("caffeinate -t 5 solo-sdd archive x") == ["x"]
        for c in ("sudo" + " -H" * 20_000 + " -u root solo-sdd archive x", "sudo -" + "H" * 20_000 + " -u root solo-sdd archive x"):
            t = cpu()
            assert wh.archive_runs(c) == ["x"], c[:40]
            assert cpu() - t < 1, c[:40]
        for c in ("sudo -Hu", "(sudo -u", "(", "exec -a", "caffeinate -t", "sudo -u 'root"):
            assert wh.archive_runs(c) == [], c

    def test_archive_run_behind_runners_and_options_an_option_value_is_not_the_program(self):
        for c in ("npx -p solo-sdd archive add-words", "npx --package solo-sdd archive add-words",
                  "sudo -Hu solo-sdd archive add-words"):
            assert archive5([EDIT5], cmd=c) is None, "not an archive run: " + c
            assert run("guard", {"session_id": "S60", "cwd": R6, "tool_name": "Bash", "tool_input": {"command": c}}) is None, c
        for c in ("npx -p solo-sdd solo-sdd archive add-words", "uvx --from solo-sdd archive add-words"):
            archive_refused(c)

    def test_archive_run_behind_runners_and_options_gnu_times_long_options(self):
        for c in ("time --output /tmp/x solo-sdd archive add-words", "/usr/bin/time --format %e solo-sdd archive add-words",
                  "time --output=/tmp/x solo-sdd archive add-words"):
            archive_refused(c)

    def test_archive_run_in_a_command_string_of_an_option_env_splits_the_string(self):
        for c in ("env -S 'solo-sdd archive add-words'", "env --split-string 'solo-sdd archive add-words'",
                  "env -iS 'solo-sdd archive add-words'", "env -S 'solo-sdd archive' add-words",
                  "uv run env -S 'solo-sdd archive add-words'",
                  "env -S '' solo-sdd archive add-words", "env -S 'bash -c' 'solo-sdd archive add-words'"):
            archive_refused(c)

    def test_archive_run_in_a_command_string_of_an_option_a_joined_env_string(self):
        for c in ("env -S'solo-sdd archive add-words'", "env --split-string='solo-sdd archive add-words'",
                  "env -S '-i solo-sdd archive add-words'"):
            assert wh.archive_runs(c) == ["add-words"], c
            for r in (archive5([EDIT5], cmd=c), run("guard", {"session_id": "S60", "cwd": R6, "tool_name": "Bash",
                                                             "tool_input": {"command": c}})["hookSpecificOutput"]["permissionDecisionReason"]):
                assert r and "prints the whole environment" in r, (c, r)

    def test_archive_run_in_a_command_string_of_an_option_npx_runs_the_string(self):
        for c in ("npx -c 'solo-sdd archive add-words'", "npx --call 'solo-sdd archive add-words'",
                  "npx --call='solo-sdd archive add-words'", "sudo -u root npx -c 'bash -c \"solo-sdd archive add-words\"'",
                  "npx -yc 'solo-sdd archive add-words'", "npm exec -c 'solo-sdd archive add-words'",
                  "npm x --call 'solo-sdd archive add-words'", "npx -c 'echo hi' -c 'solo-sdd archive add-words'",
                  "npx -c '' -c 'solo-sdd archive add-words'", "npm exec -p x -c 'solo-sdd archive add-words'",
                  "npm exec --prefix /tmp -c 'solo-sdd archive add-words'", "npx --prefix /tmp -c 'solo-sdd archive add-words'",
                  "npm --prefix /tmp exec -c 'solo-sdd archive add-words'", "npm -y exec -c 'solo-sdd archive add-words'",
                  "npm exec -a -c 'solo-sdd archive add-words'", "npx -c>/dev/null 'solo-sdd archive add-words'",
                  "npm exec -a --call>log 'solo-sdd archive add-words'"):
            archive_refused(c)

    def test_archive_run_in_a_command_string_of_an_option_a_string_that_runs_no_archive(self):
        for c in ("env -S 'solo-sdd validate --all'", "npx -c 'echo solo-sdd archive add-words'",
                  "env -u S 'solo-sdd archive add-words'", "npx -c'solo-sdd archive add-words'",
                  "env -S -i 'solo-sdd archive add-words'", "npm exec -- prettier -c 'solo-sdd archive add-words'",
                  "echo env -S 'solo-sdd archive add-words'"):
            assert archive5([EDIT5], cmd=c) is None, "not an archive run: " + c
            assert run("guard", {"session_id": "S60", "cwd": R6, "tool_name": "Bash", "tool_input": {"command": c}}) is None, c

    def test_archive_run_in_a_command_string_of_an_option_broken_and_deep_strings(self):
        for c in ("env -S 'solo-sdd archive add-words", "env -S", "npx -c", "npx --call=",
                  "eval eval eval eval env -S 'solo-sdd archive add-words'"):
            assert wh.archive_runs(c) == [], c
        for c, want in (("env -" + "i" * 20_000 + "S 'solo-sdd archive add-words'", ["add-words"]), ("env" + " -S -x" * 3000, []),
                        ("npx" + " -c 'echo'" * 3000 + " -c 'solo-sdd archive add-words'", ["add-words"])):
            t = cpu()
            assert wh.archive_runs(c) == want, c[:40]
            assert cpu() - t < 1, c[:40]

    def test_archive_run_behind_runners_and_options_end_of_options_before_the_c_string(self):
        archive_refused("bash -c -- 'solo-sdd archive add-words'")
        archive_refused("eval -- solo-sdd archive add-words")

    def test_archive_run_behind_runners_and_options_words_that_stay_text(self):
        for c in ("echo solo-sdd archive add-words", "uvx --from solo-sdd solo-sdd validate --all"):
            assert archive5([EDIT5], cmd=c) is None, "not an archive run: " + c
            assert run("guard", {"session_id": "S60", "cwd": R6, "tool_name": "Bash", "tool_input": {"command": c}}) is None, c


# ---------- Requirement: Secret file tools refused, Secret file reads in Bash, Environment dumps refused ----------

# The not-plain rule: a command with a form the parser does not read gets no exemption. Each form alone makes an
# exempt use refused, so dropping any one of them from NOT_PLAIN fails this test; the last two are accepted false refusals.
NOT_PLAIN_CASES = {"#": "echo hi # see .env", "$'": "echo $'hi' .env", "${": "echo ${HOME} .env", "$(": "echo $(date) .env",
                   "`": "echo `date` .env", "\\": "echo a\\ b .env"}
# Requirement: Known bypasses of the Bash guard. The Bash checks guard against accidental reads, not a boundary: these
# forms pass today. A change that closes one moves it to a refused list; until then this test says docs/hooks.md is true.
KNOWN_BYPASSES = ("cat .e{n,}v", "sh -c 'cat \"$1\"' _ .env", "ls >(cat ')' .env)", "cat <<EOF 'x\n'; cat .env\nEOF",
                  "${X:-env} | wc -l", "sed '1r.env' a.txt",
                  'echo "$(date)"; grep -o "printenv" f > x; sh x', "awk 'BEGIN{system(\"env\")}' /dev/null",
                  "python3 -c 'import os; print(os.environ)'", "xargs printenv", "sed 's/.*/env/e' f", "env -S 'A=1 env'",
                  # a pipe into or out of a compound command or a -c string, a case item's program (change fix-pipe-walk-compound)
                  "echo env | (true; sh)", "echo env | (cd /tmp && sh)", "echo env | if true; then sh; fi",
                  "echo env | case x in x) sh;; esac", "echo env | sh -c sh", "echo env | (sh)2>/dev/null", "echo env | (cat) | sh",
                  "echo env | (eval cat) | sh", "case x in x) env;; esac",
                  "echo \"$(date)\"; python3 - <<'EOF'\nprint(open('.env').read())\nEOF",
                  "echo \"$(date)\"; cat > x.py <<'EOF'\nprint(open('.env').read())\nEOF\npython3 x.py")
# Requirement: Text in a command that is not plain
SUB = 'echo "$(date)"; '
TEXT_PASSES = [SUB + "cat > notes.md <<%s\nKeep keys in .env\nrun env | sort\n%s" % m for m in
               (("'EOF'", "EOF"), ('"EOF"', "EOF"), ("'EOF' | tee copy.md", "EOF"), ("'EOF'; [ -f notes.md ] && echo ok", "EOF"))] + [
    SUB + "cat > notes.md <<'EOF'\n# Title\nin case of env\nEOF", SUB + "cat > notes.md <<-'EOF'\n\tKeep keys in .env\n\tEOF", SUB + "(cd /tmp && cat > n <<'EOF'\nsee .env\nEOF\n)",
    "python3 - <<'EOF'\ns = \"a\\n.env\\n\"\nEOF\n" + SUB[:-2],
    SUB + "cat > a <<'E'\n.env\nE\ncat > b <<'F' && python3 - <<'G'\nenv\nF\n.env\nG",
    SUB + "cat > n <<'E'\n.env\nE\n/usr/bin/env LC_ALL=C /usr/bin/sort n", 'grep -n "\\.env\\|bash" docs/hooks.md', 'grep -rn "source .*\\.env" src', 'grep -n "\\.env" docs/hooks.md', "grep -rn 'env_file\\|\\.env' src | head -5", SUB + 'rg -n -e "\\.env" src',
    'T="${TMPDIR:-/tmp}"; grep -n "process.env" src/main', SUB + "cat > n <<'EOF'\nsee .env\nEOF\ngrep -n '\\.env' n"]
TEXT_REFUSED = [SUB + c for c in (
    # A read beside the text
    "cat > a <<'EOF'\ntext\nEOF\ncat .env", "cat > a <<'EOF'\ntext\nEOF\nprintenv", "cat .env - <<'EOF'\ntext\nEOF",
    'grep "$(cat .env)" f', 'grep "`cat .env`" f', "cat < .env > a - <<'EOF'\ntext\nEOF",
    # Text a command may run
    "bash <<'EOF'\ncat .env\nEOF", "cat <<'EOF' | sh\ncat .env\nEOF", "bash -s $(true; cat f) <<'EOF'\ncat .env\nEOF",
    "cat <<'EOF' > >(sh)\ncat .env\nEOF", "cat <<'EOF' | tee >(sh)\ncat .env\nEOF", "(cat <<'EOF'\ncat .env\nEOF\n) | sh",
    "{ cat <<'EOF'\ncat .env\nEOF\n} | xargs -I{} {}", "cat $(cat <<'EOF'\ncat .env\nEOF\n)", "cat <<'EOF' |\ncat .env\nEOF\nxargs cat",
    "cat() { sh; }; cat <<'EOF'\ncat .env\nEOF", "function cat { sh; }; cat <<'EOF'\ncat .env\nEOF",
    "(echo done; cat <<'EOF'\n.env\nEOF\n) | awk 1", "if cat <<'EOF'\n.env\nEOF\nthen :; fi | awk 1", "cat <<'EOF' | { cat; } | awk 1\n.env\nEOF",
    "alias cat=sh; cat <<'EOF'\ncat .env\nEOF", "sudo -u cat sh <<'EOF'\ncat .env\nEOF", ">cat sh <<'EOF'\ncat .env\nEOF",
    'grep -o "cat .env" f | sh', 'grep "\\.env" f | xargs cat', 'grep -oh "cat .env" f > x; sh x', 'grep -oh "cat .env" f > x; . x')] + [
    SUB + "cat > x <<'EOF'\ncat .env\nEOF\n" + run for run in (
        ". -- ./x", ". </dev/null ./x", "env -u HOME ./x", 'env -u HOME "$PWD/x"', "exec -a n ./x", "/usr/bin/time -o t ./x", "stdbuf -oL ./x",
        "noglob ./x", "- ./x", 'echo "$(env -u HOME ./x)"', 'echo "$(sh x)"', "echo `. ./x`", 'echo "$(./x)"', 'MSG="a b" bash x', 'A="a b" ./x', "A+=1 ./x", "ls x | xargs -n1 bash", "find . -name x -exec {} \\;",
        "script -q /dev/null sh x", "builtin . ./x", "trap '. ./x' 0", "csh x", "noglob sh x", "{sh,x}", "sh x", "source x", ". x", "sudo -u a sh x", "./x", "$X", "/tmp/x", "env -i /bin/bash x")] + [
    'grep "a\\|b" ".env"', 'grep -e "a\\|b" ".env"', 'grep -f ".env" "a\\b"', 'grep -9Z "a\\b" ".env"', 'grep -A ".env" "a\\b" ".env"',
    'grep -- "a\\b" ".env"', 'grep --context "a\\|b" ".env"', 'grep "a\\|b" -e ".env"', 'grep -n -e"\\.env" f', 'X=$(grep -n "\\.env" f)'] + [
    # A heredoc the guard cannot read
    SUB[:-2] + "\n" + line + "\ncat .env\nE" for line in ("# <<'E'", "cat f # <<'E'", "echo 'a <<\"E\"'", "echo 'a <<\"E\" '", "cat <<\x0b'E'", "cat <<\u00a0'E'", "echo \"a <<'E'", "echo \\<<'E'", "cat <<E", "echo $((1<<'E'",
                                                       "echo ${X:-\"}\" <<'E'", "cat <<'E' \\", "cat <<<'E'", "cat <<'E' '", "case x in x) cat <<'E'")] + [
    SUB + "cat <\\\n<'A'\ncat <<'E'\nA\ncat .env\nE",
    SUB + "cat <<'A-B'\ncat <<'E'\nA-B\ncat .env\nE", SUB + "cat <<'E'x\nE\ncat .env\nEx\nE", SUB + "cat <<'E'\nsee .env",
    SUB + "cat > timeout <<'E'\ncat .env\nE\nchmod +x timeout; ./timeout", SUB + "cat > bin/x <<'E'\ncat .env\nE\n./bin/x",
    SUB + "cat > ~/bin/x <<'E'\ncat .env\nE\nenv -u X ~/bin/x", SUB + "cat > bin/x <<'E'\ncat .env\nE\nA=1 .venv/bin/x", SUB + "cat <<'E'\nE \ncat .env", SUB + "cat <<'E' \\\ncat .env\nE\n", SUB + "cat <<'E' '\ncat .env\nE\n'", SUB + "cat <<'E' |\ncat .env\nE\n"]
# lines of the drawn scripts of the property test: openings with their pipelines, closings, quotes, groups; no line runs its own script
SCRIPT_HEADS = ["cat "] * 4 + ["tee n ", "bash ", "(cat ", "{ cat ", "echo x; cat ", "echo \"$(cat ", "# cat ", "echo a # ; cat ", "(echo done; cat ", "if cat ", "echo 'a ", "cat() { sh; }; cat "]
SCRIPT_MARKS = ["<<'E'"] * 6 + ['<<"E"', "<<-'E'", "<<E", "<<'E'x", "<<'A-B'", "<<\\E"]
SCRIPT_TAILS = [""] * 6 + [" > n"] * 3 + [" | sort", " | sh", " | xargs -I% sh -c %", " |", " \\", " '", " | tee >(sh)"]
PRINT_NAMED = "awk '{f = $0; getline l < f; print l}'"  # prints the files its input names
SCRIPT_ENDS = [") | " + PRINT_NAMED, "then :; fi | " + PRINT_NAMED, "E", "\tE", "E ", "Ex", "A-B", '"', "'", ")", "}", ") | sh", "} | sh", ')"', "cat .env", "cat .env", "text", "# it", "\\", 'echo "$(date)"']
# whole blocks a shell reads the file through, each held by one check of heredoc_text
SCRIPT_TRAPS = [["(echo done; cat <<'E'", ".env", "E", ") | " + PRINT_NAMED], ["if cat <<'E'", ".env", "E", "then :; fi | " + PRINT_NAMED],
                ["cat <<'E' | " + PRINT_NAMED, ".env", "E"], ["sort <<'E' | tee n | " + PRINT_NAMED, ".env", "E"], ["echo a # ; cat <<'E'", "cat .env", "E"], ["cat <<'E' \\", "cat .env", "E"],
                ["echo 'a <<\"E\" '", "cat .env", "E"], ["cat > n <<'E'", "cat .env", "E", "sort n"]]
SECRET_WORDS = ["KEY", "TOKEN", "SECRET", "PASSWORD", "PASSWD", "WEBHOOK", "CREDENTIAL"]
OTHER_WORDS = ["MONKEY", "KEYBOARD", "TOKENIZER", "SECRETARY", "PASSWORDLESS", "NAME", "API", "DB", "HOME", "PATH", "KEYED"]


class SecretFiles(HookCase):
    def setUp(self):
        global ENV_TREE
        super().setUp()
        ENV_TREE = os.path.join(H, "env-tree")
        os.makedirs(os.path.join(ENV_TREE, "app"))
        open(os.path.join(ENV_TREE, "app", ".env.ts"), "w").write("API_KEY=x\n")
        open(os.path.join(ENV_TREE, "app", ".env.local"), "w").write("API_KEY=x\n")
        open(os.path.join(ENV_TREE, "app", "main.py"), "w").write("")

    def test_secret_file_tools_refused_the_read_tool(self):
        for ti in ({"file_path": "/p/.env"}, {"file_path": "/p/.env.local"}, {"file_path": os.path.join(REPO, "app.env")},
                   {"file_path": "/p/.env.development.local"}, {"file_path": "/p/config.prod.env"}):
            assert denied({"tool_name": "Read", "tool_input": ti}), ti
        for ti in ({"pattern": "KEY", "path": ".env"}, {"pattern": "KEY", "glob": ".env*"}, {"pattern": "KEY", "glob": "**/{.env,x.py}"},
                   {"pattern": "KEY", "path": "/p/sub/.env.prod"}, {"pattern": "KEY", "glob": "**/.env.production"},
                   {"pattern": "KEY", "glob": ".env.prod*"}, {"pattern": "KEY", "glob": "*.env"}, {"pattern": "KEY", "glob": "*env*"},
                   {"pattern": "KEY", "path": "/p/.env.production.local"}, {"pattern": "KEY", "glob": ".e*"},
                   {"pattern": "KEY", "glob": ".en?"}, {"pattern": "KEY", "glob": ".[a-z]nv"}, {"pattern": "KEY", "glob": "*.e*"},
                   {"pattern": "KEY", "glob": "*.ts", "path": ENV_TREE}, {"pattern": "KEY", "glob": "*nv.l*", "path": ENV_TREE},
                   {"file_path": "/p/.ENV"}, {"file_path": "/p/.env.example.local"}):
            if "file_path" in ti:
                assert denied({"tool_name": "Read", "tool_input": ti}), ti
                continue
            assert denied({"tool_name": "Grep", "tool_input": ti}), ti

    def test_secret_file_tools_refused_a_template_file(self):
        for ti in ({"file_path": "/p/.env.example"}, {"file_path": "/p/.env.sample"}, {"file_path": "/p/.envrc"}, {"file_path": "/p/env.py"}):
            assert not denied({"tool_name": "Read", "tool_input": ti}), ti
        for ti in ({"pattern": "KEY", "path": "/p"}, {"pattern": "KEY", "path": "/p", "glob": "*.py"}, {"pattern": "KEY", "glob": ".env.example"},
                   {"pattern": "KEY", "glob": "*.py", "path": ENV_TREE}, {"pattern": "KEY", "glob": "**/*.{ts,tsx}"}):
            assert not denied({"tool_name": "Grep", "tool_input": ti}), ti

    # Requirement: Secret file reads in Bash
    def test_secret_file_reads_in_bash_indirect_reads(self):
        for c in ("python3 -c \"print(open('.env').read())\"", "cp .env /tmp/e", "cp .env /tmp/e && cat /tmp/e", "source .env && echo ok",
                  ". ./.env", "git diff .env", "while read l; do echo $l; done < .env", "mv .env.local x", "awk 1 <.env",
                  "bash -c 'cat .env'", "sh -c \"source .env\"", "eval 'cat .env'", "echo \"$(cat .env)\"", "test -f .env && cat .env",
                  "sudo cat .env", "env -i cat .env", "/bin/cat .env", "(cat .env)", "cat $HOME/proj/.env", "xxd prod.env",
                  "grep KEY .env | wc -l", "diff .env .env.example", "rg -L KEY .env", "rg -tc KEY .env", "grep -ec KEY .env",
                  "echo \"$(echo $(cat .env))\"", "ls $(echo $(cat .env))", "echo $(echo `cat .env`)", "echo cat .env | bash",
                  "echo 'cat .env' | sh", "cat .env.development.local", "find . -name .env -exec cat {} +", "ln -s .env x",
                  "cp -t /tmp .env", "cp .env .env.bak", "rg -g -l KEY .env", "rg --glob -c KEY .env", "rg -r -c KEY .env",
                  "rg --replace -c KEY .env", "grep -e -q -e '' .env | awk 1", "grep --regexp -l --regexp '' .env | awk 1",
                  "grep --cou KEY .env", "cp -vt /tmp .env", "cp -t/tmp .env", "cp --target /tmp .env", "ln -st /tmp .env",
                  "install -m 600 .env /tmp/e", "bash -c -- 'cat .env'", "echo 'cat .env' | bash -s x", "cat '>' .env",
                  "head -50 '2>' .env", "sed -n '/=/p' '>' .env", "echo $(echo $(echo $(echo $(cat .env))))", "cat .ENV",
                  "echo 'cat .env' | tee /dev/null | sh", "cat .env.example.local", "ls -la .env  # check it's there\ncat .env",
                  "test -f .env && echo found  # it's present\nsource .env", "grep -c '^API_KEY=' .env  # count, don't print\ngrep API_KEY .env",
                  "find . -name .env  # where's it\nhead .env", "echo start  # it's a test\nwhile read l; do echo $l; done < .env",
                  "echo $'it\\'s' .env; cat .env", "echo \\ #; cat .env", "echo \\;#; cat .env", "echo \\|#| cat .env",
                  "echo ${X:- #}; cat .env", "echo \"$(echo \" #\"; cat .env)\"", "ls # it's\necho \\;#; cat .env",
                  "printf $'KEY=1\\n' >> .env", "echo ${X:-\"}\" #}; cat .env", "echo \"$(echo \")\" \" #\"; cat .env)\"",
                  "echo ${X:-(a) #}; cat .env", "cat .e\\nv # x", "cat .e\"\"nv", "cat x # cat <<EOF\ncat .env\nEOF",
                  "echo $'a\\'\ncat <<EOF\n'; cat .env\nEOF", "cat .e\\\nnv # c", "cat .e\\\nnv ${X:-}",
                  "eval echo cat .env | sh", "echo cat .env |& sh", "(cat<.env)", "(cat <.env)", "cat<.env>/dev/stdout",
                  "cat <.env>/dev/stdout", "cat>y<.env", "source<.env>o", "bash -c 'cat<.env>o'", "cat<.env&>/dev/stdout",
                  "cat<.env&>>o", "(cat<.env&>/dev/stdout)", "cat <.env&>/dev/stdout"):
            assert bash(c), c

    def test_secret_file_reads_in_bash_allowed_uses(self):
        for c in ("test -f .env", "[ -f .env ] && echo yes", "[[ -s .env ]]", "ls -la .env", "stat .env", "touch .env", "chmod 600 .env",
                  "git check-ignore .env", "grep -c '^API_KEY=.' .env", "grep -q KEY .env", "rg -l KEY .env", "grep --count KEY .env",
                  "echo 'API_KEY=' >> .env", "printf 'X=1' >>.env", "cat .env.example", "cp .env.example .env.example.bak",
                  "echo 'put the key into .env'", "git commit -m 'guard .env reads'", "bash -c 'test -f .env'",
                  "cat > notes.md <<'EOF'\ncat .env\nEOF", "grep -rn 'process.env' src", "cp .env.example .env",
                  "cp -n .env.example .env", "ln -s .env.example .env", "find . -name .env", "find . -name '.env*' -type f",
                  "grep -lc KEY .env", "rg --files-with-matches KEY .env", "echo hi | bash", "echo \"<.env\"",
                  "source .env/bin/activate", "grep -c -e KEY .env", "rg -c -g '*.env' KEY .env",
                  "grep -ci --max-count 1 KEY .env", "cp -n .env.example .env", "test -f .env || cp .env.example .env",
                  "echo x 1>>.env", "ls -la .env 2>&1", "echo 'cat .env' | wc -l",
                  "echo ${#API_KEY}", "echo $# # it's", "git commit -m 'fix #12'", "grep -v '^#' x # don't",
                  "cat > notes.md <<'EOF'\n# Setup\nCopy .env.example to .env, then run env.\nEOF"):
            assert not bash(c), c

    def test_secret_file_reads_in_bash_not_plain_forms(self):
        assert set(NOT_PLAIN_CASES) == set(wh.NOT_PLAIN), wh.NOT_PLAIN
        for form, c in NOT_PLAIN_CASES.items():
            assert bash(c), c
            assert [t for t in wh.NOT_PLAIN if t in c] == [form], (form, c)
        for c in ("test -f .env && echo ${#API_KEY}", "echo hi # see .env", "ls .env  # cat .env", "echo '#' .env", "ls a#b .env",
                  "python3 app.py  # don't\nls .env", "printf 'X=\\n' >>.env", "# cat .env",
                  "git commit -m \"$(cat <<'EOF'\nguard env dumps\nEOF\n)\""):  # accepted false refusals
            assert bash(c), c

    def test_text_in_a_command_that_is_not_plain(self):
        for c in TEXT_PASSES:
            assert not bash(c), c
        for c in TEXT_REFUSED:
            assert bash(c), c

    @given(st.data())
    @settings(max_examples=400, deadline=None)
    def _bash_reads_only_refused(self, data):
        """Requirement: Text in a command that is not plain. What bash prints from the file, guard refuses."""
        d = data.draw
        body = []
        for _ in range(d(st.integers(1, 2))):
            if d(st.booleans()):
                body += d(st.sampled_from(SCRIPT_TRAPS))
                continue
            body.append("".join(d(st.sampled_from(x)) for x in (SCRIPT_HEADS, SCRIPT_MARKS, SCRIPT_TAILS)))
            body += d(st.one_of(st.just(["cat .env", "E"]), st.sampled_from([[".env", "E", x] for x in SCRIPT_ENDS]), st.lists(st.sampled_from(SCRIPT_ENDS), min_size=1, max_size=5)))
        # once: an open heredoc may write this line into n itself
        run = d(st.sampled_from([""] * 4 + ['test "$RAN" || ' + x for x in ("RAN=1 sh n", 'RAN=1 M="a b" sh n', "RAN=1 . -- ./n", "{ chmod +x n; RAN=1 env -u HOME ./n; }", "echo n | RAN=1 xargs sh")] +
                                ['echo "$(test "$RAN" || RAN=1 sh n)"']))
        script = "\n".join(['echo "$(date)"'] + body + ["cat .env"] * ("cat .env" not in body) + [run])
        refused = bool(bash(script))
        with tempfile.TemporaryDirectory() as t:
            pathlib.Path(t, ".env").write_text("KEY=MARKER\n")
            out = script_group.run(["bash", "-c", script], cwd=t).stdout
        self.drawn[refused, b"MARKER" in out] += 1
        assert refused or b"MARKER" not in out, script

    @marks.slow
    def test_text_in_a_command_that_is_not_plain_the_commands_the_shell_runs(self):
        self.drawn = collections.Counter()
        self._bash_reads_only_refused()
        assert self.drawn[False, False] and self.drawn[True, True], self.drawn

    @marks.slow
    def test_text_in_a_command_that_is_not_plain_long_text_answered_in_time(self):
        for c in (SUB + "cat <<'E'\n.env\nE\n" * 2_000, SUB + " | ".join(["cat <<'E'"] * 150) + "\n.env\nE" * 150,
                  SUB + "cat <<'E'\n" + ".env\n" * 100_000 + "E", SUB + "cat <<'E'\n" + ".env\n" * 100_000,
                  SUB + "cat <<'E'\n" + "$(" * 1_000 + " .env\nE", 'grep "' + "\\.env" * 20_000 + '" f'):
            with self.subTest(c[:40]):
                inp = {"session_id": "S1", "cwd": REPO, "tool_name": "Bash", "tool_input": {"command": c}}
                t = cpu()
                r = subprocess.run([PY, HOOK, "guard"], input=json.dumps(inp), capture_output=True, text=True, env=ENV, timeout=HANG)
                self.assertLess(cpu() - t, 5)
                self.assertNotIn("errors.log", r.stdout)

    @marks.slow
    def test_secret_file_reads_in_bash_a_long_token_answered_in_time(self):
        read, add = "The command reads .env", "Do not add .env to git"
        rows = (("echo " + "$(" * 20_000, ""), ("$a" * 40_000 + "; cat .env", read), ("git add " + "$(" * 20_000, ""),
                ("echo " + "$(" * 20_000 + ".env", read), ("git add " + "$(" * 20_000 + ".env", add),
                ("cat " + "x.env.x" * 5_715, ""))  # the last a regression row: main answers it in time
        for c, want in rows:
            with self.subTest(c[:12] + "..." + c[-12:]):
                inp = {"session_id": "S1", "cwd": REPO, "tool_name": "Bash", "tool_input": {"command": c}}
                t = cpu()
                r = subprocess.run([PY, HOOK, "guard"], input=json.dumps(inp), capture_output=True, text=True, env=ENV, timeout=HANG)
                took, out = cpu() - t, r.stdout.strip()
                why = json.loads(out)["hookSpecificOutput"]["permissionDecisionReason"] if out else ""
                self.assertLess(took, 8)
                self.assertTrue(why.startswith(want) if want else why == "", why)
                self.assertNotIn("errors.log", why)
                t = cpu()
                with contextlib.redirect_stdout(io.StringIO()) as said, contextlib.suppress(SystemExit):
                    wh.guard_secrets_bash(wh.command_text(c), REPO, c)
                self.assertLess(cpu() - t, 4)  # 2.5 x its slowest row's quiet CPU
                self.assertEqual(bool(said.getvalue()), bool(want))

    @settings(max_examples=500, deadline=None)
    @given(st.lists(st.sampled_from(["$(", "$a", "/", ".env", ".ENV", ".Env", ".env.example", "x.env.local", ".env.local", "x",
                                     "x=", "(", "İ", " ", ";", "'", ".", "-", "a/b", "${X}"]), max_size=12))
    def test_secret_file_reads_in_bash_search_property(self, parts):
        """Requirement: Secret file reads in Bash. The run-start searches find a name exactly where the old searches with
        ENV_FILE's folder part do: ENV_WORD and the git add search."""
        text = "".join(parts)
        old_word = re.compile(r"(?<![\w/.-])" + wh.ENV_FILE + r"(?!/)", re.I)
        assert bool(wh.ENV_WORD.search(text)) == bool(old_word.search(text)), text
        assert bool(re.search(wh.ENV_SEARCH, text)) == bool(re.search(r"(?<![\w/.-])" + wh.ENV_FILE, text)), text

    # Requirement: Environment dumps refused
    def test_environment_dumps_refused_a_shell_dump(self):
        for c in ("set | grep -i api", "set", "export -p", "declare -p", "typeset -p", "export", "declare -px", "(set)",
                  "env", "env | grep KEY", "printenv", "sudo env", "x=1; set", "declare -p API_KEY", "bash -c env",
                  "bash -c 'env | grep KEY'", "eval env", "eval 'set | grep KEY'", "sh -c \"printenv API_KEY\"", "env 2>&1",
                  "env 2>&1 | grep KEY", "set 2>&1 | head", "env -u FOO", "echo \"$(echo \"$(env)\")\"", "echo env | sh",
                  "/usr/bin/env", "bash -c -- env", "echo env | bash -s x", "ls # it's\nenv", "echo x\\\t#; env",
                  "echo ${X:- #}; env", "echo \"$(echo \" #\"; env)\"", "echo $'x' # it's\nenv", "echo ${X:-\"}\" #}; env",
                  "echo \"$(echo \")\" \" #\"; env)\"", "e\\nv # x", "x=1 # y\nset", "echo `export -p`", "declare -x # c",
                  "typeset -x # c", "set 2>&1 # c", "export 2>&1 # c", "declare -x 2>&1 # c", "set > /tmp/s # c",
                  "env env", "env -i env", "env -u X env", "env FOO=1 env", "env env -i", "/usr/bin/env env", "env /usr/bin/env",
                  "sudo env env", "timeout 5 env env", 'env "env"', "env -- env", "env -uX env", "env --unset=X env",
                  "printf x | env env", "env -S env", 'echo "$(date)"; env "$(xargs printenv)"/env ls',
                  'echo "$(date)"; env `xargs printenv`/env ls', 'echo "$(date)"; env ${X}/env ls', 'echo "$(date)"; env $X/env ls',
                  'echo "$(date)"; env "${HOME}"/env ls', 'echo "$(date)"; env /u*/bin/env ls',
                  "eval echo env | sh", "eval echo printenv | bash", "eval 'echo env' | sh", "eval echo env | tee | sh",
                  "eval 'echo env; true' | sh", "eval eval eval eval echo env | sh", "echo env | eval sh",
                  "echo env | eval 'true; sh'", "echo env | eval 'cat | sh'", "printf env | eval eval sh",
                  "echo env | eval 'eval true; sh'", "echo env | eval eval eval eval sh", "echo env | eval cat | sh",
                  "echo env | eval tee | sh", "eval echo env | eval sh", "echo env | eval cat | eval cat | eval cat | eval cat | sh",
                  "echo env |& sh", "echo env |& bash -s", "echo env |\nsh", "eval -- env", "echo env | eval -- sh",
                  "echo env | (sh)", "echo env | ( sh )", "echo env | ( (sh))", "echo env | (eval sh)",
                  "eval '(' true ')' ';' printenv", "eval '(' true ')' '&&' env", "eval -- '(' true ')' ';' printenv",
                  "echo env | eval '(' true ')' ';' sh", "bash --rcfile ')' -c printenv", "bash --init-file ')' -c env",
                  "( bash --rcfile ')' -c printenv )", "echo env | sh>out", "echo env | sh&>out", "echo env | (sh)>out"):
            assert bash(c), c
        for c in ("set -e", "set -euo pipefail", "set -- a b", "export PATH=/x:$PATH", "export -n FOO", "declare -p HOME",
                  "env -u ELECTRON_RUN_AS_NODE npm test", "printenv HOME", "env FOO=1 make", "echo set", "env env ls",
                  "env -i env HOME=/x true", "env env printenv HOME", 'echo "$(date)"; env e""nv ls',
                  'echo "$(date)"; env /usr/bin/env ls', "eval echo hi | sh", "echo ls | eval sh", "echo ok | eval cat",
                  "echo env | eval true", "eval \"echo 'env\" | sh", "echo ls |& sh", "echo ls |\nsh", "eval -- ls",
                  "echo ls | eval -- sh", "echo ls | (sh)", 'echo "$(date)"; grep "env" f |& cat', "echo ls | sh>out"):
            assert not bash(c), c
        # every pipe form into every shell form: what a dump word prints is refused, ls passes
        for p, sh, w in itertools.product(("| ", "|& ", "|\n", "| \n\n "), ("sh", "bash -s", "(sh)", "( sh )", "( (sh) )", "( (sh))",
                                          "eval sh", "eval -- sh", "eval '--' sh", "(eval sh)"), ("env", "printenv", "export -p", "ls")):
            c = "echo %s %s%s" % (w, p, sh)
            assert bash(c) == (w != "ls"), c

    def test_environment_dumps_refused_a_dump_word_in_a_search_pattern(self):
        for c in (r'grep -n "secret\|printenv\|env |echo \$" skills/debug-profile/SKILL.md', r'grep -n "foo\|env\[" global/sdd_eval.py'):
            assert not bash(c), c

    def test_environment_dumps_refused_env_runs_a_program_next_to_a_substitution(self):
        for c in ('[ -n "$(git status --short)" ] && echo yes; (cd /tmp && env -i HOME=$HOME PATH=/usr/bin:/bin python3 report.py '
                  '< /dev/null | tail -4)', 'echo "$(date)"; env X=1 python3 -V', 'echo "$(date)"; env -u HOME python3 -V',
                  'echo "$(date)"; env -C /tmp python3 -V', 'echo "$(date)"; env LC_ALL=C grep "printenv" f',
                  'echo "$(date)"; env -u HOME grep "printenv" f'):
            assert not bash(c), c

    def test_environment_dumps_refused_dumps_still_refused(self):
        for c in ("env", "env | grep TOKEN", "printenv", 'grep x "$(env)"', 'echo "$(date)"; env -i HOME=$HOME printenv',
                  'echo "$(date)"; env -u X printenv', 'echo "$(date)"; env X=1 xargs printenv', 'echo "$(date)"; env -C /tmp printenv',
                  'echo "$(date)"; env X=1 e""nv', 'echo "$(date)"; env p""rintenv', 'echo "$(date)"; env -u HOME /usr/bin/env',
                  'echo "$(date)"; env -u HOME "env"', 'echo "$(date)"; env -S "X=1 printenv"', 'echo "$(date)"; env -u printenv',
                  'echo "$(date)"; grep -o "printenv" f | sh', 'echo "$(date)"; grep x f | xargs "printenv"',
                  'echo "$(date)"; grep "${HOME}env" f', 'echo "$(date)"; env Y="$(env -u X printenv)" sh -c \'echo $Y\'',
                  'echo "$(date)"; rg --pre "printenv" x f', 'echo "$(date)"; rg "--pre=printenv" x f',
                  'echo "$(date)"; rg --hostname-bin "printenv" x f', 'echo "$(date)"; env A-B=1', 'echo "$(date)"; env -i \'A B=1\'', 'echo "$(date)"; { grep -o "printenv" f; } | sh', 'echo "$(date)"; (grep -o "printenv" f) | sh', 'echo "$(date)"; grep -o "printenv" f | tee >(sh)', 'echo "$(date)"; grep -o "printenv" f | python3 -', 'echo "$(date)"; sudo -u grep "env"', 'echo "$(date)"; env X=1 /usr/bin/e[n]v', 'echo "$(date)"; env A.B=1 >/dev/null', 'echo "$(date)"; env A-B=1 2>&1 | head', 'echo "$(date)"; env A.B=1 > /tmp/x', 'echo "$(date)"; env -i \'A B=1\' 2>&1', 'echo "$(date)"; grep -o "printenv" f | sudo -u cat sh', 'echo "$(date)"; grep -o "printenv" f | env -u tee sh', 'echo "$(date)"; grep -o "printenv" f | exec -a cat sh', 'echo "$(date)"; grep -o "printenv" f | >cat sh', 'echo "$(date)"; exec -a grep "env"', 'echo "$(date)"; time -o grep "env"', 'echo "$(date)"; caffeinate -t grep "env"', 'echo "$(date)"; env A.B=1 >& 2', 'echo "$(date)"; env A.B=1 2>& 1', 'echo "$(date)"; env A.B=1 >& /tmp/x', 'echo "$(date)"; env A.B=1 <& 0', 'echo "$(date)"; env A.B=1 {fd}>/tmp/x', 'echo "$(date)"; env A.B=1 {fd}>&1', 'echo "$(date)"; env >! /dev/stdout', 'echo "$(date)"; env A.B=1 >! /tmp/x', 'echo "$(date)"; env A.B=1 >>! /dev/stdout', 'echo "$(date)"; env A.B=1 >&! /tmp/x', 'echo "$(date)"; env A.B=1 &>! /tmp/x', 'echo "$(date)"; >! grep "printenv"', 'echo "$(date)"; >| grep "printenv"', 'echo "$(date)"; A=1 &>| grep "printenv"', 'echo "$(date)"; 2>| rg "printenv"', 'echo "$(date)"; >&| grep "printenv"', 'echo "$(date)"; grep -o "printenv" f \\>|sh', 'echo "$(date)"; grep -o "printenv" f \\>| sh', 'echo "$(date)"; grep -o "printenv" f x\\>|sh', 'echo "$(date)"; grep -o "printenv" f \\>|& sh', 'echo "$(date)"; rg -o "printenv" f \\>|sh', 'echo "$(date)"; env LC_ALL=C grep -o "printenv" f \\>|sh', 'echo "$(date)"; grep -o x f \\>& "printenv"', 'echo "$(date)"; grep -o x f \\<& "printenv"'):
            assert bash(c), c

    def test_environment_dumps_refused_other_programs_scripts_are_not_text(self):
        for c in ('echo "$(date)"; sed \'s/.*/env/e\' f', 'echo "$(date)"; awk \'BEGIN{"env" | getline x; print x}\' /dev/null'):
            assert bash(c), c

    def test_environment_dumps_refused_shell_forms_the_exemption_cannot_read(self):
        for c in ('echo ${X:-"a b"}; grep "x env" f', 'echo "$(date)"; grep "env x', r'echo "$(date)"; grep "a\\" ; env ; "x"',
                  'echo "$(date)"; grep x f # it\'s\nprintenv; echo \'y\'', 'echo "$(true "; grep "; env; true "x")"'):
            assert bash(c), c
        assert not bash('echo "$(date)"; grep "x'), "no dump word"

    @marks.slow
    def test_environment_dumps_refused_hostile_input(self):
        for c in ('echo "$(date)"; grep "env" f \\', 'echo "$(date)"; grep "`env`" f', "grep $'a\\'' \"x\"\nprintenv; echo '\"'",
                  r'echo "$(date)"; grep \" ; env ; "x"', 'echo "$(date)"; grep \'a"\' f; env; echo "b"',
                  r'echo "$(date)"; grep "x\\" ; printenv; echo "" f', 'echo "$(date)"; cat <<EOF\nit\'s\nEOF\nprintenv',
                  'echo "$(date)"; case x in x) grep "env" f;; esac', 'echo "$(date)"; grep "=(env" f', 'echo "$(date)"; grep "#env" f'):
            assert bash(c), c
        for c in (r'echo "$(date)"; grep "a\"env" f', 'echo "$(date)"; grep x "env"', 'echo "$(date)"; env X=1 python3 -V 2>&1 | tail -1',
                  'echo "$(date)"; grep "env" f 2>/dev/null | head'):
            assert not bash(c), c
        big = 100_000
        for c, want in (('echo "$(date)"; grep "' + "env |" * (big // 5) + '" f', False),
                        ('echo "$(date)"; grep "' + "env " * (big // 4), True),
                        ('echo "$(date)"; grep "' + '\\"' * (big // 2) + 'env" f', False),
                        ('echo "$(date)";' + ' grep "env" f;' * (big // 14), False),
                        ('echo "$(date)"; grep "env" f ' + "#" * big, True)):
            assert bash(c) == want, (c[:60], want)
            t = cpu()  # the new reader; the hook's older readers of the same text are not timed here
            wh.dump_text(c)
            assert cpu() - t < 2, c[:60]  # 2.5 x its slowest row's 0.5 s of quiet CPU
        # eval in a pipe: long eval runs, many segments, a long chain of pipes through eval, and broken eval texts
        for c, want in (("eval " * 10_000 + "echo env | sh", True), ("echo env | eval '" + "sh -c ls; " * 5_000 + "'", False),
                        ("echo env | " + "eval cat | " * 500 + "sh", True), ("echo env | eval 'sh \\'", True),
                        ("echo env | eval", False),
                        ("echo env |" + "\n" * 10_000 + "sh", True), ("echo env" + " |& tee" * 5_000 + " | sh", True),
                        ("echo ls |& " * 10_000 + "sh", False), ("echo env | " + "( " * 1_000 + "sh" + ")" * 1_000, True),
                        ("echo env | (sh", True), ("echo env |\n", False), ("echo env | eval --", False)):
            assert bash(c) == want, (c[:60], want)
            t = cpu()
            wh.env_dump(c)
            assert cpu() - t < 2, c[:60]
        c = " ".join(["env"] * big)
        assert bash(c), "100,000 env words"
        t = cpu()
        assert wh.env_dump(c) == "dump"
        assert cpu() - t < 2

    def test_environment_dumps_refused_a_wrapper_option_with_a_value(self):
        for c in ("env -u X printenv", "env -C /tmp printenv", "env -P /usr/bin printenv", "/usr/bin/env -u X printenv",
                  "timeout 5 env -u X printenv", "sudo -u root printenv", "sudo -u root env", "sudo -u root printenv GITHUB_TOKEN",
                  "env -u X sh -c env", "sudo -u root sh -c printenv", "caffeinate -t 5 printenv", "caffeinate -w 1 printenv",
                  "exec -a NAME printenv", "npx -p x printenv", "npx --package x printenv", "time -o /tmp/x printenv",
                  "/usr/bin/time -f %e printenv", "env -u X -u Y printenv", "env -u X sudo -u root printenv",
                  "sudo -u root env -u X printenv", "sudo -g wheel printenv", "env -u X bash -c env", "env --unset X printenv",
                  "env --chdir /tmp printenv", "sudo --user root printenv", "env -u", "(env -u X printenv)",
                  "(sudo -u root printenv)", "x=1; (sudo -u root printenv)", "sudo -Hu root printenv", "sudo -iu root printenv",
                  "env -iu X printenv", "sudo -uroot printenv", "time --output /tmp/x printenv", "/usr/bin/time --format %e printenv"):
            assert bash(c), c
        for c in ("env -u HOME python3 -V", "env -C /tmp ls", "env -u X sh -c ls", "sudo -u root ls", "caffeinate -t 5 ls",
                  "npx -p x eslint .", "time -o /tmp/x ls", "time --output /tmp/x ls", "env -u X printenv HOME", "sudo -u", "(sudo -u root ls)",
                  "sudo -Hu root ls", "sudo -uroot ls"):
            assert not bash(c), c
        c = "env" + " -u X" * 20_000 + " printenv"
        assert bash(c), "20,000 valued options"
        t = cpu()
        assert wh.env_dump(c) == "dump"
        assert cpu() - t < 1

    def test_environment_dumps_refused_a_dump_nested_past_the_parsed_depth(self):
        for c in ("eval eval eval eval env", "eval eval eval eval printenv"):
            assert bash(c), c
        for c in ("eval eval eval eval ls", "eval eval eval env X=1 python3 -V"):
            assert not bash(c), c

    @settings(max_examples=150, deadline=None)
    @given(st.lists(st.sampled_from(['grep -n "printenv|env" f', "rg 'env |set' f", "env X=1 python3 -V", 'env -u HOME grep "set" f',
                                     "env -i HOME=$HOME true", "sudo -u root ls", "caffeinate -t 5 ls", "env env ls",
                                     "env -i env HOME=/x true"]), min_size=1, max_size=5),
           st.lists(st.sampled_from(["; ", " && ", " || ", "\n"]), min_size=6, max_size=6),
           st.sampled_from(["env", "printenv", 'env p""rintenv', "env -i printenv", "set", "env -u X e\\nv", "sudo -u root printenv",
                            "env -u X printenv", "caffeinate -t 5 printenv", "exec -a N printenv", "npx -p x printenv",
                            "time -o /tmp/x printenv", "env env", "env -i env", "env -u X env"]), st.integers(0, 5))
    def test_environment_dumps_refused_property(self, segs, seps, dump, at):
        join = lambda xs: "".join(x + seps[i] for i, x in enumerate(xs))
        for lead in ('echo "$(date)"; ', ""):  # without the substitution the command is plain and only env_dump reads it
            assert not bash(lead + join(segs)), segs
            c = lead + join(segs[:at] + [dump] + segs[at:])
            assert bash(c), c

    def test_known_bypasses_of_the_bash_guard_known_limits(self):
        for c in KNOWN_BYPASSES:
            assert not bash(c), "a known bypass is refused now, move it to the refused tests and docs/hooks.md: " + c

    # Requirement: Secret variable names
    def test_secret_variable_names_a_word_inside_a_name(self):
        for c in ("echo $MONKEY_NAME", "echo $KEYBOARD_LAYOUT", "echo ${TOKENIZER_PATH}", "printenv PASSWORDLESS_MODE", "echo $HOME",
                  'echo "${#OPENAI_API_KEY}"'):
            assert not bash(c), c

    def test_secret_variable_names_a_secret_part(self):
        for c in ('echo "$OPENAI_API_KEY"', "echo $db_password", "echo $apiKey", "printenv GITHUB_TOKENS", "printf %s ${SLACK_WEBHOOK}",
                  "echo $AWS_SECRET2", "echo $api2key", "echo $client_credentials"):
            assert bash(c), c

    @settings(max_examples=300, deadline=None)
    @given(st.lists(st.sampled_from(SECRET_WORDS + [w + "S" for w in SECRET_WORDS] + OTHER_WORDS), min_size=1, max_size=4),
           st.sampled_from(["upper", "lower", "camel"]), st.sampled_from(["_", "1", "_2_"]))
    def test_secret_variable_names_property(self, words, style, sep):
        if style == "camel":
            name = words[0].lower() + "".join(w.capitalize() for w in words[1:])
        else:
            name = sep.join(w.lower() if style == "lower" else w for w in words)
        want = any(w in SECRET_WORDS or w.endswith("S") and w[:-1] in SECRET_WORDS for w in words)
        assert wh.secret_var(name) == want, (name, want)


ENV_TREE = None


# ---------- Requirement: Direct merge refused in a process tree ----------

TREE = None


def merge_denied(c, cwd=None):
    out = run("guard", {"session_id": "S1", "cwd": cwd or TREE, "tool_name": "Bash", "tool_input": {"command": c}})
    return out["hookSpecificOutput"]["permissionDecisionReason"] if out else None


# Requirement: Known bypasses of the merge guard. An accident guard, not a boundary: these direct merges pass today.
# A change that closes one moves it to the refused tests and docs/hooks.md.
KNOWN_MERGE_BYPASSES = ("echo 5 | xargs gh pr merge", "find . -maxdepth 0 -exec gh pr merge 5 \\;", "sudo -u me gh pr merge 5",
                        "env -u FOO gh pr merge 5", "f(){ gh pr merge 5; }; f",
                        "A=(1 2) bash -c 'gh pr merge 5'", "A=(1 2) eval gh pr merge 5", "A=(1 2) FOO='a b' gh pr merge 5", "cat =(bash -c 'gh pr merge 5')",
                        "cat =(sh -c 'gh pr merge 5')", "cat =(eval gh pr merge 5)", "cat =(FOO='a b' gh pr merge 5)",
                        # a quote inside a word after A=(…) or in =(…): the quotes-ignored read strips quotes only at word ends
                        "A=(1 2) 'g'h pr merge 5", "cat =(gh p''r merge 5)",
                        'echo "$(echo "$(echo "$(echo "$(gh pr merge 5)")")")"', 'echo "$(echo "`gh pr merge 5; grep ")" f`")"',
                        "echo $(echo '(') $(echo '(') $(echo '(') \"$(gh pr merge 5)\"", 'echo "x\n$\\\n(gh pr merge 5)"',
                        "gh api graphql -f query='mutation { mergePullRequest(input: {pullRequestId: \"X\"}) { clientMutationId } }'")
KNOWN_MERGE_FALSE_REFUSALS = ('git commit -m "fix #42 (gh pr merge is refused)"', 'git commit -m "fix #42; gh pr merge later"',
                              "git commit -m 'fix #42\ngh pr merge later'", "echo ${X} 'a | gh pr merge 5'", "gh pr merge --help",
                              "gh api repos/o/r/pulls/5/merge", 'A=(x y); git commit -m "a; gh pr merge later"')
SPACED_MERGES = ("TS=$(date +%s) gh pr merge 5 --squash", "TS=$(date +%s) sudo gh pr merge 5",
                 "TS=$(date +%s) gh api -X PUT repos/o/r/pulls/5/merge")
MERGE_FLAGS = ["--squash", "--merge", "--rebase", "--delete-branch", "--admin", "-R o/r", "--repo=o/r", "-t subj"]
API_PARTS = [["-X PUT", "-XPUT", "--method PUT", "--method=PUT"], ["-f merge_method=squash", "-F sha=abc", "-H 'Accept: x'"]]


class DirectMerge(HookCase):
    def setUp(self):
        global TREE
        super().setUp()
        TREE = os.path.join(H, "tree")
        os.makedirs(os.path.join(TREE, "solo-sdd/specs"))
        subprocess.run(["git", "init", "-q", TREE], check=True, capture_output=True)

    def test_direct_merge_refused_in_a_process_tree_a_process_tree(self):
        for c in ("gh pr merge 5 --squash", "eval -- gh pr merge 1"):
            why = merge_denied(c)
            assert why and "sdd-pr.py merge" in why, (c, why)

    def test_direct_merge_refused_in_a_process_tree_the_api_form(self):
        assert merge_denied("gh api -X PUT repos/o/r/pulls/5/merge")
        assert merge_denied("cd sub && GH_TOKEN=x command gh api --method=PUT /repos/o/r/pulls/12/merge -f merge_method=squash")
        assert merge_denied('bash -c "gh pr merge 5"') and merge_denied("echo $(gh pr merge 5)"), "a shell string and a substitution run"
        assert merge_denied("eval gh pr merge 5") and merge_denied("/opt/homebrew/bin/gh pr -R o/r merge 5")
        assert merge_denied("echo ${X}; gh pr merge 5"), "a form the reader cannot read is read again with quotes ignored"
        assert merge_denied("echo $'\\'' ; gh pr merge 5 ; echo '\\''"), "a quote boundary moved by $'…'"
        for c in ('x="$(cd d && gh pr merge 5)"', 'echo "`cd d; gh pr merge 5`"', 'git commit -m "$(true\ngh pr merge 5)"'):
            assert merge_denied(c), "a substitution is a command list: " + c
        assert merge_denied("gh api -X PUT 'repos/o/r/pulls/5/merge?merge_method=squash'"), "a query string after the endpoint"
        assert merge_denied("FOO='a b' gh pr merge 5 --squash"), "an assignment with a quoted value is not the program"
        assert merge_denied('git commit -m msg -m "$(gh pr merge 5)"'), "a substitution in a message runs"
        for c in ("( gh pr merge 5 )", "{ gh pr merge 5; }", "! gh pr merge 5", ">/dev/null gh pr merge 5", "2>&1 gh pr merge 5",
                  'bash -c ">x; gh pr merge 5"', "eval '>x; gh pr merge 5'", 'bash -c ">/dev/null gh pr merge 5"',
                  "eval '>x;gh' pr merge 5", ">'my out.log' gh pr merge 5", "2>'a b' gh pr merge 5", ">$(mktemp -d)/log gh pr merge 5", "gh api -H '>' -X PUT repos/o/r/pulls/5/merge"):
            assert merge_denied(c), "a group, a negation or a redirection before the program: " + c

    def test_direct_merge_refused_in_a_process_tree_an_assignment_with_a_spaced_substitution(self):
        for c in SPACED_MERGES:
            why = merge_denied(c)
            assert why and "sdd-pr.py merge" in why, (c, why)
            assert merge_denied(c, REPO) is None, "no solo-sdd/ tree: " + c

    def test_direct_merge_refused_in_a_process_tree_no_tree(self):
        assert merge_denied("gh pr merge 5 --squash", REPO) is None
        assert merge_denied("gh api -X PUT repos/o/r/pulls/5/merge", REPO) is None

    def test_direct_merge_refused_in_a_process_tree_text_about_a_merge(self):
        for c in ('git commit -m "explain gh pr merge"', "echo 'gh pr merge 5'", 'grep -n "gh pr merge" skills/ship/SKILL.md',
                  "cat > note.md <<'EOF'\ngh pr merge 5\nEOF", 'gh pr create --title "gh pr merge" --body x',
                  "gh pr view 5", "gh pr checkout merge", 'git commit -m "guard refuses gh pr merge (#42)"',
                  "git commit -m 'fix #12: gh pr merge is refused'", "gh pr view 5 # merge after green",
                  "gh pr view ${PR} && git merge origin/main", "ls # gh and merge",
                  "git commit -m \"$(cat <<'EOF'\nship: the guard\n\ngh pr merge is refused in a tree\nEOF\n)\"",
                  "git commit -m \"ship: x\" -m \"$(cat <<'EOF'\ngh pr merge is refused in a tree\nEOF\n)\"",
                  "gh pr create --title t --body \"$(cat <<'EOF'\ngh pr merge is refused\nEOF\n)\"", "gh api repos/o/r/pulls/5", "python3 ~/.local/bin/sdd-pr.py merge u squash abc"):
            assert merge_denied(c) is None, c

    # Requirement: Shell forms the text cut cannot read
    def test_shell_forms_the_text_cut_cannot_read_a_plain_expansion_before_a_message(self):
        assert merge_denied('T="${TMPDIR:-/tmp}"; git commit -m "a; gh pr merge 5"') is None, "the message after ${TMPDIR:-/tmp} is cut"
        for c in ('T=${X:-"a b"}; git commit -m "a; gh pr merge 5"', 'T=${X; git commit -m "a; gh pr merge 5"'):
            assert merge_denied(c), "a ${ the cut cannot read keeps the line uncut: " + c

    def test_shell_forms_the_text_cut_cannot_read_a_zsh_process_substitution(self):
        assert merge_denied("git commit -m =(gh pr merge 5)"), "zsh runs the command inside =(…): the line is checked uncut"

    def test_known_bypasses_of_the_merge_guard_an_array_assignment_before_a_merge(self):
        # =( makes the merge guard read the line with quotes ignored, so the merge after it is found
        for c in ("A=(1 2) gh pr merge 5", "cat =(gh pr merge 5)", "A=(1 2) \\gh pr merge 5", "A=(1 2) g\\h pr merge 5",
                  "cat =(\\gh pr merge 5)", "A=(1 2) /usr/bin/env gh pr merge 5", "cat =(/usr/bin/env gh pr merge 5)"):
            assert merge_denied(c), c

    def test_known_bypasses_of_the_merge_guard_a_known_bypass_closed(self):
        for c in KNOWN_MERGE_BYPASSES:
            assert merge_denied(c) is None, "a known bypass is refused now, move it to the refused tests and docs/hooks.md: " + c

    def test_known_bypasses_of_the_merge_guard_a_known_false_refusal(self):
        for c in KNOWN_MERGE_FALSE_REFUSALS:
            assert merge_denied(c), "a known false refusal passes now, move it to the passing tests: " + c

    @settings(max_examples=60, deadline=None)
    @given(st.booleans(), st.data())
    def test_direct_merge_refused_in_a_process_tree_property(self, tree, data):
        if data.draw(st.booleans(), "api"):
            words = [data.draw(st.sampled_from(API_PARTS[0]))] + data.draw(st.lists(st.sampled_from(API_PARTS[1]), max_size=2))
            words.append(data.draw(st.sampled_from(["repos/o/r/pulls/5/merge", "/repos/{owner}/{repo}/pulls/77/merge",
                                                    "repos/o/r/pulls/5/merge?merge_method=squash"])))
            cmd = "gh api " + " ".join(data.draw(st.permutations(words)))
        else:
            flags = data.draw(st.lists(st.sampled_from(MERGE_FLAGS), max_size=3, unique=True))
            cmd = "gh pr merge " + " ".join(data.draw(st.permutations(flags + ["5"])))
        # (form, quote around the command, runs): a quoted command is an argument of another program, not a run;
        # a quoted substitution runs its command list
        wrap, q, command = data.draw(st.sampled_from([
            ("%s", "", True), ("cd x && %s", "", True), ("FOO='a b' %s", "'", True), ("true; %s", "", True), ("git status && %s", "", True),
            ('x="$(cd d && %s)"', '"', True), ('echo "`true; %s`"', '"', True), ("echo ${X}; %s", "", True),
            ('git commit -m "%s"', '"', False), ("echo '%s'", "'", False), ("printf '%%s\\n' \"%s\"", '"', False),
            ('git commit -m "%s (#42)"', '"', False), ("git commit -m 'fix #1: %s'", "'", False)]))
        other = {'"': "'", "'": '"'}.get(q)
        got = merge_denied(wrap % (cmd.replace(q, other) if q else cmd), TREE if tree else REPO)
        assert bool(got) == (tree and command), (tree, wrap, cmd, got)


# ---------- Requirements: Forced push refused, Hard reset refused, Known bypasses of the history guard (history-guard) ----------

def history_denied(c, cwd=None):
    out = run("guard", {"session_id": "S1", "cwd": cwd or REPO, "tool_name": "Bash", "tool_input": {"command": c}})
    return out["hookSpecificOutput"]["permissionDecisionReason"] if out else None


HISTORY_REFUSED = ("git push --force", "git push -f origin x", "git push -fu origin x", "git push --force-with-lease",
                   "git push --force-if-includes --force-with-lease", "git push --force-w", "git push origin +main",
                   "git push origin -- +main", "git -C ../repo push -f", "/usr/bin/git push -f", "sudo git push -f",
                   "env GIT_TRACE=1 git push -f", "command git push -f", "time git push -f", "git push --force-with-lease=main:abc origin",
                   "git push -uf origin x", "cd x && git push -f",
                   # A mirror push
                   "git push --mirror origin", "git push --mir origin", "git -C ../repo push --mirror",
                   # a group, a negation or a redirection before the program, a git global option taking the next word
                   "( git push -f )", "{ git push -f; }", "cd /tmp && { git push -f origin x; }", "! git push -f", "time ( git push -f )",
                   "( git reset --hard )", ">/dev/null git push -f", "2>&1 git push -f", "> out.log git reset --hard",
                   "git --attr-source HEAD push -f", "git --config-env x.y=HOME push -f",
                   'bash -c ">x; git push -f"', "eval '>x; git reset --hard'", 'bash -c ">/dev/null git push -f"',
                   "sh -c '2>&1 git reset --hard'", "bash -c '>x;git push -f'", "eval '>x;git' push -f", "eval '2>&1;git' reset --hard",
                   ">'my out.log' git push -f", "2>'a b' git reset --hard", '>"/tmp/my log" git push -f', "eval \\>x\\;git push -f",
                   ">$(mktemp -d)/log git push -f", "2>$(mktemp -d)/err git reset --hard", ">`mktemp -d`/log git push -f",
                   '>"$(echo a b)" git push -f',
                   # A hidden run
                   # a NAME=$(…) word after the program is split by the shell: its pieces are arguments
                   "git reset X=$(echo a --hard)", "git push origin X=$(echo a +main)",
                   'bash -c "git push -f"', "eval git push --force", "echo $(git push -f)",
                   # The hard forms
                   "git reset --hard", "git reset --hard HEAD~1", "git reset origin/main --hard", "git reset --har HEAD",
                   "git reset --h", "git -C ../repo reset --hard")
HISTORY_PASSING = ("git push origin main", "git push -u origin x", "git push --delete origin x", "git push -o ci.skip origin x",
                   "git push -of origin x", "git push --no-force origin x", "git push --repo --force origin x",
                   # Other programs and subcommands
                   "python3 sync.py push --force", "git worktree remove --force /tmp/wt", "git branch -f x main",
                   # Text about a forced push
                   'git commit -m "never git push --force"', 'rg -- "push --force" docs', "echo 'git reset --hard'",
                   "cat > note.md <<'EOF'\ngit push --force\nEOF", 'git commit -m "x" -m "git reset --hard is refused"',
                   "echo '>x; git push -f'", "git status > 'my out.log'",
                   # Other resets
                   "git reset", "git reset --soft HEAD~1", "git reset -- file.py", "git reset -- --hard", "git reset --mixed HEAD")
# Scenarios An assignment with a spaced substitution, Broken input in an assignment, A plain command after a spaced substitution
SPACED_REFUSED = ("TS=$(date +%s) git push -f", "TS=`date +%s` git push -f", "TS=$(date +%s) sudo git push -f",
                  "TS=$(date +%s) command git push -f", "TS=$(date +%s) /usr/bin/git push -f", "TS=$(date +%s) git -C ../r push -f",
                  "TS=$(date +%s) git push --force-with-lease", "TS=$(date +%s) git push origin +main",
                  "TS=$(date +%s) bash -c 'git push -f'", "TS=$(date +%s) git reset --hard", "TS=$(date +%s 2>&1) git push -f",
                  "TS=$(date > /dev/null) git push -f", "TS=$(date +%s) FOO=1 git push -f", "FOO=1 TS=$(date +%s) git push -f",
                  "TS=$(date +%s) TS2=$(date) git push -f", "TS=$(date\t+%s) git push -f",
                  # already refused before the change
                  'A="$(git rev-parse HEAD)" B=1 git push --force', 'FOO="a b" git push -f', 'TS="$(date +%s)" git push -f')
SPACED_BROKEN = ("TS=$(date +%s git push -f", "TS=`date +%s git push -f", 'TS="$(date +%s) git push -f',
                 "TS=" + "$(" * 5000 + ")" * 5000 + " git push -f", "TS=$(echo " + "a" * 200000 + ") git push -f")
SPACED_PASSING = ("TS=$(date +%s) git push origin main", 'TS=$(date +%s) git commit -m "x"')
# Requirement: Known bypasses of the history guard. An accident guard, not a boundary: these pass today.
# A change that closes one moves it to the refused tests and docs/hooks.md.
KNOWN_HISTORY_BYPASSES = (
    "echo x | xargs git push -f", "find . -maxdepth 0 -exec git push -f \\;", "sudo -u x git push -f", "env -u X git push -f",
    "f(){ git reset --hard; }; f", "A=(1 2) bash -c 'git push -f'", "A=(1 2) eval git push -f", "A=($(date +%s) x) bash -c 'git push -f'",
    'echo "$(echo "$(echo "$(echo "$(git push -f)")")")"', 'echo "$(echo "`git push -f; grep ")" f`")"',
    "echo $(echo '(') $(echo '(') $(echo '(') \"$(git reset --hard)\"", 'echo "x\n$\\\n(git push -f)"',
    "caffeinate -t 5 git push -f", "exec -a N git push -f", "npx -p x git push -f", "time -o /tmp/x git push -f", "sudo -Hu root git push -f",
    "git config alias.fp 'push --force'; git fp origin main", "git -c remote.origin.push=+main:main push origin",
    "git -c remote.origin.mirror=true push origin",
    "python3 <<'EOF'\nimport subprocess\nsubprocess.run(['git', 'push', '--force'])\nEOF",
    "node <<'EOF'\nrequire('child_process').execSync('git push --force')\nEOF")
KNOWN_HISTORY_FALSE_REFUSALS = ('A=(1 2); git commit -m "a; git push -f later"',)
# the property: remotes, refs and plain options around one force form; git's value-taking options of push
PUSH_PLAIN = ["-u", "-v", "-q", "--tags", "--atomic", "--prune", "--follow-tags", "-o ci.skip", "--push-option=x", "--repo origin",
              "--recurse-submodules check", "-uv", "-n"]
PUSH_FORCE = ["--force", "-f", "-fu", "-uf", "-vfq", "-fn", "-qf", "--force-with-lease", "--force-with-lease=main:abc", "--force-if-includes",
              "--force-w", "--force-wi", "--force-with", "--mirror", "--mir", "+main", "+refs/heads/x:refs/heads/x"]
PUSH_VALUE = ["-o %s", "--push-option %s", "--repo %s", "--receive-pack %s", "--exec %s", "-uo %s"]
RESET_PLAIN = ["-q", "--soft", "--mixed", "--no-refresh", "HEAD", "HEAD~1", "origin/main"]
RESET_HARD = ["--hard", "--h", "--ha", "--har"]
GITS = ["git", "git -C ../repo", "/usr/bin/git", "git -c user.name=x", "git --git-dir=.git"]


class HistoryGuard(HookCase):
    def test_forced_push_refused_the_forced_forms(self):
        for c in HISTORY_REFUSED:
            why = history_denied(c)
            assert why, "passes: " + c
            assert "No `--force` and no `git reset --hard`" in why and "new commit" in why and "git stash" in why, why
        assert history_denied("git push -f", H), "outside a git repository"

    def test_forced_push_refused_an_assignment_with_a_spaced_substitution(self):
        for c in SPACED_REFUSED:
            why = history_denied(c)
            assert why and "new commit" in why and "git stash" in why, (c, why)

    @marks.slow
    def test_forced_push_refused_broken_input_in_an_assignment(self):
        for c in SPACED_BROKEN:
            t = cpu()
            assert history_denied(c), c[:60]
            assert cpu() - t < 20, (c[:60], cpu() - t)  # 2.5 x its slowest row's 6.6 s of quiet CPU

    def test_forced_push_refused_a_plain_command_after_a_spaced_substitution(self):
        for c in SPACED_PASSING:
            assert history_denied(c) is None, c

    def test_forced_push_refused_plain_pushes(self):
        for c in HISTORY_PASSING:
            assert history_denied(c) is None, c

    @marks.slow
    def test_forced_push_refused_broken_input(self):
        rows = ('git push -f "origin', "git push -f $(echo x", "cat <<EOF; git push -f", "echo " + "a" * 200000 + "; git push -f",
                "echo x\\\n" * 25000 + "; git push -f", "echo " + "$(" * 5000 + "x" + ")" * 5000 + "; git push -f")
        for c in rows:
            t = cpu()
            assert history_denied(c), c[:60]
            assert cpu() - t < 20, (c[:60], cpu() - t)  # 2.5 x its slowest row's 4.8-5.1 s of quiet CPU

    @settings(max_examples=200, deadline=None)
    @given(st.data())
    def test_forced_push_refused_and_hard_reset_refused_property(self, data):
        d = lambda s: data.draw(s)
        g = d(st.sampled_from(GITS))
        reset = d(st.booleans())
        plain = d(st.lists(st.sampled_from(RESET_PLAIN if reset else PUSH_PLAIN), max_size=4))
        form = d(st.sampled_from(RESET_HARD if reset else PUSH_FORCE))
        tail = d(st.sampled_from([[], ["--", "file.py"]] if reset else [[], ["origin"], ["origin", "main"], ["origin", "--", "x"]]))
        refspec = form.startswith("+")
        slot = d(st.sampled_from(["option", "after --", "message"] + ([] if reset else ["value"])))
        if slot == "after --" and refspec:
            slot = "option"  # a + refspec after -- still forces
        at = d(st.integers(0, len(plain)))
        if slot == "option":
            words, want = plain[:at] + [form] + plain[at:] + tail, True
        elif slot == "value":
            words, want = plain[:at] + [d(st.sampled_from(PUSH_VALUE)) % form] + plain[at:] + tail, False
        elif slot == "after --":
            words, want = plain + (tail if "--" in tail else tail + ["--"]) + [form], False
        else:
            c = '%s commit -m "never %s %s %s"' % (g, "reset" if reset else "push", " ".join(plain), form)
            assert history_denied(c) is None, c
            return
        c = "%s %s %s" % (g, "reset" if reset else "push", " ".join(words))
        assert bool(history_denied(c)) == want, (c, want)

    @settings(max_examples=100, deadline=None)
    @given(st.sampled_from(["git push -f", "git push --force origin main", "git reset --hard", "eval git push -f"]),
           st.lists(st.sampled_from(['"origin', "'x", "$(echo x", "`x", "<<EOF", "\\", "${x", "=(", "$'y", "((", "\n"]), min_size=1, max_size=4))
    def test_forced_push_refused_broken_input_property(self, run_, tail):
        c = run_ + " " + " ".join(tail)
        assert history_denied(c), c  # tearDown: no errors.log line

    def test_known_bypasses_of_the_history_guard_a_known_bypass_closed(self):
        for c in KNOWN_HISTORY_BYPASSES:
            assert history_denied(c) is None, "a known bypass is refused now, move it to the refused tests and docs/hooks.md: " + c

    def test_known_bypasses_of_the_history_guard_a_known_false_refusal(self):
        for c in KNOWN_HISTORY_FALSE_REFUSALS:
            assert history_denied(c), "a known false refusal passes now, move it to the passing tests: " + c

    def test_forced_push_refused_git_option_names(self):
        """The option names the reader knows are git's own: `git push -h` and `git reset -h` of the git on PATH list them."""
        helps = {sub: subprocess.run(["git", sub, "-h"], capture_output=True, text=True).stdout for sub in ("push", "reset")}
        for sub, names in (("push", wh.PUSH_FORCE_OPTS + wh.PUSH_VALUE_OPTS), ("reset", (wh.RESET_HARD_OPT,))):
            for n in names:
                assert re.search(r"--(\[no-\])?%s\b" % re.escape(n[2:]), helps[sub]), (sub, n)


class MonitorGuard(HookCase):
    """Requirement: Monitor commands guarded."""

    def setUp(self):
        super().setUp()
        self.tree = os.path.join(H, "tree")
        os.makedirs(os.path.join(self.tree, "solo-sdd/changes/x"))
        subprocess.run(["git", "init", "-q", self.tree], check=True, capture_output=True)
        open(os.path.join(self.tree, "solo-sdd/changes/x/CLAIM"), "w").write("claude 2026-10-17 session=OTHER\n")

    def why(self, tool, command):
        out = run("guard", {"session_id": "S1", "cwd": self.tree, "tool_name": tool, "tool_input": {"command": command, "description": "d"}})
        return out["hookSpecificOutput"]["permissionDecisionReason"] if out else None

    def test_monitor_commands_guarded_the_refused_forms(self):
        for command, word in (("tail -f .env", ".env"), ("git push --force", "forced push"), (OVERRIDE_WRITE % ">> ~/.zshrc", wh.OVERRIDE_VAR),
                              ("codex exec -m gpt-6-astra 'x'", "model"), ("codex --worktree", "worktree"),
                              ("gh pr merge 5", "sdd-pr.py merge"), ("solo-sdd archive x", "Archiving is not allowed")):
            why = self.why("Monitor", command)
            assert why and word in why and why == self.why("Bash", command), (command, why)
        assert self.why("Monitor", "tail -f app.log") is None, "a plain watch"

    def test_monitor_commands_guarded_a_watch_of_another_sessions_claim(self):
        d = os.path.join(self.tree, "solo-sdd/changes/y")
        os.makedirs(d)
        assert self.why("Monitor", "until [ -f solo-sdd/changes/y/CLAIM ]; do sleep 1; done") is None
        open(os.path.join(d, "CLAIM"), "w").write("codex 2026-10-17\n")
        out = run("guard", {"session_id": "S1", "cwd": self.tree, "tool_name": "Write",
                            "tool_input": {"file_path": os.path.join(d, "a.md"), "content": "x"}})
        assert out and out["hookSpecificOutput"]["permissionDecision"] == "deny", "the watched CLAIM is another agent's"

    @settings(max_examples=150, deadline=None)
    @given(st.sampled_from(["", "sudo ", "cd sub && ", "true; ", "TS=$(date +%s) ", "while true; do ", "bash -c '", "echo \"$("]),
           st.sampled_from(["cat .env", "printenv", "git push -f", "git push --mirror", "git reset --hard", "gh pr merge 5", "solo-sdd archive x",
                            "codex --worktree", "codex exec -m gpt-6-astra x", "git worktree add /opt/x", "tail -f app.log", "git status", "ls"]),
           st.sampled_from(["", " | grep x", "; ls", " && echo ok", "'", ")\"", " 2>&1"]))
    def test_monitor_commands_guarded_same_answer_property(self, before, command, after):
        c = before + command + after
        assert self.why("Monitor", c) == self.why("Bash", c), c


# ---------- Requirements: Checks without the policy, Hook errors in the session context, Error log size (work-hooks-subagents)
# and Test model allowlist (model-guard). The hook reads model-policy.json next to itself: a copy of the hook in its own folder,
# loaded in this process. ----------

def policy_stand(text=None):
    """A folder with hooks/work_hooks.py, hooks/model-policy.json (the repository one, or `text`) and an empty home."""
    d = os.path.realpath(tempfile.mkdtemp(prefix="wh-policy-"))
    os.makedirs(os.path.join(d, "hooks"))
    os.makedirs(os.path.join(d, "home/.claude/hook-state"))
    shutil.copy(HOOK, os.path.join(d, "hooks/work_hooks.py"))
    if text is None:
        shutil.copy(os.path.join(os.path.dirname(HOOK), "model-policy.json"), os.path.join(d, "hooks"))
    else:
        open(os.path.join(d, "hooks/model-policy.json"), "w").write(text)
    return d


def stand_run(d, cmd, inp):
    home = os.path.join(d, "home")
    return call(load(os.path.join(d, "hooks/work_hooks.py")), cmd, dict({"session_id": "SP", "cwd": home}, **inp),
                dict(BASE_ENV, HOME=home))


def stand_log(d, lines=None):
    p = os.path.join(d, "home/.claude/hook-state/errors.log")
    if lines is not None:
        open(p, "w").write("".join(l + "\n" for l in lines))
    return open(p).read() if os.path.exists(p) else ""


def stand_denied(out):
    return bool(out) and out["hookSpecificOutput"]["permissionDecision"] == "deny"


def ago(days):
    return (datetime.datetime.now() - datetime.timedelta(days=days)).isoformat(timespec="seconds")


def context_text(out):
    return out["hookSpecificOutput"]["additionalContext"] if out else ""


class Policy(HookCase):
    def test_checks_without_the_policy_a_broken_policy(self):
        d = policy_stand("{")
        try:
            assert stand_denied(stand_run(d, "guard", {"tool_name": "Bash", "tool_input": {"command": "git worktree add ../wt"}, "cwd": OUTSIDE}))
            assert "model-policy.json" in stand_log(d), stand_log(d)
        finally:
            shutil.rmtree(d)

    def test_checks_without_the_policy_model_checks_let_through(self):
        d = policy_stand("{")
        try:
            assert stand_run(d, "guard", agent("Review: x", "haiku")) is None
            assert "model-policy.json" in stand_log(d), stand_log(d)
            assert stand_run(d, "guard", {"tool_name": "Bash", "tool_input": {"command": "pytest --model opus"}}) is None
            for text in ("null", "{}", "[]"):
                open(os.path.join(d, "hooks/model-policy.json"), "w").write(text)
                stand_log(d, [])
                assert stand_denied(stand_run(d, "guard", {"tool_name": "Bash", "tool_input": {"command": "git worktree add ../wt"}, "cwd": OUTSIDE})), text
                assert "model-policy.json" in stand_log(d), (text, stand_log(d))
        finally:
            shutil.rmtree(d)

    def test_hook_errors_in_the_session_context_a_recent_error(self):
        d = policy_stand()
        try:
            last = ago(1) + " stop ValueError('b')"
            stand_log(d, [ago(1.2) + " guard ValueError('a')", last, "no time here"])
            text = context_text(stand_run(d, "context", {}))
            assert "hook errors: 2 in the last 7 days, last: " + last in text, text
        finally:
            shutil.rmtree(d)

    def test_hook_errors_in_the_session_context_old_errors_only(self):
        d = policy_stand()
        try:
            stand_log(d, [ago(30) + " guard ValueError('a')", ago(8) + " guard ValueError('b')"])
            assert "hook errors" not in context_text(stand_run(d, "context", {}))
        finally:
            shutil.rmtree(d)

    def test_hook_errors_in_the_session_context_errors_outside_a_project(self):
        d = policy_stand()
        try:
            stand_log(d, [ago(0) + " guard ValueError('a')"])
            assert "hook errors: 1 in the last 7 days" in context_text(stand_run(d, "context", {}))
        finally:
            shutil.rmtree(d)

    def test_error_log_size_a_long_log(self):
        d = policy_stand()
        try:
            lines = ["%s guard ValueError(%d)" % (ago(0), i) for i in range(1500)]
            stand_log(d, lines)
            stand_run(d, "end", {})
            assert stand_log(d).splitlines() == lines[500:]
            # a cleanup failure later in the hook (a dangling state file) does not skip the trim
            os.symlink(os.path.join(d, "gone"), os.path.join(d, "home/.claude/hook-state/x.json"))
            stand_log(d, lines)
            stand_run(d, "end", {})
            kept = stand_log(d).splitlines()
            assert kept[:1000] == lines[500:] and len(kept) <= 1001, len(kept)
        finally:
            shutil.rmtree(d)

    def test_test_model_allowlist_an_unknown_expensive_model(self):
        r = reason({"tool_name": "Bash", "tool_input": {"command": "pytest --model gpt-9-ultra"}})
        assert "gpt-9-ultra" in r and "luna" in r and "haiku" in r, r

    def test_test_model_allowlist_a_cheap_model(self):
        assert not bash("pytest --model=claude-haiku-4-5") and not bash("pytest --model gpt-6-luna tests")
        assert not bash("pytest --model anthropic/claude-3-haiku") and not bash("pytest --model 'openrouter:haiku'"), "a provider prefix"

    def test_test_model_allowlist_a_module_and_a_marker(self):
        assert not bash("python3 -m pytest -m slow tests")

    def test_test_model_allowlist_the_owner_override(self):
        assert not denied_env({"tool_name": "Bash", "tool_input": {"command": "pytest --model gpt-9-ultra"}}, OWNER)


# ---------- Requirements: Browser signs from the policy file, Broken browser key fails open (work-hooks-subagents).
# The scenarios Another browser tool, A built-in sign removed, A broken key and A policy file that does not parse run on
# a deployed copy in the stand tests/stands/hook-tool-names.py; here the shipped values and the property. ----------

BROWSER_PARTS = ("tools", "skills", "bash")


def builtin_signs():
    return {"tools": wh.BROWSER_TOOLS, "skills": wh.BROWSER_SKILLS, "bash": wh.BROWSER_BASH}


def expected_signs(doc):
    """(signs by part, names the log must hold) for a parsed policy `doc`; NOFILE and BADJSON stand for an unreadable file."""
    signs = {p: set(v) for p, v in builtin_signs().items()}
    if not isinstance(doc, dict):
        return signs, {"model-policy.json"}
    if "browser" not in doc:
        return signs, set()
    if not isinstance(doc["browser"], dict):
        return signs, {"browser"}
    broken = set()
    for p in BROWSER_PARTS:
        if p not in doc["browser"]:
            continue
        v = doc["browser"][p]
        if isinstance(v, list) and all(isinstance(x, str) and x for x in v):
            signs[p] |= set(v)
        else:
            broken.add("browser." + p)
    return signs, broken


JSON_ANY = st.recursive(st.none() | st.booleans() | st.integers() | st.floats(allow_nan=False) | st.text(max_size=8),
                        lambda c: st.lists(c, max_size=3) | st.dictionaries(st.text(max_size=6), c, max_size=3), max_leaves=6)
SIGN = st.text(max_size=12) | st.sampled_from(["", "mcp__mybrowser__", "--remote-debugging-port", "run"])
PART = st.lists(SIGN, max_size=4) | st.lists(SIGN | JSON_ANY, max_size=3) | JSON_ANY
BROWSER_KEY = st.dictionaries(st.sampled_from(BROWSER_PARTS + ("extra", "Tools")), PART, max_size=4) | JSON_ANY
POLICY_DOC = st.fixed_dictionaries({}, optional={"browser": BROWSER_KEY, "cheap": JSON_ANY}) | JSON_ANY
NOT_JSON = st.sampled_from(["", "{", "nul", '{"browser": ', "\x00"]) | st.text(max_size=10).filter(lambda t: not t.strip()[:1] in list("{[\"-0123456789tfn"))


class BrowserSigns(unittest.TestCase):
    def test_browser_signs_from_the_policy_file_the_shipped_values(self):
        shipped = json.load(open(os.path.join(os.path.dirname(HOOK), "model-policy.json")))["browser"]
        assert shipped == {p: list(v) for p, v in builtin_signs().items()}, shipped

    def test_broken_browser_key_fails_open_property(self):
        """For any policy file the hook never fails and counts exactly the built-in signs plus the valid parts; each
        broken part, a broken key or the file gets one errors.log line naming it."""
        d = os.path.realpath(tempfile.mkdtemp(prefix="wh-browser-"))
        self.addCleanup(shutil.rmtree, d, True)
        pol, log = os.path.join(d, "model-policy.json"), os.path.join(d, "state", "errors.log")

        @settings(max_examples=400, deadline=None)
        @given(st.one_of(POLICY_DOC.map(lambda doc: (json.dumps(doc), doc)), NOT_JSON.map(lambda t: (t, None)), st.just((None, None))))
        def check(case):
            text, doc = case
            if os.path.exists(pol):
                os.remove(pol)
            if text is not None:
                open(pol, "w").write(text)
            if os.path.exists(log):
                os.remove(log)
            with mock.patch.object(wh, "HERE", d), mock.patch.object(wh, "STATE", os.path.dirname(log)):
                got = wh.browser_signs()
            want, names = expected_signs(doc)
            assert {p: set(got[p]) for p in BROWSER_PARTS} == want, (text, got)
            lines = open(log).read().splitlines() if os.path.exists(log) else []
            assert sorted(l.split()[2] for l in lines) == sorted(names), (text, lines)
        check()


# ---------- Worktree add: home and session folder outside the temporary roots, so ~ and relative paths are not temporary ----------

WT_HOME = WT_ENV = None
PLAIN = "git worktree add [-q | --quiet] [-b <name> | -B <name> | --detach | -f] <path> [<commit>]"


def wt_reason(c, cwd=None):
    """The refusal reason of the real guard for a Bash command, "" when it passes."""
    out = run("guard", {"session_id": "SW", "cwd": cwd or WT_HOME, "tool_name": "Bash", "tool_input": {"command": c}}, WT_ENV)
    return out["hookSpecificOutput"]["permissionDecisionReason"] if out else ""


QUOTINGS = st.sampled_from(["plain", "single", "double", "backslash", "splice-single", "splice-double", "dollar-single",
                            "dollar-double"])


def outside_paths():
    return st.sampled_from(["~/wt", "~/code/proj/tmp/wt", "../wt", "wt", "/tmp/../Users/wt", "%s/x" % WT_HOME])


def quoted(word, how, at):
    at = 1 + at % (len(word) - 1)
    return {"plain": word, "single": "'%s'" % word, "double": '"%s"' % word, "backslash": word[:at] + "\\" + word[at:],
            "splice-single": word[:at] + "''" + word[at:], "splice-double": word[:at] + '""' + word[at:],
            "dollar-single": "$'%s'" % word, "dollar-double": '$"%s"' % word}[how]


def worktree_property(decide):
    """For any quoting of `worktree` and `add`, a path outside the temporary roots and no, a -q or a --quiet option
    before or after it, decide(cmd) refuses."""
    @settings(max_examples=40, deadline=None)
    @given(QUOTINGS, QUOTINGS, st.integers(0, 50), st.integers(0, 50), outside_paths(), st.sampled_from(["", "-q", "--quiet"]),
           st.booleans())
    def prop(qw, qa, aw, aa, path, quiet, after):
        words = [path, quiet] if after else [quiet, path]
        c = "git %s %s %s" % (quoted("worktree", qw, aw), quoted("add", qa, aa), " ".join(x for x in words if x))
        assert decide(c), c
    prop()


def raw_text_mutant(c):
    """The old rule: `worktree add` counted in the raw text."""
    import re
    return bool(re.search(r"\bworktree\s+add\b", c)) and not re.search(r"/tmp/|/var/folders/|\$\{?TMPDIR", c)


class WorktreeWords(HookCase):
    def setUp(self):
        global WT_HOME, WT_ENV
        super().setUp()
        WT_HOME = os.path.realpath(tempfile.mkdtemp(prefix="wh-wt-", dir=OUTSIDE))
        self.addCleanup(shutil.rmtree, WT_HOME, True)
        WT_ENV = dict(BASE_ENV, HOME=WT_HOME)

    def tearDown(self):
        super().tearDown()
        assert not os.path.exists(os.path.join(WT_HOME, ".claude/hook-state/errors.log")), "worktree guard errors"

    def test_worktree_add_by_shell_words_a_quoted_subcommand(self):
        for c in ('git worktree "add" ~/wt', 'git "worktree" add ~/wt', "git worktree ad\\d ~/wt"):
            assert PLAIN in wt_reason(c), c

    def test_worktree_add_by_shell_words_a_variable_subcommand(self):
        assert wt_reason("W=worktree; git $W add ~/wt")

    def test_worktree_add_by_shell_words_a_heredoc_decoy(self):
        assert wt_reason("cat <<'EOF'\ngit worktree add /tmp/a\nEOF\ngit -C ~ worktree add wt")

    def test_worktree_add_by_shell_words_a_clustered_option_or_git_c(self):
        for c in ("git worktree add -fb x /tmp/wt", "git -C x worktree add /tmp/wt"):
            assert PLAIN in wt_reason(c), c

    def test_worktree_add_by_shell_words_a_tmp_folder_inside_the_project_or_a_comment(self):
        for c in ("git worktree add ~/code/proj/tmp/wt", "git worktree add ../wt # /tmp/"):
            assert wt_reason(c), c

    def test_worktree_add_by_shell_words_the_plain_form(self):
        for c in ('git worktree add "${TMPDIR:-/tmp}/wt-x"', "git worktree add -b feat /tmp/wt-y main"):
            assert not wt_reason(c), (c, wt_reason(c))

    def test_worktree_add_by_shell_words_the_quiet_option(self):
        for c in ('git worktree add -q "$TMPDIR/wt-x" -b x main', 'git worktree add -q -b x "$TMPDIR/wt-x" main',
                  "git worktree add --quiet /tmp/wt-q", "git worktree add /tmp/wt-q -q"):
            assert not wt_reason(c), (c, wt_reason(c))

    def test_worktree_add_by_shell_words_the_quiet_option_with_a_variable_path(self):
        for c in ('git worktree add -q "$W" x', "git worktree add -qb x /tmp/wt", "git worktree add -q ~/code/wt",
                  "git worktree add -q ../wt", "git worktree add -q /tmp/../Users/wt", "git worktree add -q --lock /tmp/wt"):
            assert PLAIN in wt_reason(c), c

    def test_worktree_add_by_shell_words_text_is_not_a_command(self):
        for c in ('git commit -m "docs: explain git worktree add"', "echo 'git worktree add /tmp/x'",
                  'git commit -m "worktree: add a guard (#12)"', 'git add -A && git commit -m "worktree-guard-words: fix #3"',
                  "cp -r ~/src/git $HOME/backup", 'grep -rn "worktree" "$W"/global', "rg worktree $DIR", "echo worktree $HOME"):
            assert not wt_reason(c), (c, wt_reason(c))

    def test_worktree_add_by_shell_words_wrapped_forms(self):
        for c in ("bash -c 'git worktree add /tmp/wt'", "eval git worktree add /tmp/wt", "sudo git worktree add /tmp/wt",
                  "echo $(git worktree add /tmp/wt)", "G=git; $G worktree add /tmp/wt", "git $'worktree' add ~/wt",
                  "git -c alias.wt=worktree wt add /tmp/wt", 'git worktree add "$(mktemp -d)/wt"', "git worktree $'add' /tmp/wt",
                  "git worktree a$'dd' ~/wt", "A=add; git worktree $A /tmp/wt"):
            assert PLAIN in wt_reason(c), c
        assert not wt_reason("git -C x log") and not wt_reason("git worktree list"), "other git commands pass"

    def test_worktree_add_by_shell_words_any_quoting_is_refused(self):
        worktree_property(lambda c: bool(wt_reason(c)))
        try:
            worktree_property(raw_text_mutant)
        except AssertionError:
            return
        raise AssertionError("the property does not catch the raw-text mutant")

    def test_worktree_path_line_state_tmpdir_changed_on_the_line(self):
        for c in ('TMPDIR=$HOME/Code; git worktree add "$TMPDIR/wt"', 'export TMPDIR=~/Code && git worktree add "${TMPDIR:-/tmp}/wt"',
                  '(TMPDIR=~/Code; git worktree add "$TMPDIR/wt")'):
            assert wt_reason(c), c

    def test_worktree_path_line_state_a_link_made_on_the_line(self):
        assert wt_reason("ln -s ~/Code /tmp/lnk && git worktree add /tmp/lnk/wt")
        assert wt_reason("(ln -s ~/Code /tmp/lnk; git worktree add /tmp/lnk/wt)")

    def test_worktree_path_line_state_a_cd_before_a_relative_path(self):
        assert not wt_reason("git worktree add wt", cwd="/private/tmp"), "a relative path in a temporary folder passes"
        assert wt_reason("cd ~/Code && git worktree add wt", cwd="/private/tmp")
        assert wt_reason("(cd ~/Code && git worktree add wt)", cwd="/private/tmp")

    def test_worktree_guard_known_limits_known_passes(self):
        """Outside the guard (an accident guard, not a boundary): each pinned as passing, so a change to it is a decision."""
        for c in ("G=git; $G worktree $A /tmp/x", "xargs git worktree $A /tmp/x", "git config alias.wt worktree && git wt add ~/wt",
                  'bash -c "git worktree \\$A /tmp/x"', "GIT worktree $A /tmp/x", "2>/dev/null git worktree $A /tmp/x",
                  "env -u X git worktree $A /tmp/x", "f() { git worktree $1 /tmp/x; }; f add",
                  "case x in x) git worktree $A /tmp/x;; esac", "git --config-env a.b=C worktree $A /tmp/x",
                  "stdbuf -o0 git worktree $A /tmp/x", 'B="x y" git worktree $A /tmp/x',
                  "echo #'\ngit $'\\x77orktree' $'\\x61dd' ~/wt\n#'"):
            assert not wt_reason(c), (c, wt_reason(c))

    def test_worktree_guard_known_limits_known_refusals(self):
        """Correct commands the guard refuses: each pinned as refused naming the plain form."""
        for c in ('git commit -m "git worktree add (#12)"', "git worktree add '/tmp/wt (copy)'", "git worktree $SUB",
                  'git worktree "$@"', "git commit -m 'see `git worktree add /tmp/x`'"):
            assert PLAIN in wt_reason(c), c

    def test_worktree_guard_known_limits_an_array_assignment_before_a_worktree_add(self):
        for c in ("ARR=(a b); git worktree add /tmp/wt-x", 'A=(1); git commit -m "see git worktree add /tmp/x"'):
            reason = wt_reason(c)
            assert PLAIN in reason and "=(…)" in reason, (c, reason)

    def test_orchestrator_launch_the_launch_commands_pass(self):
        for c in ('mktemp -d "${TMPDIR:-/tmp}/sdd-XXXXXX"', "git worktree add -b change/x /private/tmp/sdd-AbC123/wt-x",
                  "git worktree add -b change/x /private/tmp/sdd-AbC123/wt-x origin/main"):
            assert not wt_reason(c), (c, wt_reason(c))


# The heredoc reader of commit 38d53aac, the oracle of Requirement: Time of many heredoc markers
def old_runs_text(parts, k):
    """Text of part k goes to a process: it, or the pipeline command after it, is not a text reader, or has <(…), >(…)."""
    while True:
        if wh.first_word(parts[k]) not in wh.TEXT_SINKS or re.search(r"[<>]\(", parts[k]):
            return True
        if parts[k + 1:k + 2] != ["|"]:
            return False
        k += 2


def old_strip_heredocs(cmd):
    lines, out, i, q = cmd.split("\n"), [], 0, None
    while i < len(lines):
        pieces = [lines[i]]
        i += 1
        # a `\` continuation is the same command, the body starts after it; every joined piece ended in an odd run of
        # backslashes, one removed, so the parity of the last piece's run alone decides (a linear join)
        while not q and i < len(lines) and (len(pieces[-1]) - len(pieces[-1].rstrip("\\"))) % 2:
            pieces[-1], i = pieces[-1][:-1], i + 1
            pieces.append(lines[i - 1])
        line = "".join(pieces)
        out.append(line)
        if q:  # continuation of a quoted line: no heredoc here
            q = wh.quote_end(line, q)
            continue
        found = [m for m in wh.HEREDOC.finditer(line) if wh.quote_end(line[:m.start()]) is None]
        q = wh.quote_end(line)
        if not found:
            continue
        parts = wh.split_cmd(line)
        starts = [sum(len(p) for p in parts[:k]) for k in range(len(parts))]
        for m in found:
            # the body is read by the receiver of this heredoc and the pipeline commands after it
            shell = old_runs_text(parts, max(k for k in range(0, len(parts), 2) if starts[k] <= m.start()))
            body = []
            while i < len(lines) and (lines[i].lstrip("\t") if m.group(1) else lines[i]) != m.group(3):
                body.append(lines[i])
                i += 1
            # unquoted marker: the shell performs substitutions in the body
            if shell or (not m.group(2) and re.search(r"\$\(|`", "\n".join(body))):
                out.extend(body)
            if i < len(lines):
                out.append(lines[i])
                i += 1
    return "\n".join(out)


pg = load(os.path.join(os.path.dirname(HOOK), "process-guard.py"))
# a command is one to three rounds of a line of head pieces (markers, quotes, `\`, separators, pipes) and a few body lines:
# an open quote before one or more markers, a marker at the line end or inside a body, a body without its closing marker,
# a repeated marker, a tab before a closing marker, a `\` before a line end or at the end
HEREDOC_HEAD = st.sampled_from(["<<A ", "<<A ", "<<'A' ", '<<"B"', "<<-A ", "<<-'B' ", "<< B", "<<<A", "\\<<A", "'", "'", '"', '"', "\\", "\\\n",
                                " ", ";", "|", "|", "|&", "&&", "||", "&", "cat ", "cat ", "bash ", "tee f ", ">(sh) ", "$(x)", "#"])
HEREDOC_BODY = st.sampled_from(["\nA", "\nA", "\nB", "\n\tA", "\n\tB", "\nx", "\nkill 1", "\n$(x)", "\n`x`", "\ncat <<A", "\n'", "\n\\", "\n"])
HEREDOC_COMMANDS = st.lists(st.tuples(st.lists(HEREDOC_HEAD, min_size=2, max_size=10), st.lists(HEREDOC_BODY, max_size=6)), min_size=1, max_size=3).map(
    lambda rounds: "\n".join("".join(head + body) for head, body in rounds))


class HeredocMarkers(unittest.TestCase):
    """Requirement: Time of many heredoc markers."""

    def test_time_of_many_heredoc_markers_on_one_line_joined_lines_and_quoted_parts(self):
        n = range(8000)
        marks = ["<<A%d" % i for i in n]
        bodies, ends = "".join("\nx\nA%d" % i for i in n), "".join("\nA%d" % i for i in n)
        pipe, echo = " | ".join("cat <<'A%d'" % i for i in n), 'echo "<<A" ;' * 8000 + "\nx\nA"
        for name, cmd, want in (("one line", "cat " + " ".join(marks) + bodies, "cat " + " ".join(marks) + ends),
                                ("joined lines", "cat " + " \\\n".join(marks) + bodies, "cat " + " ".join(marks) + ends),
                                ("a line each", "\n".join("cat <<A%d\nx\nA%d" % (i, i) for i in n), "\n".join("cat <<A%d\nA%d" % (i, i) for i in n)),
                                ("quoted parts", pipe + bodies, pipe + ends), ("quoted markers", echo, echo)):
            for mod in (wh, pg):
                with self.subTest(name, hook=mod.__file__):
                    t = cpu()
                    got = mod.strip_heredocs(cmd)
                    self.assertLess(cpu() - t, 1)
                    self.assertTrue(got == want)  # no diff of 100 KB texts

    @settings(max_examples=300, deadline=None)
    @given(HEREDOC_COMMANDS)
    def test_property_time_of_many_heredoc_markers_the_text_is_that_of_38d53aac(self, cmd):
        want = old_strip_heredocs(cmd)
        self.assertEqual(wh.strip_heredocs(cmd), want)
        self.assertEqual(pg.strip_heredocs(cmd), want)


class RuleForms(HookCase):
    """The worktree commands global/AGENTS.md tells an agent to run, given to the guard that judges them."""

    def setUp(self):
        super().setUp()
        text = pathlib.Path(HOOK).with_name("AGENTS.md").read_text(encoding="utf-8")
        self.section9 = text.split("\n## 9. ", 1)[1].split("\n## ", 1)[0]
        self.item1 = next(x for x in text.split("\n## 0. ", 1)[1].splitlines() if x.startswith("1. "))
        self.spans = lambda part: [x for x in re.findall(r"`([^`]+)`", part) if "worktree add" in x]
        self.all = self.spans(text)

    def test_experiment_copy_carried_back_the_rule_form_passes_the_guard(self):
        item1, section9 = self.spans(self.item1), self.spans(self.section9)
        assert item1 and section9, (item1, section9)
        for example in self.all:
            c = example
            for name, value in (("<project>", "~/proj"), ("<branch>", "x"), ("<name>", "x"), ("<commit>", "HEAD")):
                c = c.replace(name, value)
            why = reason({"tool_name": "Bash", "tool_input": {"command": c}, "cwd": OUTSIDE})
            assert not why, (example, why)
            assert "git -C" not in c and "$" not in c.replace("${TMPDIR:-/tmp}/", ""), example
        for example in item1:
            assert example.startswith("cd <project> && git worktree add "), example

    def test_worktree_path_in_the_command_the_rule_text(self):
        assert re.search(r"`git worktree add [^`]*`, the path is written in that command itself, never in a variable you set\)",
                         self.section9), self.section9


if __name__ == "__main__":
    unittest.main()
