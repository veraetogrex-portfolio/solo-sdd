#!/usr/bin/env python3
"""Stand of change fix-env-word-backtrack: the real guard hook by its entry point (`work_hooks.py guard`, a PreToolUse JSON on
stdin, cwd the repository) on long tokens, timed, first from a temporary worktree of the base commit 069a8d5, then from this
tree, and the secret check alone (`guard_secrets_bash`) of this tree. The long commands are built here, so no shell command
holds them. The temporary home and worktree are removed by the stand."""
import contextlib
import importlib.util
import io
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time

REPO = pathlib.Path(__file__).resolve().parents[2]
PY = "/usr/bin/python3"
BASE = "069a8d5"
E = ".env"
READ, ADD = "The command reads .env", "Do not add .env to git"
LONG = [("echo " + "$(" * 20_000, ""), ("$a" * 40_000 + "; cat " + E, READ), ("git add " + "$(" * 20_000, ""),
        ("echo " + "$(" * 20_000 + E, READ), ("git add " + "$(" * 20_000 + E, ADD), ("cat " + "x.env.x" * 5_715, "")]
NAMES = ["cat " + E, "cp %s /tmp/e" % E, "test -f " + E, "cat .env.example", "git add .ENV", "git add %s/" % E]
for c in ("cat x=" + E, "cat (%s)" % E, "cat $" + E, "cat ${X}/" + E, "cat a/b/.env.local", "cat a.env.local", "cat .env.example"):
    NAMES += [c, "echo ${X}; " + c]
checks = []


def guard(tree, home, cmd):
    """(seconds, the deny reason or '' when the command passes, or None when no answer came within 12 s)."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "SOLO_SDD"))}
    event = {"session_id": "stand", "cwd": str(REPO), "tool_name": "Bash", "tool_input": {"command": cmd}}
    t = time.monotonic()
    try:
        r = subprocess.run([PY, os.path.join(tree, "global/work_hooks.py"), "guard"], input=json.dumps(event), capture_output=True,
                           text=True, env=dict(env, HOME=home), cwd=str(REPO), timeout=12)
    except subprocess.TimeoutExpired:
        return time.monotonic() - t, None
    out = r.stdout.strip()
    return time.monotonic() - t, json.loads(out)["hookSpecificOutput"]["permissionDecisionReason"] if out else ""


def short(c):
    return c if len(c) < 40 else "%s...%s (%d chars)" % (c[:12], c[-12:], len(c))


with tempfile.TemporaryDirectory(prefix="ewb-") as tmp:
    home, base = os.path.join(tmp, "home"), os.path.join(tmp, "base")
    os.makedirs(home)
    subprocess.run(["git", "-C", str(REPO), "worktree", "add", "-q", "--detach", base, BASE], check=True, capture_output=True)
    try:
        took, why = guard(base, home, "echo " + "$(" * 2_000)
        checks.append(("base %s answers echo + 2,000 $( in %.2f s: %r" % (BASE, took, why), why is not None))
        took, why = guard(base, home, "git add " + "$(" * 20_000)
        checks.append(("base %s: no answer to git add + 20,000 $( within 10 s (%.2f s)" % (BASE, took), why is None or took > 10))
        base_names = {c: guard(base, home, c)[1] for c in NAMES}
    finally:
        subprocess.run(["git", "-C", str(REPO), "worktree", "remove", "--force", base], capture_output=True)
    spec = importlib.util.spec_from_file_location("work_hooks_stand", REPO / "global/work_hooks.py")
    wh = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(wh)
    for c, want in LONG:
        took, why = guard(str(REPO), home, c)
        good = why is not None and took < 8 and (why.startswith(want) if want else why == "") and "errors.log" not in why
        checks.append(("branch hook %s in %.2f s: %s" % ("refuses" if want else "passes", took, short(c)), good))
        t = time.monotonic()
        with contextlib.redirect_stdout(io.StringIO()) as said, contextlib.suppress(SystemExit):
            wh.guard_secrets_bash(wh.command_text(c), str(REPO), c)
        took = time.monotonic() - t
        checks.append(("branch secret check decides in %.2f s: %s" % (took, short(c)), took < 2 and bool(said.getvalue()) == bool(want)))
    for c in NAMES:
        why = guard(str(REPO), home, c)[1]
        checks.append(("same answer as the base (%s): %s" % ("refused" if why else "passes", c), why == base_names[c]))

for name, good in checks:
    print(("ok   " if good else "FAIL ") + name)
fails = sum(not g for _, g in checks)
print("env-word-backtrack: %d of %d checks passed" % (len(checks) - fails, len(checks)))
sys.exit(1 if fails else 0)
