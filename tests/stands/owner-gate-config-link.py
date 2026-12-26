#!/usr/bin/env python3
"""Live Scenario of fix-owner-gate-config-link: a change edits the settings of the project past the owner through the file
or folder its linked solo-sdd/config leads to. The real sdd_dispatch.py land-local, sdd_pr.py and sdd_worktree.py with
real git in temporary repositories without a remote: the scripts of the pinned base merge the edit, this tree's wait for
the owner and name the changed path.

Usage: /usr/bin/python3 tests/stands/owner-gate-config-link.py (from the repository root)
Prints one line per check, named after the scenario of the delta, and `<n> of <n> checks passed`; code 0 when all
passed. The stand creates and removes its temporary folder itself."""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = "38d53aac"
SCRIPTS = {"sdd_dispatch.py": "sdd-dispatch.py", "sdd_pr.py": "sdd-pr.py", "sdd_worktree.py": "sdd-worktree.py"}
OLD = "dispatch.limit: 2\n"
NEW = OLD + "worktree.prepare: sh x.sh\n"
CFG = "solo-sdd/config"


def main():
    tmp = Path(tempfile.mkdtemp(prefix="stand-configlink-")).resolve()
    try:
        return run(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def run(tmp):
    results = []

    def check(name, good, detail):
        results.append(good)
        print(f"ok: {name}" if good else f"FAIL: {name}: {detail}")

    env = dict(os.environ, PATH=f"{tmp / 'bin'}:{os.environ['PATH']}", GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
               GIT_AUTHOR_NAME="stand", GIT_AUTHOR_EMAIL="s@s", GIT_COMMITTER_NAME="stand", GIT_COMMITTER_EMAIL="s@s")
    (tmp / "bin").mkdir()
    for name in ("solo-sdd", "openspec"):  # validate after the merge is not what is tested
        (tmp / "bin" / name).write_text("#!/bin/sh\nexit 0\n")
        (tmp / "bin" / name).chmod(0o755)

    def g(cwd, *a):
        return subprocess.run(["git", "-C", str(cwd), *a], check=True, capture_output=True, text=True, env=env,
                              stdin=subprocess.DEVNULL, timeout=60).stdout.strip()

    def write(p, text):
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)

    def scenario(label, source, links, files, edits, ignored):
        """land-local of a branch that writes edits, in a main folder with these links and files, with the scripts
        source(name) gives: (code, output, the settings main reads after it, None when they cannot be opened, moved)."""
        top = tmp / label
        for name, laid in SCRIPTS.items():
            write(top / "scripts" / laid, source(name))

        def tool(name, *a):
            return subprocess.run([sys.executable, str(top / "scripts" / name), *map(str, a)], capture_output=True,
                                  text=True, env=env, stdin=subprocess.DEVNULL, timeout=120)
        repo, wt = top / "main", top / "wt"
        repo.mkdir()
        g(repo, "init", "-q", "-b", "main")
        write(repo / "README.md", "one\n")
        write(repo / ".gitignore", ignored)
        for name, text in files.items():
            write(repo / name, text)
        for name, to in links.items():
            (repo / name).parent.mkdir(parents=True, exist_ok=True)
            (repo / name).symlink_to(to)
        g(repo, "add", "-A")
        g(repo, "commit", "-qm", "init")
        g(repo, "worktree", "add", "-q", "-b", "change/x", str(wt))
        setup = tool("sdd-worktree.py", "setup", repo, wt)
        if setup.returncode and links.get(CFG) != "config":  # setup refuses broken settings too
            raise RuntimeError("setup: " + setup.stderr)
        write(wt / "feature.txt", "the change\n")
        for name, text in edits.items():
            if (wt / name).parent.is_file():  # a folder in place of the file
                (wt / name).parent.unlink()
            write(wt / name, text)
        g(wt, "add", "-A")
        g(wt, "commit", "-qm", "the change")
        head = g(repo, "rev-parse", "HEAD")
        r = tool("sdd-dispatch.py", "land-local", repo, wt, "x")
        try:
            now = (repo / CFG).read_text()
        except OSError:
            now = None
        return r.returncode, r.stdout + r.stderr, now, g(repo, "rev-parse", "HEAD") != head

    trees = {"base": lambda n: g(ROOT, "show", f"{BASE}:global/{n}") + "\n", "new": lambda n: (ROOT / "global" / n).read_text()}
    one, target = {CFG: "../docs/settings"}, {"docs/settings": OLD}
    paths, wait = "worktree.paths: docs/\n", "waits for the owner: "
    merged, edited = (0, "merged ", OLD), (0, "merged ", NEW)
    loop = (1, "not merged: settings: ", None)
    # name, links, files of main, edits, .gitignore, then (code, printed text, settings of main after it) of base and new
    cases = (
        ("The target of a linked config", one, target, {"docs/settings": NEW}, "", edited, (8, wait + "docs/settings\n", OLD)),
        ("A chain", {CFG: "../docs/a", "docs/a": "../set/b"}, {"set/b": OLD}, {"set/b": NEW}, "", edited,
         (8, wait + "set/b\n", OLD)),
        ("A linked folder", {"solo-sdd": "process"}, {"process/config": OLD}, {"process/config": NEW}, "",
         (8, wait + CFG + "\n", OLD), (8, "process/config", OLD)),
        ("The way replaced by a folder", one, target, {"docs/settings/x": "x\n"}, "", (1, "not merged: ", OLD),
         (8, wait + "docs/settings, docs/settings/x\n", OLD)),
        ("A carried target", one, {"docs/settings": paths}, {"docs/settings": paths + NEW}, "docs/\n",
         (0, "merged ", paths + NEW), (8, wait + "docs/settings\n", paths)),
        ("A link out of the folder", {CFG: "../../out"}, {"../out": OLD}, {"README.md": "two\n"}, "", merged, merged),
        ("A link to itself", {CFG: "config"}, {}, {"README.md": "two\n"}, "", loop, loop),
        ("Another file next to the target", one, target, {"docs/other.md": "x\n"}, "", merged, merged))
    for i, (name, links, files, edits, ignored, *wants) in enumerate(cases):
        for (tree, source), (code, text, now) in zip(trees.items(), wants):
            got = scenario(f"{tree}{i}", source, links, files, edits, ignored)
            check(f"{tree}: {name}: code {code}, {'merged' if code == 0 else 'nothing merged'}",
                  got[0] == code and text in got[1] and got[2:] == (now, code == 0) and "Traceback" not in got[1], got)
    print(f"{sum(results)} of {len(results)} checks passed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
