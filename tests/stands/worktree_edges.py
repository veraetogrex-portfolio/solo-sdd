#!/usr/bin/env python3
"""Stand of change fix-worktree-transport-edges: the real global/sdd_worktree.py run as a command on temporary
repositories through its four edge cases. One PASS or FAIL line per case with the command's own output line, then the
summary; the temporary folder is made and removed here. SDD_WORKTREE_SCRIPT names another copy of the script."""
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

SCRIPT = os.environ.get("SDD_WORKTREE_SCRIPT") or str(pathlib.Path(__file__).resolve().parents[2] / "global/sdd_worktree.py")
GENV = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t",
            GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
ARCHIVED = "solo-sdd/changes/archive/2026-01-01-old/tasks.md"
SPEC = "solo-sdd/specs/cap/spec.md"
FILES = {ARCHIVED: "old\n", SPEC: "s\n", "solo-sdd/changes/x/tasks.md": "t\n", "AGENTS.md": "a\n",
         "vendor/notes.md": "v\n", "solo-sdd/config": "worktree.links: node_modules, vendor\n"}


def call(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, env=GENV, stdin=subprocess.DEVNULL, timeout=60)


def git(repo, *args):
    r = call(["git", "-C", str(repo), *args])
    if r.returncode:
        raise SystemExit("git %s: %s" % (args[0], r.stderr))


def script(cmd, main, wt):
    return call([sys.executable, SCRIPT, cmd, str(main), str(wt)])


def put(base, rel, text):
    p = base / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


def made(root):
    """(MAIN, WORKTREE after setup) in root."""
    main, wt = root / "main", root / "wt"
    main.mkdir(parents=True)
    git(main, "init", "-q", "-b", "main")
    put(main, ".gitignore", "solo-sdd/\nAGENTS.md\nvendor/notes.md\n")
    git(main, "add", "-A")
    git(main, "commit", "-qm", "init")
    for rel, text in FILES.items():
        put(main, rel, text)
    git(main, "worktree", "add", "-q", "-b", "change/x", str(wt))
    r = script("setup", main, wt)
    if r.returncode:
        raise SystemExit("setup: " + r.stderr)
    return main, wt


def archived_gone(root):
    main, wt = made(root)
    shutil.rmtree((wt / ARCHIVED).parent)
    r = script("transport", main, wt)
    return r.returncode == 0 and (main / ARCHIVED).exists() and r.stdout == "transported: copied 0, merged 0, deleted 0\n", r.stdout


def symlinked(root):
    main, wt = made(root)
    put(root, "outside/tasks.md", "outside\n")
    put(root, "outside.md", "outside\n")
    (wt / SPEC).unlink()
    (wt / SPEC).symlink_to(root / "outside.md")
    shutil.rmtree(wt / "solo-sdd/changes/x")
    (wt / "solo-sdd/changes/x").symlink_to(root / "outside")
    put(main, SPEC, "M\n")
    r1, r2 = script("refresh", main, wt), script("transport", main, wt)
    names = ("solo-sdd/changes/x/tasks.md", SPEC)
    ok = (r1.returncode, r2.returncode) == (0, 0) and all(n in r.stderr for n in names for r in (r1, r2)) \
        and all(n + " (symlink)" in r2.stdout for n in names) \
        and (main / SPEC).read_text() == "M\n" and (main / names[0]).read_text() == "t\n" \
        and {(root / x).read_text() for x in ("outside.md", "outside/tasks.md")} == {"outside\n"}
    return ok, r2.stdout


def unopenable(root):
    main, wt = made(root)
    put(wt, SPEC, "s2\n")
    (main / "AGENTS.md").chmod(0)
    r1, r2 = script("transport", main, wt), script("remove", main, wt)
    ok = r1.returncode == 1 and r2.returncode == 0 and all("AGENTS.md cannot be opened" in r.stderr for r in (r1, r2)) \
        and (main / SPEC).read_text() == "s\n" and not wt.exists()
    return ok, r1.stderr or r1.stdout


def linked_setting(root):
    main, wt = made(root)
    ok = (wt / "vendor").is_symlink() and not (root / "wt.base/vendor").exists()
    return ok, "vendor -> " + os.path.basename(os.path.realpath(wt / "vendor"))


def main():
    cases = (("an archived folder gone", archived_gone), ("a symlinked file and folder", symlinked),
             ("an unopenable AGENTS.md", unopenable), ("vendor/notes.md under worktree.links", linked_setting))
    root, good = pathlib.Path(tempfile.mkdtemp(prefix="worktree-edges-")), 0
    try:
        for i, (name, case) in enumerate(cases):
            ok, line = case(root / str(i))
            good += ok
            print("%s %s: %s" % ("PASS" if ok else "FAIL", name, (line.strip().splitlines() or [""])[0]))
    finally:
        shutil.rmtree(root, ignore_errors=True)
    print("worktree edges: %d/%d" % (good, len(cases)))
    return 0 if good == len(cases) else 1


if __name__ == "__main__":
    sys.exit(main())
