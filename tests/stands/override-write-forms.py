#!/usr/bin/env python3
"""Stand of change fix-override-write-forms: the real guard hook by its entry point (`work_hooks.py guard`, a PreToolUse
JSON on stdin) in a temporary home, first from the files of the base commit 430a8ad, then from this tree, on the rows of
tests/test_work_hooks.py. No form is run in a shell. The temporary folder is removed by the stand."""
import io
import json
import os
import pathlib
import subprocess
import sys
import tarfile
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[2]
PY = "/usr/bin/python3"
BASE = "430a8ad"
sys.path.insert(0, str(REPO / "tests"))
from test_work_hooks import OVERRIDE_HELD, OVERRIDE_PASSES, OVERRIDE_REDIRECTS, OVERRIDE_SED  # noqa: E402

checks = []


def guard(tree, home, cmd):
    """The hook's answer: '' when the command passes, else the deny reason."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "SOLO_SDD"))}
    event = {"session_id": "stand", "cwd": home, "tool_name": "Bash", "tool_input": {"command": cmd}}
    r = subprocess.run([PY, os.path.join(tree, "global/work_hooks.py"), "guard"], input=json.dumps(event), capture_output=True,
                       text=True, env=dict(env, HOME=home), cwd=home, timeout=30, check=True)
    out = r.stdout.strip()
    return json.loads(out)["hookSpecificOutput"]["permissionDecisionReason"] if out else ""


def refused(tree, home, cmd):
    return guard(tree, home, cmd).startswith("The command carries ")


with tempfile.TemporaryDirectory(prefix="owf-") as tmp:
    home, base = os.path.join(tmp, "home"), os.path.join(tmp, "base")
    os.makedirs(home)
    files = subprocess.run(["git", "-C", str(REPO), "archive", BASE, "global"], check=True, capture_output=True).stdout
    tarfile.open(fileobj=io.BytesIO(files)).extractall(base)
    checks += [("base %s passes: %r" % (BASE, c), guard(base, home, c) == "") for c in OVERRIDE_SED + OVERRIDE_REDIRECTS]
    checks += [("this tree refuses: %r" % c, refused(str(REPO), home, c)) for c in OVERRIDE_SED + OVERRIDE_REDIRECTS + OVERRIDE_HELD]
    checks += [("this tree passes: %r" % c, guard(str(REPO), home, c) == "") for c in OVERRIDE_PASSES]
    errors = os.path.join(home, ".claude", "hook-state", "errors.log")
    checks.append(("the guard wrote no errors.log line", not os.path.exists(errors)))

for name, good in checks:
    print(("ok   " if good else "FAIL ") + name)
fails = sum(not g for _, g in checks)
print("%d of %d checks passed" % (len(checks) - fails, len(checks)))
sys.exit(1 if fails else 0)
