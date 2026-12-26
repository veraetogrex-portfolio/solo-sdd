#!/usr/bin/env python3
"""Stand of change fix-layout-backups-and-source: backup modes, the wrapper's imports, a copy that cannot be reached.

The real `sync.py` and `python3 -m solo_sdd` on temporary homes the stand creates and removes, never the real one:
  1. install --hooks over a 0600 settings.json and sync.py push --force over an edited 0600 skill: both backups are 0600;
  2. a clone two folders below a planted json.py: sync.py status does not run it and prints what solo-sdd status prints;
  3. a skill folder with mode 000: uninstall and uninstall --purge name the copy, exit 1 and keep the state; the repeat
     on the opened folder removes the copy and the data.
As root step 3 proves nothing: it is named as skipped, is not counted as passed and the exit code is 1.
"""
import os, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
COPY = ".claude/skills/ship/SKILL.md"
DATA = ".local/share/solo-sdd"
checks = []


def check(name, good, detail=""):
    checks.append(good)
    print(("ok   " if good else "FAIL ") + name + ("" if good or not detail else ": " + detail.strip()[-600:]))


def run(home, *args, root=ROOT):
    p = subprocess.run([sys.executable, "-B", *args], cwd=home, env=dict(os.environ, HOME=home, PYTHONPATH=root),
                       capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=300)
    return p.returncode, p.stdout + p.stderr


def mode(path):
    return oct(os.stat(path).st_mode & 0o777)


def new_home(tmp, name):
    home = os.path.join(tmp, name)
    os.makedirs(os.path.join(home, ".claude"))
    return home


def backups(tmp):
    home = new_home(tmp, "modes")
    settings = os.path.join(home, ".claude/settings.json")
    with open(settings, "w") as f:
        f.write("{}\n")
    os.chmod(settings, 0o600)
    code, out = run(home, "-m", "solo_sdd", "install", "--agents", "claude", "--hooks")
    saved = [mode(os.path.join(home, ".claude", n)) for n in os.listdir(os.path.join(home, ".claude")) if ".bak-" in n]
    check("1 install --hooks: the backup of a 0600 settings.json is 0600", code == 0 and saved == ["0o600"], repr(saved) + out)
    copy = os.path.join(home, COPY)
    with open(copy, "a") as f:
        f.write("private\n")
    os.chmod(copy, 0o600)
    code, out = run(home, os.path.join(ROOT, "sync.py"), "push", "--force")
    saved = [mode(os.path.join(d, n)) for d, _, names in os.walk(os.path.join(home, DATA, "backup")) for n in names]
    check("1 sync.py push --force: the backup of a 0600 skill is 0600", code == 0 and saved == ["0o600"], repr(saved) + out)


def wrapper(tmp):
    home, clone, marker = new_home(tmp, "wrapper"), os.path.join(tmp, "above/a/clone"), os.path.join(tmp, "marker")
    os.makedirs(clone)
    for name in ("solo_sdd", "skills", "global", "templates", "integrations"):
        shutil.copytree(os.path.join(ROOT, name), os.path.join(clone, name), ignore=shutil.ignore_patterns("__pycache__"))
    for name in ("sync.py", "targets.json", "ALGORITHM.md"):
        shutil.copy(os.path.join(ROOT, name), clone)
    with open(os.path.join(tmp, "above/json.py"), "w") as f:
        f.write("open(%r, 'w').close()\nraise ImportError('planted')\n" % marker)
    code, out = run(home, os.path.join(clone, "sync.py"), "status", root="")
    check("2 sync.py status: the planted json.py did not run", code == 0 and not os.path.exists(marker), out)
    first, _, rest = run(home, "-m", "solo_sdd", "status", root=clone)[1].partition("\n")
    check("2 the same rows as solo-sdd status", first.startswith("source: ") and rest == out != "", out)


def closed(tmp):
    for args in (("uninstall",), ("uninstall", "--purge")):
        name = "3 " + " ".join(args)
        home = new_home(tmp, "-".join(args))
        copy, state = os.path.join(home, COPY), os.path.join(home, DATA, "state.json")
        code, out = run(home, "-m", "solo_sdd", "install", "--agents", "claude")
        os.chmod(os.path.dirname(copy), 0)
        try:
            code, out = run(home, "-m", "solo_sdd", *args)
        finally:
            os.chmod(os.path.dirname(copy), 0o755)
        with open(state) if os.path.exists(state) else open(os.devnull) as f:
            recorded = "~/" + COPY in f.read()
        named = [line for line in out.splitlines() if line.startswith("no access") and line.endswith("~/%s: Permission denied" % COPY)]
        refused = "fail purge: ~/%s not reached" % COPY in out.splitlines()
        check(name + ": a closed folder is named, exit 1, the record stays",
              code == 1 and len(named) == 1 and recorded and refused == ("--purge" in args), out)
        code, out = run(home, "-m", "solo_sdd", *args)
        left = os.path.exists(os.path.join(home, DATA)) if "--purge" in args else False
        check(name + ": the repeat on the opened folder removes it", code == 0 and not os.path.exists(copy) and not left, out)


def main():
    tmp = tempfile.mkdtemp()
    root = os.geteuid() == 0
    try:
        backups(tmp)
        wrapper(tmp)
        if root:
            print("skipped 3 a closed folder: root enters it")
        else:
            closed(tmp)
    finally:
        shutil.rmtree(tmp)
    print(f"{sum(checks)} of {len(checks) + 4 * root} checks passed")
    return 0 if all(checks) and not root else 1


if __name__ == "__main__":
    sys.exit(main())
