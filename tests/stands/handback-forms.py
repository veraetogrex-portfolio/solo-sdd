#!/usr/bin/env python3
"""Live scenario of change fix-handback-status-forms: an `archived` handback that names a failed command or the archive
of another change is refused.

`sync.py push` lays the repository out into a temporary HOME; each row gives the laid-out ~/.claude/hooks/work_hooks.py
a SubagentHandback event on stdin in a temporary repository. Prints a line per check and `<n> of <n> checks passed`,
exit 1 on a failure. Run from the repository root: /usr/bin/python3 tests/stands/handback-forms.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ARCHIVE = "solo-sdd/changes/archive/2026-12-01-"
# field, value, passes
ROWS = [
    ("ARCHIVE", ARCHIVE + "add-b", True),
    ("ARCHIVE", ARCHIVE + "add-a", False),
    ("ARCHIVE", "solo-sdd/changes", False),
    ("VALIDATE", "exit 0", True),
    ("VALIDATE", "a -> exit 01", False),
    ("VALIDATE", "a -> exit 0x", False),
    ("VALIDATE", "a -> exit 0(x)", False),
    ("TESTS", "build -> failed (exit 1)", False),
    ("VALIDATE", "solo-sdd validate -> exit: 1", False),
    ("TESTS", "a -> exit 0; b -> exited 1", False),
    ("TESTS", "a -> exit 0; b -> code 1", False),
    ("VALIDATE", "solo-sdd validate --all -> exit 0, exit code 1", False),
    ("VALIDATE", "exit 0, exit code 1", False),
    ("VALIDATE", "exit 0; solo-sdd validate exited 1", False),
    ("TESTS", "a -> exited 0 (b exit code 0, 250 files)", True),
    ("TESTS", "a -> exit 0 -> EXIT 1", False),
    ("TESTS", "a -> exit 0 -> exit\t1", False),
    ("TESTS", "a -> exit 0 -> exit=1", False),
]


def main(tmp):
    home, repo = os.path.join(tmp, "home"), os.path.join(tmp, "repo")
    os.makedirs(os.path.join(home, ".claude"))
    child = {"HOME": home, "PATH": os.environ["PATH"], "TMPDIR": tmp}  # no other variable: none points at the owner's folders
    p = subprocess.run([sys.executable, "sync.py", "push"], cwd=ROOT, env=child, stdin=subprocess.DEVNULL, capture_output=True,
                       text=True, timeout=120)
    if p.returncode:
        raise SystemExit("FAIL sync.py push into the temporary home: exit %d\n%s" % (p.returncode, (p.stdout + p.stderr)[-800:]))
    for name in ("add-a", "add-b"):
        os.makedirs(os.path.join(repo, ARCHIVE + name))
        with open(os.path.join(repo, ARCHIVE + name, "tasks.md"), "w") as f:
            f.write("- [x] a\n")

    def git(*args):
        return subprocess.run(["git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], check=True, env=child,
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60).stdout.strip()

    git("init", "-q", "-b", "main")
    git("add", "-A")
    git("commit", "-qm", "archive")
    status = dict(STATUS="archived", CHANGE="add-b", BRANCH="main", WORKTREE=repo, COMMIT=git("rev-parse", "HEAD"),
                  ARCHIVE=ARCHIVE + "add-b", VALIDATE="solo-sdd validate --all -> exit 0", TESTS="tests -> exit 0", LIVE="a -> ok",
                  REVIEW="done 2 of 2", AGENTS="none", HOOKS="none", NOT_VERIFIED="nothing", NOTES="none")
    results = []
    for field, value, passes in ROWS:
        message = "\n".join("%s: %s" % kv for kv in dict(status, **{field: value}).items())
        event = {"session_id": "stand", "cwd": repo, "tool_name": "SubagentHandback", "tool_input": {"message": message}}
        p = subprocess.run([sys.executable, os.path.join(home, ".claude", "hooks", "work_hooks.py"), "guard"], input=json.dumps(event),
                           env=child, capture_output=True, text=True, timeout=60)
        out = json.loads(p.stdout)["hookSpecificOutput"] if p.stdout.strip() else {}
        found = [ln[2:] for ln in out.get("permissionDecisionReason", "").splitlines() if ln.startswith("- ")]
        if passes:
            good = p.returncode == 0 and not out
        else:
            good = out.get("permissionDecision") == "deny" and len(found) == 1 and found[0].startswith(field)
            good = good and (value != ARCHIVE + "add-a" or "add-b" in found[0])
        results.append(good)
        print("%s %s: %s -> %s" % ("ok  " if good else "FAIL", field, value, "; ".join(found) or "passes"))
    log = os.path.join(home, ".claude", "hook-state", "errors.log")
    results.append(not os.path.exists(log))  # the hook is fail-open: its own error would look like a pass
    print("ok   the hook logged no error" if results[-1] else "FAIL the hook logged an error, see errors.log")
    return results


if __name__ == "__main__":
    tmp = os.path.realpath(tempfile.mkdtemp(prefix="handback-forms-"))
    try:
        results = main(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("%d of %d checks passed" % (sum(results), len(results)))
    sys.exit(0 if all(results) else 1)
