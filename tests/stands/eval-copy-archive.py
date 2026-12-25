#!/usr/bin/env python3
"""Stand of change fix-eval-copy-archive: `sdd-eval.py setup`, run twice as a person runs it, on a temporary project that
tracks solo-sdd/changes/ (finished changes, an open one and the replayed changes); prints what the copies and a
worktree made from one hold. The stand removes its folder."""
import json
import os
import pathlib
import subprocess
import sys
import tempfile

SCRIPT = pathlib.Path(__file__).resolve().parents[2] / "global/sdd_eval.py"
IDS = ["feat-%d" % i for i in range(8)]  # setup takes at least 8 changes
ARCHIVE = "solo-sdd/changes/archive/2026-01-0"
checks = []


def git(repo, *args):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-C", str(repo)] + list(args), check=True,
                          capture_output=True, text=True, stdin=subprocess.DEVNULL).stdout.rstrip("\n")


def put(base, rel, text):
    p = pathlib.Path(base, rel)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


def commit(repo, message):
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", message)
    return git(repo, "rev-parse", "HEAD")


def held(folder):
    ch = pathlib.Path(folder, "solo-sdd/changes")
    return " ".join(sorted(str(p.relative_to(ch)) for g in ("*", "archive/*") for p in ch.glob(g) if p.name != "archive"))


def check(name, got, want):
    checks.append(got == want)
    print("%s %s: %s" % ("ok  " if got == want else "FAIL", name, got or "nothing"))


with tempfile.TemporaryDirectory(prefix="eval-copy-") as tmp:
    tmp = pathlib.Path(tmp).resolve()
    proj = tmp / "proj"
    proj.mkdir()
    git(proj, "init", "-q", "-b", "main")
    put(proj, "AGENTS.md", "# P\n\n## Commands\n\nTests: `true`\n")
    for n in ("1-one", "1-two", "1-three"):
        put(proj, ARCHIVE + n + "/proposal.md", "## Why\nx\n")
    put(proj, "solo-sdd/changes/still-open/proposal.md", "## Why\nx\n")
    commit(proj, "base")
    changes = []
    for i, cid in enumerate(IDS):
        put(proj, "t%d.test.js" % i, "t\n")
        put(proj, ARCHIVE + "2-%s/proposal.md" % cid, "## Depends On\n\n- %s\n" % ("`two`" if i == 7 else "none"))
        put(proj, ARCHIVE + "2-%s/tasks.md" % cid, "- [x] a\n")
        changes.append({"id": cid, "oracle": commit(proj, cid)})
    put(tmp, "set.json", json.dumps({"project": str(proj), "changes": changes}))
    put(tmp, "cfg.json", json.dumps({"name": "stand"}))
    runs = [subprocess.run([sys.executable, str(SCRIPT), "setup", str(tmp / "set.json"), "--config", str(tmp / "cfg.json"),
                            "--out", str(tmp / o)], capture_output=True, text=True, timeout=300, stdin=subprocess.DEVNULL)
            for o in ("o1", "o2")]
    check("exit codes of two setup runs", " ".join(str(r.returncode) for r in runs), "0 0")
    check("lines the second run prints otherwise", " ".join(set(runs[0].stdout.splitlines()) ^ set(runs[1].stdout.splitlines())), "")
    copy, base = tmp / "o1/feat-3", changes[2]["oracle"]
    git(copy, "worktree", "add", "-q", "-b", "w", str(tmp / "wt"))
    check("changes in the copy of feat-3", held(copy), "feat-3")
    check("changes in its worktree", held(tmp / "wt"), "")
    check("changes in the copy of feat-7, which depends on two", held(tmp / "o1/feat-7"), "archive/2026-01-01-two feat-7")
    check("HEAD is the base", str(git(copy, "rev-parse", "HEAD") == base), "True")
    check("commits after the base", git(copy, "log", "--all", "--format=%s", "^" + base), "")
    check("deletions in git status", " ".join(ln for ln in git(copy, "status", "--short").splitlines() if "D" in ln[:2]), "")
    put(copy, ARCHIVE + "3-feat-3/f", "new\n")
    commit(copy, "archive")
    check("the agent's archive folder is committed",
          git(copy, "log", "-1", "--format=", "--name-only", "--", "solo-sdd/changes/archive"), ARCHIVE + "3-feat-3/f")

print("eval-copy-archive: %d of %d checks passed" % (sum(checks), len(checks)))
sys.exit(0 if all(checks) else 1)
