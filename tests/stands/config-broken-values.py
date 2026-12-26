#!/usr/bin/env python3
"""Live scenario of change fix-config-broken-values: a broken solo-sdd/config is named by every reader.

In temporary git projects with a temporary HOME the real `python3 -m solo_sdd`, its settings screen on a pseudo-terminal,
global/sdd_pr.py (with a `gh` that answers one open pull request and logs its calls) and the `stop` command of
global/work_hooks.py read a config with a NUL or an ESC in a name or a path, a git.ignore item with a long run of
asterisks, and bytes that are not UTF-8. Prints a line per check with the exit code and the first output line, then
`<n> of <n> checks passed`; exit 1 on a failure. Run from the repository root:
/usr/bin/python3 tests/stands/config-broken-values.py [<another checkout to run in place of this tree>]
"""
import importlib.util
import json
import os
import resource
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROOT = os.path.realpath(sys.argv[1]) if len(sys.argv) > 1 else HERE
SPEC = importlib.util.spec_from_file_location("settings_tui", os.path.join(HERE, "tests", "stands", "settings-tui.py"))
tui = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tui)
tui.ROOT = ROOT  # the screen of the checkout under test
URL = "https://github.com/o/r/pull/1"
BAD = b"delivery.base: \xff\xfe\n"
results = []


def check(what, good, code, out):
    results.append(bool(good))
    first = (out.strip().splitlines() or [""])[0]
    print(("ok   " if good else "FAIL ") + "%s: exit %s: %s" % (what, code, ascii(first[:150])))


def main(tmp):
    home, tools = os.path.join(tmp, "home"), os.path.join(tmp, "tools")
    os.makedirs(home)
    os.makedirs(tools)
    calls, gh = os.path.join(tmp, "gh.log"), os.path.join(tools, "gh")
    with open(gh, "w") as f:
        f.write("#!/bin/sh\necho \"$*\" >> '%s'\ncase \"$*\" in *.changed_files) echo 0;; *patch*) ;; *) echo '%s';; esac\n" % (
            calls, json.dumps({"state": "OPEN", "headRefOid": "abc", "title": "t", "body": "", "headRefName": "change/x",
                               "baseRefName": "main"})))
    os.chmod(gh, 0o755)
    env = dict(os.environ, HOME=home, PYTHONPATH=ROOT, PATH=tools + os.pathsep + os.environ["PATH"],
               GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull)
    for name in ("CLAUDE_CONFIG_DIR", "SOLO_SDD_REPLY_LANG"):
        env.pop(name, None)
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false"]

    def project(config, agents="# p\n", tree=True):
        """A repository with a commit, init's tree unless tree is False, and the config on top of it."""
        d = tempfile.mkdtemp(dir=tmp)
        for args in (["init", "-q", "-b", "main", d], ["-C", d, "commit", "-q", "--allow-empty", "-m", "c"]):
            subprocess.run(git + args, check=True, stdin=subprocess.DEVNULL, env=env)
        put(d, "AGENTS.md", agents)
        if tree:
            code, out = sdd(d, "init", "--yes")
            if code:
                raise SystemExit("FAIL init of a project: exit %s\n%s" % (code, out))
        put(d, "solo-sdd/config", config)
        return d

    def put(d, rel, data):
        os.makedirs(os.path.dirname(os.path.join(d, rel)), exist_ok=True)
        with open(os.path.join(d, rel), "wb") as f:
            f.write(data if isinstance(data, bytes) else data.encode())

    def files(d):
        out = {}
        for top, dirs, names in os.walk(d):
            dirs[:] = [n for n in dirs if n != ".git"]
            out.update((os.path.join(top, n), None) for n in dirs)
            for n in names:
                with open(os.path.join(top, n), "rb") as f:
                    out[os.path.join(top, n)] = f.read()
        return out

    def run(d, *args, **kw):
        try:
            p = subprocess.run([sys.executable, *args], cwd=d, env=env, capture_output=True, timeout=30,
                               input=kw.get("input", "").encode())
        except subprocess.TimeoutExpired:
            return "timeout after 30 s", ""
        return p.returncode, (p.stdout + p.stderr).decode("utf-8", "replace")

    def sdd(d, *args):
        return run(d, "-m", "solo_sdd", *args)

    def merge(d):
        return run(d, os.path.join(ROOT, "global", "sdd_pr.py"), "merge", URL, "squash", "abc")

    def merged():
        if not os.path.exists(calls):
            return False
        with open(calls) as f:
            return any(ln.startswith("pr merge") or "/merge" in ln for ln in f)

    # names and paths
    d = project("delivery.base: ma\0in\n")
    for what, (code, out) in (("config get", sdd(d, "config", "get", "delivery.base")), ("review-rules", sdd(d, "review-rules")),
                              ("sdd-pr.py merge", merge(d))):
        check("a NUL in delivery.base, " + what, code == 1 and "solo-sdd/config:1:" in out and "ma\\x00in" in out
              and "Traceback" not in out and not merged(), code, out)
    d = project("checklist.x.file: a\0b.md\nchecklist.x.paths: src/**\n")
    for what, (code, out) in (("config list", sdd(d, "config", "list")), ("sdd-pr.py merge", merge(d))):
        check("a NUL in checklist.x.file, " + what, code == 1 and "solo-sdd/config:1: checklist.x.file" in out
              and "a\\x00b.md" in out and "Traceback" not in out and not merged(), code, out)
    d = project("git.ignore: build\x1b[31mx\n")
    before = files(d)
    code, out = sdd(d, "ignore")
    check("an ESC in git.ignore, ignore", code == 1 and "build\\x1b[31mx" in out and "\x1b" not in out and files(d) == before, code, out)
    d = project("# c\n")
    before = files(d)
    code, out = sdd(d, "config", "set", "delivery.base", "main\x1bx")
    check("config set with an ESC", code == 1 and "main\\x1bx" in out and "\x1b" not in out and files(d) == before, code, out)
    code, out = sdd(d, "config", "set", "delivery.base", "main\x0bx")
    check("config set with a line separator", code == 1 and "delivery.base" in out and "line separator" in out
          and "main\\x0bx" in out and files(d) == before, code, out)
    paths = "docs/caf\u00e9.md, docs/cafe\u0301.md"
    code = sdd(d, "config", "set", "worktree.paths", paths)[0]
    got, out = sdd(d, "config", "get", "worktree.paths")
    check("accented letters in worktree.paths", (code, got) == (0, 0) and out.splitlines()[0] == paths, got, out)
    code, out = sdd(d, "init", "--reconfigure", "--yes", "--set", "delivery.base=m" + "n" * 40000, "--set", "delivery.base=b")
    check("init with two values of delivery.base", code != 0 and "delivery.base given twice: m" + "n" * 199 + "... and b\n" in out, code, out)
    code, out = sdd(d, "init", "--reconfigure", "--yes", "--set", "delivery.base=m\x1b" + "n" * 40000, "--set", "delivery.base=b")
    check("init with an ESC in the first of them", code != 0 and "not 'm\\x1b" + "n" * 198 + "...'" in out, code, out)
    d = project("mode: solo\n", "# p\n\n## Delivery\n\n- PR title: main\x1bx\n- Owner only: `a\x1bb`\n")
    rows = [sdd(d, "config", *args) for args in (("list",), ("get", "delivery.pr-title"), ("describe", "delivery.pr-title"))]
    code, out = sdd(d, "config", "list", "--json")
    check("an ESC in a PR title: item, config", all(c == 0 and "main\\x1bx" in o and "\x1b" not in o for c, o in rows)
          and code == 0 and "main\\u001bx" in out and "\x1b" not in out, rows[1][0], rows[1][1])
    before = files(d)
    s = tui.Session(d, 80, 120, env)
    try:
        tui.to(s, "delivery.owner-only")
        text = s.send("enter", "enter")
        said = [ln for ln in text.splitlines() if "delivery.owner-only takes " in ln]
        s.send("q")  # leaves at once only without an unsaved edit
        code = s.wait() if s.proc.poll() is None else s.proc.returncode
        check("an ESC on the settings screen", said and "a\\x1bb'" in " ".join(text.split()) and code == 0 and files(d) == before,
              code, (said or [text])[0])
    finally:
        s.close()

    # long runs in git.ignore
    def timed(item, *args):
        d = project("# c\n" if args else "git.ignore: %s\n" % item)
        if args:
            os.makedirs(os.path.join(d, "solo-sdd", "changes", "n" * 40))
        start = resource.getrusage(resource.RUSAGE_CHILDREN)
        code, out = sdd(d, "config", *args or ("get", "git.ignore"))
        end = resource.getrusage(resource.RUSAGE_CHILDREN)
        return end.ru_utime + end.ru_stime - start.ru_utime - start.ru_stime, code, out
    short = timed("*x")[0]
    for what, item in (("40 asterisks", "*" * 40 + "x"), ("40 `**/` parts", "**/" * 40 + "x")):
        spent, code, out = timed(item)
        check(what + " in git.ignore, config get", code == 0 and out.splitlines()[0] == item and spent <= short + 1, code, out)
    base, item = timed("*x", "set", "git.ignore", "*x")[0], "*?" * 10 + "x"
    spent, code, out = timed(item, "set", "git.ignore", item)
    check("10 `*?` pairs against a name of 40 letters, config set", code == 0 and item in out and spent <= base + 1, code, out)
    d = project("# c\n")
    before = files(d)
    code, out = sdd(d, "config", "set", "git.ignore", "*" * 40 + ".md")
    check("40 asterisks and .md, config set", code == 1 and "*" * 40 + ".md hides AGENTS.md" in out and files(d) == before, code, out)

    # not UTF-8
    d = project(BAD)
    before = files(d)
    rows = [(" ".join(a), sdd(d, *a)) for a in (
        ("config", "list"), ("config", "get", "delivery.base"), ("config", "set", "mode", "team"), ("ignore", "--write"),
        ("validate", "--all"), ("init", "--yes"), ("review-rules",))] + [("sdd-pr.py merge", merge(d))]
    for what, (code, out) in rows:
        named = any("solo-sdd/config" in ln and "not UTF-8" in ln for ln in out.splitlines())
        check("not UTF-8, " + what, code == 1 and named and "codec" not in out and files(d) == before and not merged(), code, out)
    d = project(BAD, tree=False)
    before = files(d)
    code, out = sdd(d, "init", "--yes")
    check("not UTF-8, init of a project without its tree", code == 1 and "solo-sdd/config: not UTF-8" in out and files(d) == before, code, out)
    d = project(BAD)
    s = tui.Session(d, 40, 120, env)
    try:
        text = s.term.text()
        same = s.send("enter", "down", "s") == text
        s.send("q")
        code = s.wait()
        check("not UTF-8, the settings screen", "solo-sdd/config: not UTF-8" in text and same and code == 0, code,
              ([ln for ln in text.splitlines() if "solo-sdd/config" in ln] or [text])[0])
    finally:
        s.close()
    d = project("mode: solo\n")
    s = tui.Session(d, 80, 120, env)
    try:
        tui.to(s, "dispatch.limit")
        s.send("enter", "backspace", "3", "enter")
        put(d, "solo-sdd/config", BAD)
        text = s.send("s", "y")
        flat = " ".join(text.split())
        with open(os.path.join(d, "solo-sdd/config"), "rb") as f:
            kept = f.read() == BAD
        asked = s.proc.poll() is None and "discard" in s.send("q").lower()
        check("not UTF-8 at a save of the settings screen", "solo-sdd/config: not UTF-8; nothing written" in flat and kept and asked,
              s.proc.poll(), ([ln for ln in text.splitlines() if "UTF-8" in ln or "codec" in ln] or [text])[0])
    finally:
        s.close()
    d = project(BAD)
    put(d, "notes.txt", "edited\n")
    talk = os.path.join(tmp, "talk.jsonl")
    with open(talk, "w") as f:
        f.write(json.dumps({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "Edit", "input": {"file_path": os.path.join(d, "notes.txt")}}]}}) + "\n")
    code, out = run(d, os.path.join(ROOT, "global", "work_hooks.py"), "stop", input=json.dumps(
        {"session_id": "S1", "cwd": d, "transcript_path": talk, "last_assistant_message": "Done."}))
    log = os.path.join(home, ".claude", "hook-state", "errors.log")
    logged = ""
    if os.path.exists(log):
        with open(log, encoding="utf-8") as f:
            logged = f.read()
    check("not UTF-8, the stop hook blocks by the defaults and logs", code == 0 and '"block"' in out
          and "solo-sdd/config: not UTF-8" in logged and "codec" not in logged, code, logged or out)


if __name__ == "__main__":
    folder = os.path.realpath(tempfile.mkdtemp(prefix="config-broken-values-"))
    try:
        main(folder)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("%d of %d checks passed" % (sum(results), len(results)))
    sys.exit(0 if results and all(results) else 1)
