#!/usr/bin/env python3
"""Live scenario of change fix-handback-exit-words: an `archived` handback with a failure in any of the words of an exit
is refused with those words quoted, the same words with a zero pass.

Each row gives global/work_hooks.py the SubagentHandback input of an orchestrator in a temporary repository with the commit,
the archive and no CLAIM. Prints a line per value and `<n> of <n> checks passed`, exit 1 on a failure.
Run from the repository root: /usr/bin/python3 tests/stands/exit-words.py [path of another work_hooks.py]
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HOOK = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(ROOT, "global", "work_hooks.py")
ARCHIVE = "solo-sdd/changes/archive/2026-12-01-add-a"
# TESTS value, the words the refusal quotes (None: accepted)
ROWS = [
    ("a -> exit 0; b exits 1", "exits 1"),
    ("a -> exit 0 (rc=1)", "rc=1"),
    ("a -> exit 0; b return code 1", "return code 1"),
    ("a -> exit 0; b returncode: 1", "returncode: 1"),
    ("a -> exit 0; b exited (1)", "exited (1"),
    ("a -> exit 0; b exited with status 1", "exited with status 1"),
    ('a -> exit 0; b exit "1"', 'exit "1'),
    ("a -> exit 0; b exit ** 1", "exit ** 1"),
    ("a -> exit 0; b exited with -1", "exited with -1"),
    ("a -> exit 0 (exited 3 workers)", "exited 3"),
    ("a -> rc=0", None),
    ("a -> return code 0 (250 files)", None),
    ("a -> exits 0; b exited (0)", None),
    ('a -> exit "0"', None),
    ("a -> exit 0 (src 1 file, arc=1, 3 returned 1 row)", None),
    ("a -> exit 0 (no exits, 1 warning)", None),
]


def example():
    """The VALIDATE and TESTS values of the dispatcher's prompt with a zero code and the note it gives as an example."""
    with open(os.path.join(ROOT, "skills", "spec-dispatch", "orchestrator-prompt.md"), encoding="utf-8") as f:
        text = f.read()
    found = [re.search(r"^%s: (.*-> exit <code>.*)$" % n, text, re.M).group(1) for n in ("VALIDATE", "TESTS")]
    return [re.sub(r"\[.*?(\(.*?\))\]", r"\1", v.replace("<code>", "0")) for v in found]


def main(tmp):
    home, repo = os.path.join(tmp, "home"), os.path.join(tmp, "repo")
    os.makedirs(home)
    os.makedirs(os.path.join(repo, ARCHIVE))
    with open(os.path.join(repo, ARCHIVE, "tasks.md"), "w") as f:
        f.write("- [x] a\n")
    child = {"HOME": home, "PATH": os.environ["PATH"], "TMPDIR": tmp}  # no other variable: none points at the owner's folders

    def git(*args):
        return subprocess.run(["git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], check=True, env=child,
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60).stdout.strip()

    git("init", "-q", "-b", "main")
    git("add", "-A")
    git("commit", "-qm", "archive")
    status = dict(STATUS="archived", CHANGE="add-a", BRANCH="main", WORKTREE=repo, COMMIT=git("rev-parse", "HEAD"), ARCHIVE=ARCHIVE,
                  VALIDATE="solo-sdd validate --all -> exit 0", TESTS="tests -> exit 0", LIVE="a -> ok", REVIEW="done 2 of 2",
                  AGENTS="none", HOOKS="none", NOT_VERIFIED="nothing", NOTES="none")
    validate, tests = example()
    results = []
    for field, value, words in [("TESTS", v, w) for v, w in ROWS] + [("VALIDATE", validate, None), ("TESTS", tests, None)]:
        message = "\n".join("%s: %s" % kv for kv in dict(status, **{field: value}).items())
        event = {"session_id": "stand", "cwd": repo, "hook_event_name": "PreToolUse", "tool_name": "SubagentHandback",
                 "tool_input": {"message": message}}
        p = subprocess.run([sys.executable, HOOK, "guard"], input=json.dumps(event), env=child, capture_output=True, text=True, timeout=60)
        out = json.loads(p.stdout)["hookSpecificOutput"] if p.stdout.strip() else {}
        reason = out.get("permissionDecisionReason", "")
        quote = re.search("read as a non-zero exit: «(.*?)»", reason)
        if words is None:
            good = p.returncode == 0 and not out
        else:
            good = out.get("permissionDecision") == "deny" and "- %s: " % field in reason and bool(quote) and quote.group(1) == words
        results.append(good)
        print("%s %s: %s -> %s" % ("ok  " if good else "FAIL", field, value,
                                   "refused: %s" % (quote.group(1) if quote else "no words quoted") if out else "accepted"))
    log = os.path.join(home, ".claude", "hook-state", "errors.log")
    results.append(not os.path.exists(log))  # the hook is fail-open: its own error would look like a pass
    print("ok   the hook logged no error" if results[-1] else "FAIL the hook logged an error, see errors.log")
    return results


if __name__ == "__main__":
    tmp = os.path.realpath(tempfile.mkdtemp(prefix="exit-words-"))
    try:
        results = main(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("%d of %d checks passed" % (sum(results), len(results)))
    sys.exit(0 if all(results) else 1)
