#!/usr/bin/env python3
"""Stand of change claude-config-dir-doctor: the real `solo-sdd doctor` of this tree on the owner's home, run with
CLAUDE_CONFIG_DIR unset, `$HOME/.claude`, a link to it, /tmp/cc-alt and the text `~/.claude`. The expected level of
steps 4-5 comes from the `_hooks` of the solo-sdd state `doctor` reads. The stand checks that the hash of
~/.claude/settings.json is unchanged and removes the link folder it makes itself; `doctor` may refresh its version cache."""
import hashlib
import os
import pathlib
import subprocess
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[2]
SETTINGS = os.path.expanduser("~/.claude/settings.json")
sys.path.insert(0, str(REPO))
from solo_sdd import layout  # noqa: E402

HOOKS = bool(layout.load_state().get("_hooks"))


def digest():
    try:
        return hashlib.sha256(pathlib.Path(SETTINGS).read_bytes()).hexdigest()
    except OSError as e:
        return "unreadable: %s" % e


def doctor(value):
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_CONFIG_DIR"}
    if value is not None:
        env["CLAUDE_CONFIG_DIR"] = value
    r = subprocess.run([sys.executable, "-m", "solo_sdd", "doctor"], cwd=REPO, env=env, capture_output=True, text=True,
                       timeout=120, stdin=subprocess.DEVNULL)
    lines = r.stdout.splitlines()
    mine = [l for l in lines if " claude-config-dir: " in l]
    return r.returncode, (mine[0] if len(mine) == 1 else "%d claude-config-dir lines" % len(mine)), \
        [l for l in lines if " claude-config-dir: " not in l and " version: " not in l]


checks = []


def check(step, good, what):
    checks.append(good)
    print("%s step %d: %s" % ("PASS" if good else "FAIL", step, what))


before = digest()
code1, line1, rest1 = doctor(None)
check(1, line1 == "ok claude-config-dir: ~/.claude", "unset -> %s (code %d)" % (line1, code1))
_, line2, _ = doctor(os.path.expanduser("~/.claude"))
check(2, line2.startswith("ok claude-config-dir:"), "$HOME/.claude -> %s" % line2)
with tempfile.TemporaryDirectory(prefix="cc-link-") as tmp:
    link = os.path.join(tmp, "cc-link")
    os.symlink(os.path.expanduser("~/.claude"), link)
    _, line3, _ = doctor(link)
check(3, line3.startswith("ok claude-config-dir:"), "a link to ~/.claude -> %s" % line3)
code4, line4, rest4 = doctor("/tmp/cc-alt")
named = all(p in line4 for p in ("CLAUDE_CONFIG_DIR=/tmp/cc-alt: ", "~/.claude/settings.json", "~/.claude/CLAUDE.md"))
level = "fail" if HOOKS else "warn"  # warn without solo-sdd hooks connected: the Fallback
want = 1 if HOOKS or code1 else 0
check(4, line4.startswith(level + " claude-config-dir:") and named and code4 == want and rest4 == rest1,
      "/tmp/cc-alt -> %s (code %d, baseline %d, other lines %s)" % (line4, code4, code1, "same" if rest4 == rest1 else "differ"))
_, line5, _ = doctor("~/.claude")
check(5, line5.startswith(level + " claude-config-dir:") and "CLAUDE_CONFIG_DIR=~/.claude" in line5 and "~ is not expanded" in line5,
      "~/.claude as text -> %s" % line5)
check(6, digest() == before, "~/.claude/settings.json hash unchanged")
print("stand claude-config-dir-doctor: %d of %d steps pass" % (sum(checks), len(checks)))
sys.exit(0 if all(checks) else 1)
