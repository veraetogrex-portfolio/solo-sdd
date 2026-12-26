#!/usr/bin/env python3
"""Live Scenario of fix-owner-gate-agents-link: a change gives the project a setting past the owner through the target of a
linked AGENTS.md, through agents.md, or through a text merge no side of which has it. The real sdd_dispatch.py land-local,
sdd_pr.py and sdd_worktree.py with real git in temporary repositories without a remote: the scripts of the pinned base
merge all three, this tree's wait for the owner.

Usage: /usr/bin/python3 tests/stands/owner-gate-agents-link.py (from the repository root)
Prints one line per check and `<n> of <n> checks passed`; code 0 when all passed. The stand creates and removes its
temporary folder itself."""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = "866ff28b71e21ac3fac33da1adba82578f282c01"
SCRIPTS = {"sdd_dispatch.py": "sdd-dispatch.py", "sdd_pr.py": "sdd-pr.py", "sdd_worktree.py": "sdd-worktree.py"}
PREPARE = "- Prepare: `sh x.sh`\n"
AGENTS = "# p\n\n## Working copy\n\n- One folder.\n"
LONG = AGENTS + "\n## Notes\n\n" + "".join(f"line {n}\n" for n in range(9))  # the two edits do not touch


def main():
    tmp = Path(tempfile.mkdtemp(prefix="stand-agentslink-")).resolve()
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

    def scenario(label, source, base, edit, later):
        """land-local of a branch edit(wt) made, with the scripts source(name) gives; base(repo) makes the first commit and
        later(repo), if any, one in main after the branch was cut: (code, output, MAIN moved)."""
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
        base(repo)
        g(repo, "add", "-A")
        g(repo, "commit", "-qm", "init")
        g(repo, "worktree", "add", "-q", "-b", "change/x", str(wt))
        setup = tool("sdd-worktree.py", "setup", repo, wt)
        if setup.returncode:
            raise RuntimeError("setup: " + setup.stderr)
        edit(wt)
        g(wt, "add", "-A")
        g(wt, "commit", "-qm", "the change")
        if later:
            later(repo)
            g(repo, "add", "-A")
            g(repo, "commit", "-qm", "main moved")
        head = g(repo, "rev-parse", "HEAD")
        r = tool("sdd-dispatch.py", "land-local", repo, wt, "x")
        return r.returncode, r.stdout + r.stderr, g(repo, "rev-parse", "HEAD") != head

    trees = {"base": lambda n: g(ROOT, "show", f"{BASE}:global/{n}") + "\n", "new": lambda n: (ROOT / "global" / n).read_text()}
    def linked(repo):
        write(repo / "docs/rules.md", AGENTS)
        (repo / "AGENTS.md").symlink_to("docs/rules.md")

    def text(content, name="AGENTS.md"):
        return lambda folder: write(folder / name, content)
    cases = (("the target of a linked AGENTS.md", "docs/rules.md (worktree.prepare)", linked, text(AGENTS + PREPARE, "docs/rules.md"), None),
             ("agents.md next to no AGENTS.md", "agents.md (worktree.prepare)", lambda repo: None, text(AGENTS + PREPARE, "agents.md"), None),
             ("a merged Prepare: neither side has", "AGENTS.md (worktree.prepare)", text(LONG),
              text(LONG.replace("## Notes\n", "")), text(LONG + PREPARE)),
             ("only a lesson in the target", None, linked, text(AGENTS + "\n## Lessons\n\n- One sentence.\n", "docs/rules.md"), None))
    for tree, source in trees.items():
        for i, (name, path, base, edit, later) in enumerate(cases):
            code, out, moved = scenario(f"{tree}{i}", source, base, edit, later)
            if tree == "base" or path is None:
                check(f"{tree}: {name}: merged with code 0", code == 0 and moved, (code, out))
            else:
                check(f"{tree}: {name}: code 8 names {path}", code == 8 and f"waits for the owner: {path}\n" in out, (code, out))
                check(f"{tree}: {name}: main stays on its commit", not moved, out)
    print(f"{sum(results)} of {len(results)} checks passed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
