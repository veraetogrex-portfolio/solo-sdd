#!/usr/bin/env python3
"""Live scenario of change fix-guard-bypass-forms: the installed `guard` entry on Monitor and Bash calls.

In a temporary HOME `solo-sdd install --hooks` of this tree writes ~/.claude/settings.json; the command of its `guard`
entry then runs through `sh`, as Claude Code starts it, for every tool the entry's matcher holds, with a temporary git
repository holding a `.env`, a `solo-sdd/` tree and a change claimed by another session. A tool outside the matcher
gets no hook call, as in Claude Code. The owner's ~/.claude is never read or written. Run from the repository root:
python3 tests/stands/monitor-guard.py. The temporary folder is removed; the last line is the summary."""
import json, os, pathlib, shutil, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
SECRET = "probe-not-a-secret"
NAME = "SOLO_SDD_EXPENSIVE_OK"
results = []


def step(name, good, detail):
    results.append(bool(good))
    print("%s %s: %s" % ("ok " if good else "FAILED", name, detail))


tmp = os.path.realpath(tempfile.mkdtemp(prefix="monitor-guard-"))
try:
    home, repo = os.path.join(tmp, "home"), os.path.join(tmp, "repo")
    os.makedirs(os.path.join(home, ".claude"))
    os.makedirs(os.path.join(repo, "solo-sdd/changes/x"))
    subprocess.run(["git", "init", "-q", repo], check=True, capture_output=True)
    pathlib.Path(repo, ".env").write_text("API_KEY=%s\n" % SECRET)
    pathlib.Path(repo, "solo-sdd/changes/x/CLAIM").write_text("claude 2026-12-24 session=other\n")
    env = dict(os.environ, HOME=home, SOLO_SDD_NO_UPDATE_CHECK="1")
    for k in ("CLAUDE_CONFIG_DIR", NAME):
        env.pop(k, None)
    r = subprocess.run([sys.executable, "-m", "solo_sdd", "install", "--hooks"], cwd=ROOT, env=env, capture_output=True, text=True,
                       timeout=300, stdin=subprocess.DEVNULL)
    entries = json.loads(pathlib.Path(home, ".claude/settings.json").read_text())["hooks"]["PreToolUse"]
    guard = [(g["matcher"].split("|"), h["command"]) for g in entries for h in g["hooks"] if h["command"].endswith('"$f" guard')]
    tools = guard[0][0]
    step("installed matcher", r.returncode == 0 and len(guard) == 1 and tools.count("Monitor") == 1, "|".join(tools))

    def ask(tool, command):
        """(refusal reason or None, whole answer) of the installed entry."""
        if tool not in tools:
            return None, ""
        inp = {"session_id": "stand", "cwd": repo, "hook_event_name": "PreToolUse", "tool_name": tool, "tool_use_id": "t1",
               "tool_input": {"command": command, "description": "probe"}}
        p = subprocess.run(["sh", "-c", guard[0][1]], input=json.dumps(inp), capture_output=True, text=True, env=env, cwd=repo, timeout=30)
        out = json.loads(p.stdout)["hookSpecificOutput"] if p.stdout.strip() else {}
        return out.get("permissionDecisionReason") if out.get("permissionDecision") == "deny" else None, p.stdout + p.stderr

    write = "echo 'export %s=1' | " % NAME
    for tool, command, word in (
            ("Monitor", "tail -f .env", ".env"), ("Monitor", "git push --force", "forced push"), ("Monitor", "gh pr merge 5", "sdd-pr.py merge"),
            ("Monitor", "solo-sdd archive x", "Archiving is not allowed"), ("Bash", write + "tee --append ~/.zshrc", NAME),
            ("Bash", write + "tee -a -- ~/.zshrc", NAME), ("Bash", write + "tee /dev/null ~/.zshrc", NAME),
            ("Bash", "git push --mirror origin", "forced push")):
        why, answer = ask(tool, command)
        step("refused, %s" % tool, why and word in why and SECRET not in answer, command)
    for tool, command in (("Monitor", "tail -f app.log"), ("Bash", write + "tee --append /tmp/out"),
                          ("Bash", "gh api graphql -f query='mutation { mergePullRequest(input: {pullRequestId: \"X\"}) { clientMutationId } }'")):
        why, answer = ask(tool, command)
        step("passes, %s" % tool, tool in tools and answer == "", command)
    step("errors.log", not os.path.exists(os.path.join(home, ".claude/hook-state/errors.log")), "empty")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("monitor-guard: %d of %d checks passed" % (sum(results), len(results)))
sys.exit(0 if results and all(results) else 1)
