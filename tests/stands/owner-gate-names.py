#!/usr/bin/env python3
"""Live Scenario of fix-owner-gate-path-forms: a change writes an owner-only path in another letter case, or commits a
link in place of the settings folder. The real sdd_dispatch.py land-local, sdd_pr.py and sdd_worktree.py with real git in
temporary repositories without a remote: the scripts of the pinned base merge both, this tree's wait for the owner.

Usage: /usr/bin/python3 tests/stands/owner-gate-names.py (from the repository root)
Prints one line per check and `<n> of <n> checks passed`; code 0 when all passed. The stand creates and removes its
temporary folder itself."""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = "2938c60d2a983fcd5f6148cbe1cbfe20c252205b"
SCRIPTS = {"sdd_dispatch.py": "sdd-dispatch.py", "sdd_pr.py": "sdd-pr.py", "sdd_worktree.py": "sdd-worktree.py"}


def main():
    tmp = Path(tempfile.mkdtemp(prefix="stand-ownernames-")).resolve()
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

    def scenario(label, source, config, edit):
        """land-local of a branch edit(wt) made, with the scripts source(name) gives: (code, output, MAIN moved)."""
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
        write(repo / "docs/set/config", "delivery.merge-by: agent\n")
        if config:  # tracked: the transfer does not carry it
            write(repo / "solo-sdd/config", config)
        g(repo, "add", "-A")
        g(repo, "commit", "-qm", "init")
        g(repo, "worktree", "add", "-q", "-b", "change/x", str(wt))
        setup = tool("sdd-worktree.py", "setup", repo, wt)
        if setup.returncode:
            raise RuntimeError("setup: " + setup.stderr)
        edit(wt)
        g(wt, "add", "-A")
        g(wt, "commit", "-qm", "the change")
        head = g(repo, "rev-parse", "HEAD")
        r = tool("sdd-dispatch.py", "land-local", repo, wt, "x")
        return r.returncode, r.stdout + r.stderr, g(repo, "rev-parse", "HEAD") != head

    trees = {"base": lambda n: g(ROOT, "show", f"{BASE}:global/{n}") + "\n", "new": lambda n: (ROOT / "global" / n).read_text()}
    secret = "delivery.owner-only: secret/**\n"
    cases = (("another letter case", secret, "Secret/new.md", lambda wt: write(wt / "Secret/new.md", "past the owner\n")),
             ("a link at solo-sdd", None, "solo-sdd", lambda wt: (wt / "solo-sdd").symlink_to("docs/set")),
             ("only README.md", secret, None, lambda wt: write(wt / "README.md", "two\n")))
    for tree, source in trees.items():
        for i, (name, config, path, edit) in enumerate(cases):
            code, out, moved = scenario(f"{tree}{i}", source, config, edit)
            if tree == "base" or path is None:
                check(f"{tree}: {name}: merged with code 0", code == 0 and moved, (code, out))
            else:
                check(f"{tree}: {name}: code 8 names {path}", code == 8 and f"waits for the owner: {path}\n" in out, (code, out))
                check(f"{tree}: {name}: main stays on its commit", not moved, out)
    print(f"{sum(results)} of {len(results)} checks passed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
