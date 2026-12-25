#!/usr/bin/env python3
"""Stand of change fix-guard-text-not-plain: the real guard hook by its entry point (`work_hooks.py guard`, a PreToolUse
JSON on stdin) in a temporary home, first from a temporary worktree of the base commit 38f61c4, then from this tree, on
the rows of tests/test_work_hooks.py. The temporary home and worktree are removed by the stand."""
import json
import os
import pathlib
import subprocess
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[2]
PY = "/usr/bin/python3"
BASE = "38f61c4"
sys.path.insert(0, str(REPO / "tests"))
from test_work_hooks import TEXT_PASSES, TEXT_REFUSED  # noqa: E402

checks = []


def guard(tree, home, cmd):
    """The hook's answer: '' when the command passes, else the deny reason."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "SOLO_SDD"))}
    event = {"session_id": "stand", "cwd": home, "tool_name": "Bash", "tool_input": {"command": cmd}}
    r = subprocess.run([PY, os.path.join(tree, "global/work_hooks.py"), "guard"], input=json.dumps(event), capture_output=True,
                       text=True, env=dict(env, HOME=home), cwd=home, timeout=30)
    out = r.stdout.strip()
    return json.loads(out)["hookSpecificOutput"]["permissionDecisionReason"] if out else ""


def secret(why):
    return why.startswith(("The command reads .env", "The command prints the whole environment"))


with tempfile.TemporaryDirectory(prefix="gtnp-") as tmp:
    home, base = os.path.join(tmp, "home"), os.path.join(tmp, "base")
    os.makedirs(home)
    subprocess.run(["git", "-C", str(REPO), "worktree", "add", "-q", "--detach", base, BASE], check=True, capture_output=True)
    try:
        checks += [("base %s refuses: %r" % (BASE, c), secret(guard(base, home, c))) for c in TEXT_PASSES]
    finally:
        subprocess.run(["git", "-C", str(REPO), "worktree", "remove", "--force", base], capture_output=True)
    checks += [("this tree passes: %r" % c, guard(str(REPO), home, c) == "") for c in TEXT_PASSES]
    checks += [("this tree refuses: %r" % c, secret(guard(str(REPO), home, c))) for c in TEXT_REFUSED]

for name, good in checks:
    print(("ok   " if good else "FAIL ") + name)
fails = sum(not g for _, g in checks)
print("guard-text-not-plain: %d of %d checks passed" % (len(checks) - fails, len(checks)))
sys.exit(1 if fails else 0)
