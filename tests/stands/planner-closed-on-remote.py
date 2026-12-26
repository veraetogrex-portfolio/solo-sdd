#!/usr/bin/python3
"""Live stand of change fix-planner-closed-on-remote: a change archived and merged on origin is not launched again.

A temporary bare origin, a main folder with the open changes `add-x` and `add-y` (depends on `add-x`) and a second clone
that archives `add-x` with the repository's `solo-sdd archive` and pushes. The repository's planner runs in the main
folder before the fetch, after it and after the pull; the folder is removed; the last line is the summary.
"""
import os, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPT = os.path.join(ROOT, "global", "sdd_dispatch_plan.py")
REASON = "  add-x — closed on origin/main: update the local branch"
SPEC = """## Purpose

The greeting the stand uses as the behaviour of a change that gets archived.

## ADDED Requirements

### Requirement: Greeting
The tool SHALL print a greeting.

#### Scenario: A run
- **WHEN** the tool runs
- **THEN** it prints `hello`
"""
checks = []


def run(cwd, *cmd):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL,
                       env=dict(os.environ, PYTHONPATH=ROOT))
    if r.returncode:
        sys.exit("exit %d: %s\n%s%s" % (r.returncode, " ".join(cmd), r.stdout, r.stderr))
    return r.stdout


def git(cwd, *args):
    return run(cwd, "git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *args)


def put(root, rel, text):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def change(root, cid, deps):
    d = "solo-sdd/changes/" + cid
    put(root, d + "/proposal.md", "# Proposal\n" + "".join("\n## %s\n\n%s\n" % s for s in (
        ("Why", "A stand."), ("What Changes", "- A greeting."), ("Impact", "`%s.py`" % cid), ("Out of Scope", "- None."),
        ("Depends On", deps), ("Source", "\"a stand\""))))
    put(root, d + "/tasks.md", "# Tasks\n\n## 1. Code\n\n- [x] 1.1 Greeting\n\n## 2. Acceptance\n\n- [x] 2.1 Run\n- [x] 2.2 Archive\n")
    put(root, d + "/verification.md", "# Verification\n" + "".join("\n## %s\n\n%s\n" % s for s in (
        ("Live Scenario", "1. `true`: exit code 0."), ("Needs", "none"), ("Fallback", "none"), ("Result", "Passed."),
        ("Not Verified", "nothing"), ("Decisions Without Owner", "none"))))
    put(root, d + "/specs/%s/spec.md" % cid, SPEC)


def plan(main):
    """The planner's lines from `launch:` on."""
    out = run(main, sys.executable, SCRIPT, main)
    lines = out[out.index("launch:"):].splitlines()
    print("\n".join("     " + ln for ln in lines))
    return lines


def check(name, ok):
    checks.append(ok)
    print(("ok   " if ok else "FAIL ") + name)


tmp = tempfile.mkdtemp(prefix="planner-closed-on-remote-")
try:
    origin, main, other = (os.path.join(tmp, n) for n in ("origin.git", "main", "other"))
    git(tmp, "init", "-q", "--bare", "-b", "main", origin)
    git(tmp, "init", "-q", "-b", "main", main)
    put(main, "solo-sdd/config", "delivery.mode: pr\n")
    change(main, "add-x", "none")
    change(main, "add-y", "`add-x`")
    git(main, "add", "-A")
    git(main, "commit", "-qm", "two changes")
    git(main, "remote", "add", "origin", origin)
    git(main, "push", "-q", "-u", "origin", "main")

    git(tmp, "clone", "-q", origin, other)
    run(other, sys.executable, "-m", "solo_sdd", "archive", "add-x", "--yes")
    git(other, "add", "-A")
    git(other, "commit", "-qm", "add-x: archived")
    git(other, "push", "-q", "origin", "main")

    check("before the fetch add-x is issued", "launch: add-x" in plan(main))
    git(main, "fetch", "-q", "origin")
    lines = plan(main)
    check("after the fetch add-x waits as closed", "launch: none" in lines and REASON in lines)
    check("after the fetch add-y depends on add-x", "  add-y — depends on add-x" in lines)
    git(main, "pull", "-q", "--ff-only", "origin", "main")
    lines = plan(main)
    check("after the pull add-x is in neither list and add-y is issued",
          "launch: add-y" in lines and not any("add-x" in ln for ln in lines))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("%d of %d checks passed" % (sum(checks), len(checks)))
sys.exit(0 if len(checks) == 4 and all(checks) else 1)
