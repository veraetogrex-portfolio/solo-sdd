#!/usr/bin/python3
"""Live scenario of change fix-guard-spaced-assignment, steps 1-3.

The real hook as Claude Code starts it: `/usr/bin/python3 <hook> guard` with a PreToolUse JSON on stdin, `cwd` a
temporary git repository with a `solo-sdd/` tree, HOME a temporary folder. The base hook runs from a temporary worktree of
commit 898911e (the branch's base), the branch hook from this repository. The hook only reads the command.
Run from the repository root: python3 tests/stands/guard-spaced-assignment.py. The temporary folder and the worktree are
removed; the last line is the summary."""
import json, os, pathlib, shutil, subprocess, tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
PY = "/usr/bin/python3"
BASE = "898911e"
SPACED = ("TS=$(date +%s) git push -f", "TS=$(date +%s) git reset --hard", "TS=$(date +%s) gh pr merge 5 --squash")
REFUSED = SPACED + ("TS=$(date +%s) sudo git push -f", "TS=$(date +%s git push -f")
PASSING = ("TS=$(date +%s) git push origin main", 'TS=$(date +%s) git commit -m "x"')
results = []


def step(name, good, rows):
    results.append(good)
    print("%s %s: %s" % ("ok " if good else "FAILED", name, "; ".join("%s -> %s" % (c, "deny" if r else "passes") for c, r in rows)))


tmp = tempfile.mkdtemp(prefix="guard-spaced-")
base = os.path.join(tmp, "wt-base-" + BASE)
try:
    home, repo = os.path.join(tmp, "home"), os.path.join(tmp, "repo")
    os.makedirs(os.path.join(home, ".claude"))
    os.makedirs(os.path.join(repo, "solo-sdd"))
    subprocess.run(["git", "init", "-q", repo], check=True, capture_output=True, stdin=subprocess.DEVNULL)
    subprocess.run(["git", "worktree", "add", "-q", "--detach", base, BASE], cwd=ROOT, check=True, capture_output=True,
                   stdin=subprocess.DEVNULL)
    env = dict(os.environ, HOME=home, PATH="/usr/bin:/bin")
    env.pop("SOLO_SDD_EXPENSIVE_OK", None)

    def guard(hook_root, command):
        inp = {"session_id": "stand", "cwd": repo, "tool_name": "Bash", "tool_input": {"command": command}}
        p = subprocess.run([PY, os.path.join(hook_root, "global/work_hooks.py"), "guard"], input=json.dumps(inp), env=env,
                           capture_output=True, text=True, timeout=60)
        out = json.loads(p.stdout)["hookSpecificOutput"] if p.returncode == 0 and p.stdout.strip() else {}
        return out.get("permissionDecisionReason") if out.get("permissionDecision") == "deny" else None

    on_base = [(c, guard(base, c)) for c in SPACED]
    step("1 base " + BASE + " passes", all(r is None for _, r in on_base), on_base)
    on_branch = [(c, guard(str(ROOT), c)) for c in REFUSED]
    named = all(r and ("sdd-pr.py merge" in r if " gh " in c else "new commit" in r and "git stash" in r) for c, r in on_branch)
    step("2 branch refuses, naming sdd-pr.py merge or the rule", named, on_branch)
    plain = [(c, guard(str(ROOT), c)) for c in PASSING]
    step("3 branch passes", all(r is None for _, r in plain), plain)
    log = os.path.join(home, ".claude/hook-state/errors.log")
    results.append(not os.path.exists(log))
    print("%s hook errors: %s" % ("ok " if results[-1] else "FAILED", open(log).read()[-300:] if results[-1] is False else "none"))
finally:
    subprocess.run(["git", "worktree", "remove", "--force", base], cwd=ROOT, capture_output=True, stdin=subprocess.DEVNULL)
    shutil.rmtree(tmp, True)

print("guard-spaced-assignment stand: %d of %d steps ok%s" % (sum(results), len(results), "" if all(results) and results else ", FAILED"))
