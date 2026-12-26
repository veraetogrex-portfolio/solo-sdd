#!/usr/bin/env python3
"""Stand: a project file that is a link through a missing folder is refused, a link to a new file is written through.

Each case is a temporary git repository with its links; the real `python3 -m solo_sdd` of this tree runs in it as a
process with a temporary HOME. Every folder is removed at the end. The last line is `<n> of <n> checks passed`.
"""
import os
import shutil
import subprocess
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
INIT, IGNORE = ["init", "--yes"], ["ignore", "--write"]
# the scenario, the target of .gitignore, the command
REFUSED = [("a dangling link in the middle", "a/../b", INIT), ("a dangling link in the middle", "a/../b", IGNORE),
           ("a file under a dangling link", "a/x", INIT), ("a file in the middle", "f/../b", INIT),
           ("a file named as a folder", "new/", INIT)]
checks = []


def ok(name, passed, detail=""):
    checks.append(bool(passed))
    print("%s %s%s" % ("ok  " if passed else "FAIL", name, "" if passed else ": " + detail))


def project(tmp, links):
    """A new repository with the file f, the folder have and the links {name: target}."""
    proj = tempfile.mkdtemp(dir=tmp)
    subprocess.run(["git", "init", "-q", proj], check=True, capture_output=True, stdin=subprocess.DEVNULL)
    os.mkdir(os.path.join(proj, "have"))
    with open(os.path.join(proj, "f"), "w", encoding="utf-8") as f:
        f.write("keep\n")
    for name, target in links.items():
        os.symlink(target, os.path.join(proj, name))
    return proj


def sdd(tmp, proj, args):
    env = {"PATH": os.environ["PATH"], "HOME": os.path.join(tmp, "home"), "PYTHONPATH": REPO,
           "PYTHONDONTWRITEBYTECODE": "1", "GIT_CONFIG_NOSYSTEM": "1", "SOLO_SDD_NO_UPDATE_CHECK": "1"}
    p = subprocess.run([sys.executable, "-m", "solo_sdd", *args], cwd=proj, env=env, stdin=subprocess.DEVNULL,
                       capture_output=True, text=True, timeout=120)
    return p.returncode, p.stdout + p.stderr


def read(proj, rel):
    """The text of a file as the system opens it, or None."""
    try:
        with open(os.path.join(proj, rel), encoding="utf-8") as f:
            return f.read()
    except OSError:
        return None


def main():
    tmp = os.path.realpath(tempfile.mkdtemp(prefix="link-through-missing-"))
    try:
        os.mkdir(os.path.join(tmp, "home"))
        for name, target, args in REFUSED:
            proj = project(tmp, {"a": "nowhere", ".gitignore": target})
            before = sorted(os.listdir(proj))
            code, out = sdd(tmp, proj, args)
            name = "%s, %s" % (name, " ".join(args))
            ok(name + ": exit 1 and the link", code == 1 and ".gitignore is a link to %s that" % target in out, out)
            ok(name + ": nothing written", sorted(os.listdir(proj)) == before and read(proj, "f") == "keep\n",
               str(sorted(os.listdir(proj))))
        proj = project(tmp, {"c": "have/new.md", ".gitignore": "c"})
        code, out = sdd(tmp, proj, INIT)
        ok("a link to a new file: exit 0, the link reads the block", code == 0 and "solo-sdd" in (
            read(proj, "have/new.md") or "") and os.path.islink(os.path.join(proj, ".gitignore")), out)
        for target in ("area", "area/"):
            proj = project(tmp, {"docs": target})
            code, out = sdd(tmp, proj, INIT)
            ok("a link to a new folder %s: exit 0, the file is in it" % target,
               code == 0 and read(proj, "area/waiting.md") and os.path.islink(os.path.join(proj, "docs")), out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("%d of %d checks passed" % (sum(checks), len(checks)))
    return 0 if all(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
