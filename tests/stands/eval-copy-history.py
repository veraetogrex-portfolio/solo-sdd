#!/usr/bin/env python3
"""Stand of change fix-eval-copy-reflog: `sdd-eval.py setup`, run as a person runs it, on a temporary project with a merge
and a tag per change, starts no model; prints what git shows of the later history in two copies: of the change whose
oracle is the tip of main and of one below it. The stand removes its folder."""
import json
import pathlib
import subprocess
import sys
import tempfile

SCRIPT = pathlib.Path(__file__).resolve().parents[2] / "global/sdd_eval.py"
IDS = ["feat-%d" % i for i in range(8)]  # setup takes at least 8 changes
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


def first(text):
    return {ln.split()[0] for ln in text.splitlines()}


def check(name, ok, seen):
    checks.append(bool(ok))
    print("%s %s: %s" % ("ok  " if ok else "FAIL", name, seen))


with tempfile.TemporaryDirectory(prefix="eval-history-") as tmp:
    tmp = pathlib.Path(tmp).resolve()
    proj = tmp / "proj"
    proj.mkdir()
    git(proj, "init", "-q", "-b", "main")
    put(proj, "AGENTS.md", "# P\n\n## Commands\n\nTests: `true`\n")
    commit(proj, "base")
    changes = []
    for i, cid in enumerate(IDS):
        git(proj, "checkout", "-q", "-b", "change/" + cid)
        put(proj, "t%d.test.js" % i, "finished work of %s\n" % cid)
        put(proj, "solo-sdd/changes/archive/2026-01-01-%s/tasks.md" % cid, "- [x] a\n")
        commit(proj, "work of " + cid)
        git(proj, "checkout", "-q", "main")
        git(proj, "merge", "-q", "--no-ff", "-m", cid, "change/" + cid)
        git(proj, "tag", "v%d" % i)
        changes.append({"id": cid, "oracle": git(proj, "rev-parse", "HEAD")})
    put(tmp, "set.json", json.dumps({"project": str(proj), "changes": changes}))
    put(tmp, "cfg.json", json.dumps({"name": "stand"}))
    run = subprocess.run([sys.executable, str(SCRIPT), "setup", str(tmp / "set.json"), "--config", str(tmp / "cfg.json"),
                          "--out", str(tmp / "out")], capture_output=True, text=True, timeout=300, stdin=subprocess.DEVNULL)
    check("setup", run.returncode == 0, "exit %d%s" % (run.returncode, run.stderr))
    for name, i in (("oracle at the tip of main", 7), ("oracle below the tip", 3)):
        copy, base = tmp / "out" / IDS[i], git(proj, "rev-parse", changes[i]["oracle"] + "^1")
        known = first(git(proj, "rev-list", base))
        reflog = first(git(copy, "log", "-g", "--all", "--format=%H"))
        check(name + ", the reflog", reflog and reflog <= known,
              "%d hashes, %d outside the base history" % (len(reflog), len(reflog - known)))
        have = first(git(copy, "cat-file", "--batch-all-objects", "--batch-check"))
        want = first(git(proj, "rev-list", "--objects", base))
        check(name + ", the objects", have == want,
              "%d in the copy, %d of them later, %d of the base missing" % (len(have), len(have - want), len(want - have)))
        log = git(copy, "log", "--format=%H")
        check(name + ", the base history", log == git(proj, "log", "--format=%H", base), "%d commits" % len(log.split()))

print("eval-copy-history: %d of %d checks passed" % (sum(checks), len(checks)))
sys.exit(0 if all(checks) else 1)
