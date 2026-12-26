#!/usr/bin/env python3
"""Live scenario of fix-land-pull-and-title: the real global/sdd_pr.py and global/sdd_worktree.py on real git, a bare
repository instead of the remote, a fake gh first in PATH (one PR in a file; its merge is a squash commit in a clone).
Requirement: An identical untracked file in the pull. Every scenario runs `land --after-merge` with untracked entries
in the main folder and compares them, the main branch, the index, the worktree and the branch with what they were.
Requirement: Land after green, scenario The merge title: `land squash`, the subject of the commit in the main branch.
Rows marked `38d53aac` run the scripts of that commit (git show), the ones before the fix: they show the three faults.

Usage: python3 tests/stands/land-pull.py (from the repository root)
Code 0: every check passed. The stand creates and removes its temporary folder itself."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = "38d53aac"
URL = "https://github.com/o/stand/pull/7"
GH = f"""#!{sys.executable}
import json, os, subprocess, sys
d, a = os.environ["STAND_D"], sys.argv[1:]
pr = json.load(open(d + "/pr.json"))
def git(*x):
    return subprocess.run(["git", "-C", d + "/helper", *x], capture_output=True, text=True, check=True).stdout.strip()
if a[:2] == ["pr", "view"]:
    print(json.dumps(pr))
elif a[:2] == ["pr", "checks"]:
    print(json.dumps([{{"name": "Checks", "state": "SUCCESS", "bucket": "pass", "link": ""}}]))
elif a[:3] == ["api", "-X", "PUT"]:
    f = dict(x.split("=", 1) for x in a[4:] if "=" in x)
    git("fetch", "-q", "origin")
    git("merge", "-q", "--squash", "origin/change/x")
    git("commit", "-q", "-m", f["commit_title"])
    git("push", "-q", "origin", "main")
    pr["state"] = "MERGED"
    json.dump(pr, open(d + "/pr.json", "w"))
elif a[:3] == ["api", "-X", "DELETE"]:
    pass
elif a[:2] == ["api", "--paginate"]:
    print(json.dumps({{"filename": "add.txt", "previous_filename": None, "patch": None}}))
elif a[:1] == ["api"]:
    print({{"repos/o/stand/pulls/7": 1}}.get(a[1], "0" if "/compare/" in a[1] else "[]"))
else:
    sys.exit("fake gh: " + " ".join(a))
"""
# git that fails to list the untracked files of the main folder, else the real one
NO_LIST = """#!/bin/sh
case " $* " in *"/main ls-files -z --others "*) echo "fatal: no list" >&2; exit 128;; esac
exec "%s" "$@"
"""
results = []


def check(name, bad, ok_text):
    """bad: the (label, got, want) rows that differ."""
    bad = [f"{label}: {got!r}, want {want!r}" for label, got, want in bad if got != want]
    results.append(not bad)
    print(f"FAILED {name}: " + "; ".join(bad) if bad else f"ok {name}: {ok_text}")


def entry(path):
    """What an entry is: a link's target, a folder's names, a file's bytes and executable bit."""
    if path.is_symlink():
        return "link", os.readlink(path)
    if path.is_dir():
        return "folder", sorted(x.name for x in path.iterdir())
    return ("file", path.read_bytes(), bool(path.stat().st_mode & 0o100)) if path.exists() else None


class Case:
    """origin, the main folder and the worktree of change/x with the files of the PR, merged unless told otherwise."""

    def __init__(self, tmp, name, files, merged=True, title="add-x: archived", subject="feat: x"):
        self.d = tmp / name.replace(" ", "-")
        self.main, self.wt, self.helper = (self.d / n for n in ("main", "wt", "helper"))
        (self.d / "bin").mkdir(parents=True)
        self.tool("gh", GH)
        self.env = dict(os.environ, GIT_AUTHOR_NAME="stand", GIT_AUTHOR_EMAIL="s@s", GIT_COMMITTER_NAME="stand",
                        GIT_COMMITTER_EMAIL="s@s", GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1",
                        PATH=f"{self.d / 'bin'}:{os.environ['PATH']}", STAND_D=str(self.d))
        origin = self.d / "origin.git"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True, env=self.env)
        subprocess.run(["git", "init", "-q", "-b", "main", str(self.main)], check=True, env=self.env)
        (self.main / "README.md").write_text("r\n")
        self.g(self.main, "add", "-A")
        self.g(self.main, "commit", "-qm", "init")
        self.g(self.main, "remote", "add", "origin", str(origin))
        self.g(self.main, "push", "-q", "-u", "origin", "main")
        self.g(self.main, "worktree", "add", "-q", "-b", "change/x", str(self.wt), "origin/main")
        for rel, data in files.items():
            self.put(self.wt, rel, data)
        self.g(self.wt, "add", "-A")
        self.g(self.wt, "commit", "-qm", subject)
        self.g(self.wt, "push", "-q", "origin", "change/x")
        subprocess.run(["git", "clone", "-q", str(origin), str(self.helper)], check=True, env=self.env)
        if merged:
            self.g(self.helper, "merge", "-q", "--squash", "origin/change/x")
            self.g(self.helper, "commit", "-qm", title)
            self.g(self.helper, "push", "-q", "origin", "main")
        (self.d / "pr.json").write_text(json.dumps(dict(
            headRefOid=self.g(self.wt, "rev-parse", "HEAD"), headRefName="change/x", baseRefName="main", title=title,
            state="MERGED" if merged else "OPEN", isCrossRepository=False)))
        self.files = files

    def tool(self, name, text):
        (self.d / "bin" / name).write_text(text)
        (self.d / "bin" / name).chmod(0o755)

    def g(self, cwd, *a):
        return subprocess.run(["git", "-C", str(cwd), *a], check=True, capture_output=True, text=True, env=self.env,
                              stdin=subprocess.DEVNULL).stdout.strip()

    @staticmethod
    def put(base, rel, data, mode=0o644):
        (base / rel).parent.mkdir(parents=True, exist_ok=True)
        (base / rel).write_bytes(data)
        (base / rel).chmod(mode)

    def state(self):
        return {rel: entry(self.main / rel) for rel in self.files}, self.g(self.main, "rev-parse", "main"), \
            self.g(self.main, "ls-files", "-s")

    def land(self, scripts, how="--after-merge"):
        return subprocess.run([sys.executable, str(scripts / "sdd_pr.py"), "land", str(self.main), str(self.wt), URL, how],
                              capture_output=True, text=True, env=self.env, stdin=subprocess.DEVNULL, timeout=120)

    def done(self, r, before):
        """Rows of a finished land: the entries as they were and tracked, main on origin/main, worktree and branch gone."""
        return [("code", r.returncode, 0), ("stderr", r.stderr, ""), ("entries", self.state()[0], before[0]),
                ("tracked", self.g(self.main, "ls-files", *self.files).splitlines(), sorted(self.files)),
                ("status", self.g(self.main, "status", "--porcelain"), ""),
                ("main", self.g(self.main, "rev-parse", "main"), self.g(self.main, "rev-parse", "origin/main")),
                ("worktree", self.wt.exists(), False), ("branch", self.g(self.main, "branch", "--list", "change/x"), "")]

    def stopped(self, r, before, line):
        """Rows of code 7: the line, and nothing in the main folder changed."""
        return [("code", r.returncode, 7), ("line", [x for x in r.stderr.splitlines() if "merged, not finished" in x],
                                            [f"PR #7 merged, not finished: merge --ff-only: {line}"]),
                ("state", self.state(), before), ("worktree", self.wt.exists(), True)]


def differ(*names):
    return "untracked files in the way differ from the merged ones: " + ", ".join(names)


def run(tmp):
    new, old = ROOT / "global", tmp / "base"
    old.mkdir()
    for name in ("sdd_pr.py", "sdd_worktree.py"):
        (old / name).write_bytes(subprocess.run(["git", "-C", str(ROOT), "show", f"{BASE}:global/{name}"], check=True,
                                                capture_output=True).stdout)
    config = {"solo-sdd/config": b"delivery.mode: pr\n"}

    # The same bytes
    c = Case(tmp, "same", config)
    c.put(c.main, "solo-sdd/config", config["solo-sdd/config"])
    before = c.state()
    r = c.land(old)
    check(f"The same bytes, {BASE}", [("code", r.returncode, 7), ("state", c.state(), before),
          ("git's refusal", "untracked working tree files would be overwritten" in r.stderr, True)], "code 7, the fault")
    check("The same bytes", c.done(c.land(new), before), "code 0, tracked, worktree and branch removed")

    # Other bytes
    kinds = {
        "one byte": lambda p: c.put(c.main, "add.txt", b"adD\n"),
        "executable bit": lambda p: c.put(c.main, "add.txt", b"add\n", 0o755),
        "link": lambda p: (c.put(c.d, "same.txt", b"add\n"), p.symlink_to(c.d / "same.txt")),
        "folder": lambda p: c.put(c.main, "add.txt/in", b"add\n"),
    }
    for kind, make in kinds.items():
        for ignored in (False, True):
            name = kind + (" ignored" if ignored else "")
            c = Case(tmp, name, {"add.txt": b"add\n"})
            if ignored:
                c.put(c.main, ".git/info/exclude", b"add.txt\n")
            make(c.main / "add.txt")
            before = c.state()
            r = c.land(new)
            check(f"Other bytes, {name}", c.stopped(r, before, differ("add.txt/in" if kind == "folder" else "add.txt")),
                  "code 7 names it, nothing changed")
            if name == "one byte ignored":
                r = c.land(old)
                check(f"Other bytes, {name}, {BASE}", [("code", r.returncode, 0),
                      ("bytes", (c.main / "add.txt").read_bytes(), b"add\n")], "code 0, overwritten silently, the fault")

    # Equal and different files together
    c = Case(tmp, "both", {"a.txt": b"a\n", "b.txt": b"b\n"})
    c.put(c.main, "a.txt", b"a\n")
    c.put(c.main, "b.txt", b"mine\n")
    before = c.state()
    check("Equal and different files together", c.stopped(c.land(new), before, differ("b.txt")),
          "code 7 names only the other, both untracked with their bytes")

    # Line ends written by git: the attributes come with the same merge
    for text, code in ((b"one\r\ntwo\r\n", 0), (b"one\ntwo\n", 7)):
        c = Case(tmp, f"eol {code}", {".gitattributes": b"w.txt text eol=crlf\n", "w.txt": b"one\ntwo\n"})
        c.put(c.main, "w.txt", text)
        before = c.state()
        r = c.land(new)
        if code:
            check("Line ends written by git, LF", c.stopped(r, before, differ("w.txt")), "code 7 names it")
        else:
            before[0][".gitattributes"] = entry(c.helper / ".gitattributes")
            check("Line ends written by git, CRLF", c.done(r, before), "code 0, tracked with the CRLF bytes")

    # A git step of the check fails
    c = Case(tmp, "no list", {"add.txt": b"add\n"})
    c.put(c.main, "add.txt", b"add\n")
    before = c.state()
    c.tool("git", NO_LIST % shutil.which("git"))
    check("A git step of the check fails", c.stopped(c.land(new), before, "the untracked files in the way not read"),
          "code 7, nothing changed")

    # The pull fails for another reason
    c = Case(tmp, "diverged", {"run.sh": b"#!/bin/sh\n"})
    c.g(c.main, "commit", "-q", "--allow-empty", "-m", "own")
    c.put(c.main, "run.sh", b"#!/bin/sh\n")
    before = c.state()
    r = c.land(new)
    check("The pull fails for another reason", [("code", r.returncode, 7), ("state", c.state(), before),
          ("step", "merged, not finished: merge --ff-only: " in r.stderr, True),
          ("status", c.g(c.main, "status", "--porcelain"), "?? run.sh")], "code 7, the equal file untracked with its bytes")

    # The merge title
    for scripts, label, want in ((old, f", {BASE}", "tests: a CI fix (#7)"), (new, "", "add-x: archived (#7)")):
        c = Case(tmp, "title" + label, {"add.txt": b"add\n"}, merged=False, subject="tests: a CI fix")
        r = c.land(scripts, "squash")
        check("The merge title" + label, [("code", r.returncode, 0), ("stderr", r.stderr, ""),
              ("subject", c.g(c.main, "log", "-1", "--format=%s"), want)], f"the commit is named {want!r}")


def main():
    tmp = Path(tempfile.mkdtemp(prefix="stand-land-pull-")).resolve()
    try:
        run(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"land-pull: {sum(results)} of {len(results)} checks passed")
    return 0 if results and all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
