#!/usr/bin/env python3
"""Live Scenario of fix-owner-gate-blind-spots: a change carries a file into an owner-only folder through a link it
commits. The real sdd_dispatch.py land-local, sdd_pr.py and sdd_worktree.py with real git in a temporary repository
without a remote: this tree's scripts refuse and leave secret/ as it was, the scripts of the pinned base let it in.

Usage: /usr/bin/python3 tests/stands/owner-gate-links.py (from the repository root)
Prints one line per check and `<n> of <n> checks passed`; code 0 when all passed. The stand creates and removes its
temporary folder itself."""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = "430a8ad22f84d3a79b429a5b6ae9e395d85b4bb7"
SCRIPTS = {"sdd_dispatch.py": "sdd-dispatch.py", "sdd_pr.py": "sdd-pr.py", "sdd_worktree.py": "sdd-worktree.py"}


def main():
    tmp = Path(tempfile.mkdtemp(prefix="stand-ownerlinks-")).resolve()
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

    def scenario(label, source):
        """land-local of the change with the scripts source(name) gives: (code, output, files of secret/, MAIN moved)."""
        top = tmp / label
        for name, laid in SCRIPTS.items():
            write(top / "scripts" / laid, source(name))

        def tool(name, *a):
            return subprocess.run([sys.executable, str(top / "scripts" / name), *map(str, a)], capture_output=True,
                                  text=True, env=env, stdin=subprocess.DEVNULL, timeout=120)
        repo, wt = top / "main", top / "wt"
        repo.mkdir()
        g(repo, "init", "-q", "-b", "main")
        write(repo / ".gitignore", "solo-sdd/\nnotes/\n")
        write(repo / "secret/a.md", "the owner's\n")
        g(repo, "add", "-A")
        g(repo, "commit", "-qm", "init")
        write(repo / "solo-sdd/config", "delivery.owner-only: secret/**\nworktree.paths: notes\n")
        write(repo / "notes/plan.md", "plan\n")
        g(repo, "worktree", "add", "-q", "-b", "change/x", str(wt))
        setup = tool("sdd-worktree.py", "setup", repo, wt)
        if setup.returncode:
            raise RuntimeError("setup: " + setup.stderr)
        (wt / "notes/s").symlink_to("../secret")
        g(wt, "add", "-f", "notes/s")
        g(wt, "commit", "-qm", "a link")
        g(wt, "update-index", "--skip-worktree", "notes/s")
        (wt / "notes/s").unlink()
        write(wt / "notes/s/new.md", "past the owner\n")
        head = g(repo, "rev-parse", "HEAD")
        r = tool("sdd-dispatch.py", "land-local", repo, wt, "x")
        return r.returncode, r.stdout + r.stderr, sorted(os.listdir(repo / "secret")), g(repo, "rev-parse", "HEAD") != head

    code, out, secret, _ = scenario("base", lambda n: g(ROOT, "show", f"{BASE}:global/{n}") + "\n")
    check("base: land-local puts new.md into secret/", code == 0 and secret == ["a.md", "new.md"], (code, out, secret))
    code, out, secret, moved = scenario("new", lambda n: (ROOT / "global" / n).read_text())
    check("new: land-local gives code 1", code == 1, (code, out))
    check("new: the refusal names notes/s/new.md", "a symlink in MAIN, nothing transported: notes/s/new.md" in out, out)
    check("new: secret/ is as it was", secret == ["a.md"], secret)
    check("new: the merge is undone", not moved, out)
    print(f"{sum(results)} of {len(results)} checks passed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
