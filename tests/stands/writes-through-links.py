#!/usr/bin/env python3
"""Stand: the commands that write into a project leave a file outside it alone, whatever links the repository holds.

Temporary git repositories hold links to a file outside; the solo-sdd command of this tree runs in each, then the one
of the pinned base commit, which has to change the outside file: the stand sees the defect it is about. The commands
run as processes with a temporary HOME; every folder is removed at the end. The last line is `<n> of <n> checks passed`.
"""
import io
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
BASE = "430a8ad22f84d3a79b429a5b6ae9e395d85b4bb7"
KEEP = "a file of the owner\n"
SPEC = "# cap Specification\n\n## Purpose\nExports.\n\n## Requirements\n\n%s"
REQ = "### Requirement: %s\nThe system SHALL run.\n\n#### Scenario: S\n- **WHEN** a\n- **THEN** b\n"
CHANGE = {
    "proposal.md": "# Proposal\n\n## Why\n\nA reason.\n\n## What Changes\n\n- A change.\n\n## Capabilities\n\n"
                   "### Modified Capabilities\n- `cap`\n\n## Impact\n\n`a.py`\n\n## Out of Scope\n\n- other\n\n"
                   "## Depends On\n\nnone\n\n## Source\n\n\"Do it\"\n",
    "verification.md": "## Live Scenario\n\nRun it.\n\n## Needs\n\nnone\n\n## Fallback\n\nNot needed.\n\n## Result\n\nRan.\n",
    "tasks.md": "## 1. Code\n\n- [x] 1.1 Code\n\n## 2. Acceptance\n\n- [x] 2.1 Live\n- [x] 2.2 Archive\n",
    "specs/cap/spec.md": "## ADDED Requirements\n\n" + REQ % "Two"}
DUP = "name: dup\nabout: finds\npoints: checks\nmode: advice\ncommand: true\n"
checks = []


def ok(name, passed, detail=""):
    checks.append(bool(passed))
    print("%s %s%s" % ("ok  " if passed else "FAIL", name, "" if passed else ": " + detail))


def write(root, rel, text):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def sdd(package, cwd, home, *args):
    env = {"PATH": os.environ["PATH"], "HOME": home, "PYTHONPATH": package, "PYTHONDONTWRITEBYTECODE": "1",
           "GIT_CONFIG_NOSYSTEM": "1", "SOLO_SDD_NO_UPDATE_CHECK": "1"}
    p = subprocess.run([sys.executable, "-m", "solo_sdd", *args], cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                       capture_output=True, text=True, timeout=120)
    return p.returncode, p.stdout + p.stderr


# name, the link in the project, the command, its exit code and what it prints with the fix ({target}: the outside file)
CASES = [
    ("archive", "solo-sdd/specs/cap/spec.md.tmp", ["archive", "demo", "--yes"], 0, "archived solo-sdd/changes/archive/"),
    ("init", "AGENTS.md", ["init", "--yes"], 1, "AGENTS.md is a link to {target}"),
    ("integrations enable", "solo-sdd/rules-block", ["integrations", "enable", "dup"], 1,
     "solo-sdd/rules-block is a link to {target}"),
    ("ignore --write", ".gitignore", ["ignore", "--write"], 1, ".gitignore is a link to {target}"),
]


def case(tmp, package, home, link, args):
    """One repository with link leading to an outside file, args run in it: (exit code, output, outside path, text, project)."""
    place = tempfile.mkdtemp(dir=tmp)
    proj, target = os.path.join(place, "proj"), os.path.join(place, "outside.txt")
    os.makedirs(proj)
    write(place, "outside.txt", KEEP)
    subprocess.run(["git", "init", "-q", proj], check=True, capture_output=True, stdin=subprocess.DEVNULL)
    if args[0] != "init":
        write(proj, "solo-sdd/project.md", "Intent: a toy.\n")
        write(proj, "solo-sdd/specs/cap/spec.md", SPEC % (REQ % "One"))
        for rel, text in CHANGE.items():
            write(proj, "solo-sdd/changes/demo/" + rel, text)
    if args[0] == "integrations":
        code, out = sdd(package, proj, home, "init", "--yes")
        if code:
            raise SystemExit("cannot prepare the project: " + out)
        os.unlink(os.path.join(proj, "solo-sdd", "rules-block"))
        write(place, "outside.txt", KEEP)
        write(proj, "solo-sdd/integrations/dup/integration", DUP)
    os.symlink(target, os.path.join(proj, link))
    code, out = sdd(package, proj, home, *args)
    return code, out, target, read(target), proj


def main():
    tmp = os.path.realpath(tempfile.mkdtemp(prefix="writes-through-links-"))
    try:
        home, old = os.path.join(tmp, "home"), os.path.join(tmp, "base")
        os.makedirs(home)
        data = subprocess.run(["git", "-C", REPO, "archive", BASE], check=True, capture_output=True).stdout
        with tarfile.open(fileobj=io.BytesIO(data)) as t:
            t.extractall(old)
        for name, link, args, want, says in CASES:
            code, out, target, text, proj = case(tmp, REPO, home, link, args)
            ok("%s: the outside file keeps its bytes" % name, text == KEEP, repr(text[:80]))
            ok("%s: exit %d and the line" % (name, want), code == want and says.format(target=target) in out, out)
            if name == "archive":
                spec = os.path.join(proj, "solo-sdd/specs/cap/spec.md")
                ok("archive: the main spec is a regular file with the new text",
                   not os.path.islink(spec) and "Requirement: Two" in read(spec))
            if name == "init":
                ok("init: no file is created", sorted(os.listdir(proj)) == [".git", "AGENTS.md"], str(os.listdir(proj)))
            text = case(tmp, old, home, link, args)[3]
            ok("%s: base %s changes the outside file" % (name, BASE[:7]), text != KEEP)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("%d of %d checks passed" % (sum(checks), len(checks)))
    return 0 if all(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
