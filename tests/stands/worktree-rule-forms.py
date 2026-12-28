#!/usr/bin/python3
"""Live scenario of change fix-worktree-rule-forms: the worktree line of the deployed global rules through the installed `guard`.

In a temporary HOME `solo-sdd install --hooks --global-rules` of this tree lays out the rules and the hooks. The line that item 1 of
section 0 names is read from the deployed AGENTS.md, filled with a fixture project, judged from another folder by the
`guard` entry of the deployed settings, as Claude Code starts it, and run; an edit is committed in the copy and the copy
removed. The two forms agents used before are refused. Run from the repository root:
/usr/bin/python3 tests/stands/worktree-rule-forms.py. The temporary folder is removed; the last line is the summary."""
import json, os, pathlib, re, shutil, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
results = []


def step(name, good, detail):
    results.append(bool(good))
    print("%s %s: %s" % ("ok " if good else "FAILED", name, detail))


tmp = os.path.realpath(tempfile.mkdtemp(prefix="worktree-rule-forms-"))
try:
    home, repo, other, temp = (os.path.join(tmp, d) for d in ("home", "fixture", "other", "t"))
    for d in (os.path.join(home, ".claude"), repo, other, temp):
        os.makedirs(d)
    env = {"HOME": home, "PATH": "/usr/bin:/bin", "TMPDIR": temp, "SOLO_SDD_NO_UPDATE_CHECK": "1", "GIT_CONFIG_NOSYSTEM": "1"}
    for who in ("AUTHOR", "COMMITTER"):
        env.update({"GIT_%s_NAME" % who: "t", "GIT_%s_EMAIL" % who: "t@t"})

    def call(args, cwd=repo, inp=""):
        return subprocess.run(args, cwd=cwd, env=env, input=inp, capture_output=True, text=True, timeout=300)

    def git(*args, cwd=repo):
        r = call(["git", *args], cwd)
        if r.returncode:
            raise SystemExit("FAILED git %s: %s" % (" ".join(args), r.stderr))
        return r.stdout

    git("init", "-q")
    git("commit", "-q", "--allow-empty", "-m", "base")
    r = call([sys.executable, "-m", "solo_sdd", "install", "--hooks", "--global-rules"], ROOT)
    if r.returncode:
        raise SystemExit("FAILED install --hooks: exit %d\n%s" % (r.returncode, (r.stdout + r.stderr)[-600:]))
    entries = json.loads(pathlib.Path(home, ".claude/settings.json").read_text())["hooks"]["PreToolUse"]
    guard = [h["command"] for g in entries for h in g["hooks"] if h["command"].endswith('"$f" guard')]
    step("installed guard", len(guard) == 1, "%d entry" % len(guard))

    def refusal(command):
        """The installed guard's refusal reason for a Bash call made from another folder, "" when it passes."""
        r = call(["sh", "-c", guard[0]], other, json.dumps({"session_id": "stand", "cwd": other, "hook_event_name": "PreToolUse",
                 "tool_name": "Bash", "tool_use_id": "t1", "tool_input": {"command": command}}))
        if r.returncode:
            return "hook exit %d: %s" % (r.returncode, r.stderr)
        return json.loads(r.stdout)["hookSpecificOutput"].get("permissionDecisionReason", "") if r.stdout.strip() else ""

    rules = pathlib.Path(home, ".claude/CLAUDE.md").read_text(encoding="utf-8")
    item = next(x for x in rules.split("\n## 0. ", 1)[1].splitlines() if x.startswith("1. "))
    lines = [x for x in re.findall(r"`([^`]+)`", item) if "worktree add" in x]
    step("rule line", len(lines) == 1, " | ".join(lines))
    line = lines[0]
    for name, value in (("<project>", repo), ("<branch>", "x"), ("<name>", "x"), ("<commit>", "HEAD")):
        line = line.replace(name, value)
    why = refusal(line)
    step("guard passes the rule line", not why, why or "no refusal")
    r = call(["sh", "-c", line], other)
    copy = os.path.join(temp, "wt-x")
    step("the copy is made", r.returncode == 0 and copy in git("worktree", "list"), r.stderr.strip().splitlines()[-1:] or "in git worktree list")
    pathlib.Path(copy, "edit.txt").write_text("edit\n")
    git("add", "edit.txt", cwd=copy)
    git("commit", "-q", "-m", "edit", cwd=copy)
    git("worktree", "remove", copy)
    step("the copy is removed, the commit stays", copy not in git("worktree", "list") and not os.path.exists(copy)
         and git("log", "-1", "--format=%s", "x").strip() == "edit", "branch x holds the edit")
    for form, word in (('git -C %s worktree add "${TMPDIR:-/tmp}/wt-y"' % repo, "not a plain git worktree add"),
                       ('W="${TMPDIR:-/tmp}/wt-y" && git worktree add -q -b y "$W" HEAD', "the path $W holds an expansion")):
        why = refusal(form)
        step("guard refuses the former form", word in why, word)
    step("errors.log", not os.path.exists(os.path.join(home, ".claude/hook-state/errors.log")), "empty")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
good = all(results)
print("worktree-rule-forms: " + ("all checks passed" if good else "%d of %d checks failed" % (results.count(False), len(results))))
sys.exit(0 if good else 1)
