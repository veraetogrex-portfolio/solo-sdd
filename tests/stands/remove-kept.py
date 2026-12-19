#!/usr/bin/env python3
"""Stand of change fix-remove-untransported: the real `sdd_worktree.py` (`setup`, `transport`, `remove`) and
`sdd_dispatch.py land-local` run as the dispatcher runs them, on temporary repositories whose `.env` is ignored and
differs between MAIN and WORKTREE; first the base commit's `sdd_worktree.py` (taken by `git show`), then this tree's.
Nothing is pushed. The temporary folder is made and removed by the stand; the last line is the summary."""
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[2]
PY = sys.executable
BASE = "069a8d5"
ENV = ".env"
GENV = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t",
            GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", PYTHONPATH=str(REPO))
checks = []


def check(text, ok):
    checks.append(ok)
    print(("ok   " if ok else "FAIL ") + text)


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo)] + list(args), capture_output=True, text=True, env=GENV,
                          stdin=subprocess.DEVNULL)


def script(path, cmd, main, wt):
    return subprocess.run([PY, str(path), cmd, str(main), str(wt)], capture_output=True, text=True, env=GENV,
                          stdin=subprocess.DEVNULL, timeout=120)


def repo(root):
    """R with .env ignored and one commit (a solo-sdd tree for land-local's validate), R/.env = A=1."""
    r = root / "R"
    r.mkdir(parents=True)
    git(r, "init", "-q", "-b", "main")
    (r / ".gitignore").write_text(ENV + "\n")
    (r / "solo-sdd/specs").mkdir(parents=True)
    (r / "solo-sdd/project.md").write_text("# Project\n")
    git(r, "add", "-A")
    git(r, "commit", "-qm", "init")
    (r / ENV).write_text("A=1\n")
    return r


def worktree(sw, r, wt, branch, text):
    git(r, "worktree", "add", "-q", str(wt), "-b", branch)
    assert script(sw, "setup", r, wt).returncode == 0
    (wt / ENV).write_text(text)
    os.chmod(wt / ENV, 0o600)


def kept_folder(r, wt):
    return r / ".git/sdd-kept" / ("%s-%s" % (wt.name, git(wt, "rev-parse", "HEAD").stdout.strip()[:12]))


def mode(p):
    return oct(os.stat(p).st_mode & 0o777)


def holding(root, text):
    return [str(p) for p in root.rglob("*") if p.is_file() and not p.is_symlink() and text in p.read_text(errors="replace")]


tmp = pathlib.Path(tempfile.mkdtemp(prefix="remove-kept-"))
try:
    old = tmp / "base/sdd_worktree.py"
    old.parent.mkdir()
    old.write_text(subprocess.run(["git", "-C", str(REPO), "show", BASE + ":global/sdd_worktree.py"], capture_output=True,
                                  text=True, check=True).stdout)
    new = REPO / "global/sdd_worktree.py"

    # steps 1-2: the base loses the worktree's .env
    r = repo(tmp / "s2")
    wt = tmp / "s2/wt-a"
    worktree(old, r, wt, "change/a", "C=3\n")
    t, m = script(old, "transport", r, wt), script(old, "remove", r, wt)
    check("base %s: transport prints %r" % (BASE, t.stdout.strip()), "not transported: .env" in t.stdout)
    check("base %s: remove prints %r, code %d" % (BASE, m.stdout.strip(), m.returncode),
          m.stdout == "worktree removed\n" and m.returncode == 0)
    check("base %s: no sdd-kept folder, the C=3 text exists nowhere: %s" % (BASE, holding(tmp / "s2", "C=3")),
          not (r / ".git/sdd-kept").exists() and not holding(tmp / "s2", "C=3"))

    # step 3: the branch keeps it
    r = repo(tmp / "s3")
    wt = tmp / "s3/wt-a"
    worktree(new, r, wt, "change/a", "C=3\n")
    kept = kept_folder(r, wt)
    script(new, "transport", r, wt)
    m = script(new, "remove", r, wt)
    check("branch: remove prints %r, code %d" % (m.stdout.strip(), m.returncode),
          m.stdout == "kept: %s: .env\nworktree removed\n" % kept and m.returncode == 0)
    check("branch: kept .env holds %r with mode %s in a folder of mode %s, R/.env holds %r"
          % ((kept / ENV).read_text(), mode(kept / ENV), mode(kept), (r / ENV).read_text()),
          (kept / ENV).read_text() == "C=3\n" and mode(kept / ENV) == "0o600" and mode(kept) == "0o700"
          and (r / ENV).read_text() == "A=1\n" and not wt.exists())

    # step 4: a failed copy deletes nothing; a locked worktree fails after the copy
    r = repo(tmp / "s4")
    wt = tmp / "s4/wt-a"
    worktree(new, r, wt, "change/a", "C=3\n")
    kept = kept_folder(r, wt)
    (r / ".git/sdd-kept").write_text("a file\n")
    m = script(new, "remove", r, wt)
    left = [str(p) for p in (wt, pathlib.Path(str(wt) + ".base"), pathlib.Path(str(wt) + ".start")) if p.exists()]
    check("branch: copy onto a file: code %d, stderr %r, in place: %d of 3" % (m.returncode, m.stderr.strip(), len(left)),
          m.returncode == 1 and str(kept) in m.stderr and len(left) == 3)
    (r / ".git/sdd-kept").unlink()
    git(r, "worktree", "lock", "--reason", "locked", str(wt))
    m = script(new, "remove", r, wt)
    check("branch: locked worktree: code %d, stdout %r, stderr %r" % (m.returncode, m.stdout.strip(), m.stderr.strip()),
          m.returncode == 1 and m.stdout == "kept: %s: .env\n" % kept and os.path.isdir(str(wt) + ".base"))

    # step 5: the repeat reuses the folder
    git(r, "worktree", "unlock", str(wt))
    (wt / ENV).write_text("D=4\n")
    m = script(new, "remove", r, wt)
    check("branch: repeat: code %d, kept .env holds %r, .base and .start gone" % (m.returncode, (kept / ENV).read_text()),
          m.returncode == 0 and (kept / ENV).read_text() == "D=4\n"
          and not os.path.exists(str(wt) + ".base") and not os.path.exists(str(wt) + ".start"))

    # step 6: land-local passes the kept line; broken settings do not block
    r = repo(tmp / "s6")
    wt = tmp / "s6/wt-b"
    worktree(new, r, wt, "change/b", "E=5\n")
    (wt / "b.txt").write_text("b\n")
    git(wt, "add", "b.txt")
    git(wt, "commit", "-qm", "b")
    kept = kept_folder(r, wt)
    p = subprocess.run([PY, str(REPO / "global/sdd_dispatch.py"), "land-local", str(r), str(wt), "b"], capture_output=True,
                       text=True, env=GENV, stdin=subprocess.DEVNULL, timeout=300)
    line = "kept: %s: .env" % kept
    check("branch: land-local code %d, prints %r" % (p.returncode, line if line in p.stdout else p.stdout.strip()[-300:]),
          p.returncode == 0 and line in p.stdout.splitlines())
    wt = tmp / "s6/wt-c"
    worktree(new, r, wt, "change/c", "F=6\n")
    kept = kept_folder(r, wt)
    (r / "solo-sdd/config").write_text("delivery.mode: maybe\n")
    m = script(new, "remove", r, wt)
    check("branch: broken settings: code %d, stdout %r, stderr %r" % (m.returncode, m.stdout.strip(), m.stderr.strip()),
          m.returncode == 0 and "kept: %s: .env\n" % kept in m.stdout and "settings" in m.stderr and not wt.exists())
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print("remove-kept: %d of %d checks passed" % (sum(map(bool, checks)), len(checks)))
sys.exit(0 if all(checks) else 1)
