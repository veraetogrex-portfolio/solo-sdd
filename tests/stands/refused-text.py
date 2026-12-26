#!/usr/bin/env python3
"""Live scenario of change fix-refused-text-shown: a refused text is short and escaped wherever a person reads it.

`sync.py push` lays the repository out into a temporary HOME; the rows run the `solo-sdd` command of this tree, the
laid-out ~/.local/bin/sdd-pr.py (with a `gh` that answers one open pull request without files) and sdd-worktree.py and the `context` command of the
laid-out ~/.claude/hooks/work_hooks.py on temporary projects, and open the real settings screen on a pseudo-terminal.
The rows of 5,000 digits run on a Python 3.11 or later of PATH and are named as skipped without one.
Prints a line per check and `<n> of <n> checks passed`, exit 1 on a failure. Run from the repository root:
/usr/bin/python3 tests/stands/refused-text.py
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SPEC = importlib.util.spec_from_file_location("settings_tui", os.path.join(ROOT, "tests", "stands", "settings-tui.py"))
tui = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tui)
RULE = "LAST-RULE-OF-THE-PROJECT"
URL = "https://github.com/o/r/pull/1"
results = []


def check(good, what, detail=""):
    results.append(bool(good))
    print(("ok   " if good else "FAIL ") + what + ("" if good else ": " + ascii(detail[-600:])))


def run(env, cwd, *args, **kw):
    p = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, timeout=120, input=kw.get("input", ""))
    return p.returncode, p.stdout + p.stderr


def newer_python():
    """A Python 3.11 or later on PATH, or None: int() of over 4,300 digits raises there."""
    for name in ["python3"] + ["python3.%d" % n for n in range(11, 30)]:
        path = shutil.which(name)
        if path and subprocess.run([path, "-c", "import sys; sys.exit(sys.version_info < (3, 11))"],
                                   stdin=subprocess.DEVNULL, capture_output=True, timeout=30).returncode == 0:
            return path
    return None


def main(tmp):
    home, tools = os.path.join(tmp, "home"), os.path.join(tmp, "tools")
    for d in (os.path.join(home, ".claude"), os.path.join(home, ".codex"), tools):
        os.makedirs(d)
    env = dict(os.environ, HOME=home, PYTHONPATH=ROOT, PATH=tools + os.pathsep + os.environ["PATH"])
    code, out = run(env, ROOT, sys.executable, "sync.py", "push")
    if code:
        raise SystemExit("FAIL sync.py push into the temporary home: exit %d\n%s" % (code, out[-800:]))
    gh = os.path.join(tools, "gh")
    with open(gh, "w") as f:
        f.write("#!/bin/sh\ncase \"$*\" in *.changed_files) echo 0;; *patch*) ;; *) echo '%s';; esac\n" % json.dumps({"state": "OPEN", "headRefOid": "abc", "title": "t", "body": "",
                                                       "headRefName": "change/x", "baseRefName": "main"}))
    os.chmod(gh, 0o755)

    def project(config, agents="# p\n\n%s\n" % RULE):
        d = tempfile.mkdtemp(dir=tmp)
        subprocess.run(["git", "init", "-q", "-b", "main", d], check=True, stdin=subprocess.DEVNULL)
        os.makedirs(os.path.join(d, "solo-sdd", "changes"))
        for rel, text in (("solo-sdd/config", config), ("AGENTS.md", agents)):
            with open(os.path.join(d, rel), "wb") as f:
                f.write(text if isinstance(text, bytes) else text.encode())
        return d

    def read(d, rel):
        with open(os.path.join(d, rel), "rb") as f:
            return f.read()

    def sdd(d, *args, **kw):
        return run(env, d, kw.get("python", sys.executable), "-m", "solo_sdd", *args)

    def context(d):
        _, out = run(env, d, sys.executable, os.path.join(home, ".claude", "hooks", "work_hooks.py"), "context",
                     input=json.dumps({"session_id": "S1", "cwd": d, "source": "startup"}))
        return json.loads(out)["hookSpecificOutput"]["additionalContext"]

    d = project("bad\x1b[31mline\n")
    code, out = run(env, d, sys.executable, os.path.join(home, ".local", "bin", "sdd-pr.py"), "merge", URL, "squash", "abc")
    check(code == 1 and "bad\\x1b[31mline" in out and "\x1b" not in out, "sdd-pr.py merge: the ESC of a broken line is text", out)
    code, out = sdd(d, "config", "list")
    check(code == 1 and "bad\\x1b[31mline" in out and "\x1b" not in out, "config list: the same line once escaped", out)

    d = project("checklist.%s.paths: a\n" % ("n" * 40000))
    code, out = run(env, d, sys.executable, os.path.join(home, ".local", "bin", "sdd-pr.py"), "merge", URL, "squash", "abc")
    check(code == 1 and "checklist " + "n" * 200 + "...: set both" in out and "n" * 201 not in out,
          "sdd-pr.py merge: the long name of a checklist without its file is cut", out)
    code, out = run(env, d, sys.executable, "-m", "solo_sdd", "init", d, "--yes", "--set", "agents=\x1b" + "n" * 40000)
    check(code != 0 and "unknown agent \\x1b" + "n" * 199 + "...;" in out and "\x1b" not in out,
          "init: a refused agent name is cut and escaped", out)

    d = project("delivery.base: m\x1b%s\n" % ("n" * 40000))
    git = ["git", "-C", d, "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
    for args in (["add", "-A"], ["commit", "-qm", "c"], ["update-ref", "refs/remotes/origin/main", "HEAD"],
                 ["worktree", "add", "-q", "-b", "change/x", d + "-wt"]):
        subprocess.run(git + args, check=True, stdin=subprocess.DEVNULL, capture_output=True)
    short = "m\\x1b" + "n" * 198 + "..."
    code, out = run(env, d, sys.executable, os.path.join(home, ".local", "bin", "sdd-worktree.py"), "setup", d, d + "-wt")
    check(code == 1 and "delivery.base " + short + ": neither" in out and "\x1b" not in out,
          "sdd-worktree.py setup: a base branch that does not exist is cut and escaped", out)
    code, out = sdd(d, "review-rules")
    check(code == 1 and "origin has no " + short in out and "\x1b" not in out,
          "review-rules: a base branch that does not exist is cut and escaped", out)

    d = project("integrations: A%s\n" % ("b" * 40000))
    code, out = sdd(d, "config", "list")
    check(code == 1 and "not 'A" + "b" * 199 + "...'" in out and len(out) < 600, "a refused value of 40,001 characters is cut at 200", out)
    context(d)  # the hook logs the refusal; the next session shows the log line
    text = context(d)
    check("hook errors: " in text and "b" * 199 + "..." in text and "b" * 200 not in text and RULE in text,
          "the next session's context: the logged refusal is cut, the last line of AGENTS.md stays", text)

    d = project("integrations: %s\n" % ("n" * 40000))
    text = context(d)
    check("integration errors: " + "n" * 200 + "...: listed in" in text and RULE in text,
          "a name of 40,000 letters with no folder is cut, the last line of AGENTS.md stays", text)

    d = project("# c\n")
    code, out = sdd(d, "config", "set", "dispatch.limit", "1000000000")
    check(code == 1 and out.startswith("dispatch.limit takes a whole number") and read(d, "solo-sdd/config") == b"# c\n",
          "dispatch.limit of 10 digits is refused, the file unchanged", out)
    code, out = sdd(d, "config", "set", "ui.widths", "390, 1000000000")
    check(code == 1 and out.startswith("ui.widths takes whole numbers") and read(d, "solo-sdd/config") == b"# c\n",
          "ui.widths with an item of 10 digits is refused, the file unchanged", out)
    python = newer_python()
    if python is None:
        print("skipped: 5,000 digits: no Python 3.11 or later on PATH")
    else:
        for key, value in (("dispatch.limit", "7" * 5000), ("ui.widths", "390," + "7" * 5000)):
            code, out = sdd(d, "config", "set", key, value, python=python)
            check(code == 1 and out.startswith(key + " takes ") and "Traceback" not in out and out.count("\n") == 1,
                  key + " of 5,000 digits is refused without a traceback on Python 3.11 or later", out)
        code, out = sdd(d, "config", "set", "dispatch.limit", "0" * 5000 + "3", python=python)
        check(code == 0 and read(d, "solo-sdd/config") == b"# c\ndispatch.limit: 3\n", "5,000 zeros and 3 are written as 3", out)

    d = project("", b"# p\n\xff\n")
    code, out = sdd(d, "migrate-agents")
    check(code == 1 and out.count("\n") == 1 and "AGENTS.md" in out and "UTF-8" in out and read(d, "AGENTS.md") == b"# p\n\xff\n",
          "migrate-agents names AGENTS.md that is not UTF-8 in one line, its bytes stay", out)

    d = project("delivery.pr-title: mine\n", "## Delivery\n\n- PR title: a\0b\n")
    s = tui.Session(d, 80, 120, {"HOME": home})
    try:
        text = tui.to(s, "delivery.pr-title")
        rows = [ln for ln in text.splitlines() if "a\\x00b" in ln]
        check(len(rows) == 2 and s.proc.poll() is None, "the settings screen draws a NUL as \\x00 in the row and the detail and stays open", text)
        s.send("q")
        check(s.wait() == 0, "the settings screen closes with q", s.term.text())
    finally:
        s.close()


if __name__ == "__main__":
    tmp = os.path.realpath(tempfile.mkdtemp(prefix="refused-text-"))
    try:
        main(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("%d of %d checks passed" % (sum(results), len(results)))
    sys.exit(0 if results and all(results) else 1)
