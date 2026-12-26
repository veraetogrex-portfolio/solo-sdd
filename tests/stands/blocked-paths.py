#!/usr/bin/env python3
"""Stand: a file in the way of `init` or `new` is refused before the first write, a link to a new path is used.

Each scenario is a temporary git repository; the real `python3 -m solo_sdd` runs in it as a process with a temporary
HOME. Each line has the exit code, the first output line and the paths that appeared. Every folder is removed at the
end. The last line is `<n> of <n> checks passed`. An argument is the tree whose solo_sdd runs (default: this one).
"""
import os
import shutil
import subprocess
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
INIT, NEW = ["init", "--yes"], ["new", "add-x"]
BEGIN = "<!-- solo-sdd"
CHANGE = {"solo-sdd/nowhere/add-x/%s" % n for n in ("proposal.md", "tasks.md", "verification.md")}
# scenario, files, links, command, exit code, text of the first output line, {path that must appear: text in it}
CASES = [
    ("docs is a link to a file", ["f"], {"docs": "f"}, INIT, 1, "docs is not a folder", {}),
    ("docs is a file", ["docs"], {}, INIT, 1, "docs is not a folder", {}),
    ("solo-sdd is a file", ["solo-sdd"], {}, INIT, 1, "solo-sdd is not a folder", {}),
    ("solo-sdd/changes is a file", ["solo-sdd/changes"], {}, INIT, 1, "solo-sdd/changes is not a folder", {}),
    ("AGENTS.md leads to a new file", [], {"AGENTS.md": "newfile"}, INIT, 0, "",
     {"newfile": BEGIN, "CLAUDE.md": "@AGENTS.md"}),
    ("AGENTS.md leads to a missing CLAUDE.md", [], {"AGENTS.md": "CLAUDE.md"}, INIT, 0, "", {"CLAUDE.md": BEGIN}),
    ("AGENTS.md leads to a new file outside", [], {"AGENTS.md": "../newfile"}, INIT, 1, "AGENTS.md is a link to", {}),
    ("AGENTS.md leads to docs, missing", [], {"AGENTS.md": "docs"}, INIT, 1, "AGENTS.md is a link to docs", {}),
    ("specs leads to a missing CLAUDE.md", [], {"solo-sdd/specs": "../CLAUDE.md"}, INIT, 1,
     "solo-sdd/specs is a link to ../CLAUDE.md", {}),
    ("changes leads to a new folder", ["solo-sdd/project.md"], {"solo-sdd/changes": "nowhere"}, NEW, 0, "",
     dict.fromkeys(CHANGE, "## ")),
    ("changes is a link to a file", ["solo-sdd/f"], {"solo-sdd/changes": "f"}, NEW, 1,
     "solo-sdd/changes is not a folder", {}),
    ("changes leads outside", ["solo-sdd/project.md"], {"solo-sdd/changes": "../../out"}, NEW, 1,
     "solo-sdd/changes is a link to", {}),
]
checks = []


def ok(name, passed, detail):
    checks.append(bool(passed))
    print("%s %s: %s" % ("ok  " if passed else "FAIL", name, detail))


def sdd(repo, tmp, proj, args):
    env = {"PATH": os.environ["PATH"], "HOME": os.path.join(tmp, "home"), "PYTHONPATH": repo,
           "PYTHONDONTWRITEBYTECODE": "1", "GIT_CONFIG_NOSYSTEM": "1", "SOLO_SDD_NO_UPDATE_CHECK": "1"}
    p = subprocess.run([sys.executable, "-m", "solo_sdd", *args], cwd=proj, env=env, stdin=subprocess.DEVNULL,
                       capture_output=True, text=True, timeout=120)
    return p.returncode, p.stdout + p.stderr


def state(root):
    """{path: text, link target or None for a folder} under root, .git left out."""
    out = {}
    for d, dirs, names in os.walk(root):
        dirs[:] = [n for n in dirs if n != ".git"]
        for n in dirs + names:
            p = os.path.join(d, n)
            if os.path.islink(p):
                out[os.path.relpath(p, root)] = "-> " + os.readlink(p)
            elif os.path.isdir(p):
                out[os.path.relpath(p, root)] = None
            else:
                with open(p, encoding="utf-8") as f:
                    out[os.path.relpath(p, root)] = f.read()
    return out


def main():
    repo = os.path.realpath(sys.argv[1]) if len(sys.argv) > 1 else REPO
    tmp = os.path.realpath(tempfile.mkdtemp(prefix="blocked-paths-"))
    try:
        os.mkdir(os.path.join(tmp, "home"))
        for i, (name, files, links, args, want, line, appear) in enumerate(CASES):
            box = os.path.join(tmp, str(i))
            proj = os.path.join(box, "proj")
            os.makedirs(proj)
            subprocess.run(["git", "init", "-q", proj], check=True, capture_output=True, stdin=subprocess.DEVNULL)
            for rel in list(files) + list(links):
                os.makedirs(os.path.dirname(os.path.join(proj, rel)), exist_ok=True)
            for rel in files:
                with open(os.path.join(proj, rel), "w", encoding="utf-8") as f:
                    f.write("keep\n")
            for rel, target in links.items():
                os.symlink(target, os.path.join(proj, rel))
            before = state(box)
            code, out = sdd(repo, tmp, proj, args)
            after, first = state(box), (out.splitlines() or [""])[0]
            new = sorted(set(after) - set(before))
            detail = "exit %d; %s; appeared: %s" % (code, first, ", ".join(new) or "nothing")
            kept = all(after.get(p, "") == v for p, v in before.items())
            if want:
                ok(name, code == want and line in first and "Traceback" not in out and after == before, detail)
                continue
            texts = all(t in (after.get("proj/" + p) or "") for p, t in appear.items())
            ok(name, code == 0 and kept and texts, detail)
            if args == INIT:
                again = sdd(repo, tmp, proj, args)[0]
                ok(name + ", a second run", again == 0 and state(box) == after, "exit %d; files %s" % (
                    again, "unchanged" if state(box) == after else "changed"))
            else:
                listed = sdd(repo, tmp, proj, ["list"])[1].strip()
                ok(name + ", list", listed.startswith("add-x "), listed.splitlines()[0] if listed else "nothing")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("%d of %d checks passed" % (sum(checks), len(checks)))
    return 0 if all(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
