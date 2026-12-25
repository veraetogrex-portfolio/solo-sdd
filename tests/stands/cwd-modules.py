#!/usr/bin/env python3
"""Stand of change fix-cwd-modules: no file of the current folder runs under the npm wrapper or the menu's update.

Everything lives in one temporary folder, removed at the end. The planted folder holds json.py, runpy.py, linecache.py,
os.py and sitecustomize.py, each writing its name to a mark file. Rows:
  - the wrapper of commit 430a8ad run there with `list` leaves a mark: the stand sees the defect;
  - the npm tarball packed from this tree and installed into a temporary prefix: its `solo-sdd list` there leaves no
    mark and answers as in an empty folder, with every Python found;
  - the home menu of a pip install (a virtual environment with this tree's package and a stand-in `pip` module that
    imports json) on a pseudo-terminal: Update to 0.3.0, y, then y to init leaves no mark.
Needs git, node and npm; no network. Prints a PASS or FAIL line per row and `SUMMARY: all rows passed`, exit 1 on a failure.
"""
import importlib.util, os, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.dirname(HERE))
import marks  # noqa: E402
from test_npm_package import pythons  # noqa: E402

spec = importlib.util.spec_from_file_location("update_check_stand", os.path.join(HERE, "update-check.py"))
uc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(uc)
need = uc.need
BASE = "430a8ad"
NAMES = ("json", "runpy", "linecache", "os", "sitecustomize")
PIP = """import json, os, sys
print("stand-in pip in %s: %s" % (os.getcwd(), json.dumps(sys.argv[1:])))
"""


def call(args, cwd, **env):
    full = dict(os.environ, **env)
    full.pop("PYTHONPATH", None)
    p = subprocess.run(args, cwd=cwd, env=full, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=300)
    return p.returncode, p.stdout, p.stderr


def done(args, cwd, **env):
    code, out, err = call(args, cwd, **env)
    need(code == 0, "%s exited %d" % (args[:3], code), out + err)
    return out


class PipPlace(uc.Place):
    """A home, an initialised project and a pip install: a virtual environment under no uv, pipx or npm folder."""

    def __init__(self, base):
        self.dir = tempfile.mkdtemp(dir=base)
        self.home = os.path.join(self.dir, "home")
        os.makedirs(os.path.join(self.home, ".claude"))
        venv = os.path.join(self.dir, "venv")
        python = os.path.join(venv, "bin", "python")
        done([sys.executable, "-m", "venv", "--without-pip", venv], self.dir)
        site = done([python, "-c", "import sysconfig; print(sysconfig.get_paths()['purelib'])"], self.dir).strip()
        uc.build(site, "0.2.0")
        with open(os.path.join(site, "pip.py"), "w") as f:
            f.write(PIP)
        script = os.path.join(venv, "bin", "solo-sdd")
        with open(script, "w") as f:
            f.write("import sys\nfrom solo_sdd.cli import main\nsys.exit(main())\n")
        self.python = os.path.join(self.dir, "console-script")  # Place and Menu call `<python> -m solo_sdd ...`
        with open(self.python, "w") as f:
            f.write('#!/bin/sh\nshift 2\nexec "%s" "%s" "$@"\n' % (python, script))
        os.chmod(self.python, 0o755)
        self.cache = os.path.join(self.home, ".local", "share", "solo-sdd", "update-check.json")
        self.env = {"HOME": self.home, "PATH": "/usr/bin:/bin", "SOLO_SDD_REGISTRY": "file:///nonexistent",
                    "PYTHONPATH": None, "SOLO_SDD_NO_UPDATE_CHECK": None}
        self.project = os.path.join(self.dir, "project")
        done(["git", "init", "-q", "-b", "main", self.project], self.dir)
        need(self.sdd("install")[0] == 0, "install of 0.2.0")
        need(self.sdd("init", "--yes")[0] == 0, "init --yes")


def main():
    base = os.path.realpath(tempfile.mkdtemp(prefix="cwd-modules-"))
    mark, planted, empty = (os.path.join(base, n) for n in ("mark", "planted", "empty"))
    os.makedirs(empty)
    marks.plant(planted, mark, NAMES)
    home = os.path.join(base, "home")
    os.makedirs(home)

    def before():
        old = os.path.join(base, "old")
        os.makedirs(old)
        done(["git", "-C", ROOT, "archive", "-o", os.path.join(base, "old.tar"), BASE], ROOT)
        done(["tar", "-xf", os.path.join(base, "old.tar"), "-C", old], base)
        call(["node", os.path.join(old, "bin", "solo-sdd.js"), "list"], planted, HOME=home, SOLO_SDD_PYTHON=sys.executable)
        need(marks.taken(mark) != [], "a file of the folder ran")

    def packed():
        npm = {"HOME": home, "npm_config_cache": os.path.join(base, "npm-cache"), "npm_config_offline": "true"}
        name = done(["npm", "pack", "--silent", "--ignore-scripts", "--pack-destination", base, ROOT], base, **npm).split()[-1]
        prefix = os.path.join(base, "prefix")
        done(["npm", "install", "-g", "--prefix", prefix, os.path.join(base, name)], base, **npm)
        for python in pythons():
            got = [call([os.path.join(prefix, "bin", "solo-sdd"), "list"], d, HOME=home, SOLO_SDD_PYTHON=python)
                   for d in (empty, planted)]
            need(marks.taken(mark) == [], "no file of the folder ran under " + python)
            need(got[0] == got[1] and "no solo-sdd/ tree" in got[0][1], "the same answer under " + python, str(got))

    def update():
        place = PipPlace(base)
        place.older_rules()
        place.set_cache(checked=time.time(), latest="0.3.0")
        marks.plant(place.project, mark, NAMES)
        s = uc.Menu(place, 40, 120)
        try:
            need(s.until(lambda t: "0.3.0 available" in t), "the notice", s.term.text())
            s.to("Update to 0.3.0")
            s.send("enter", "y")
            need(s.until(lambda t: "Refresh it with solo-sdd init? [y/N]" in t, 60, raw=True), "the init question", s.term.plain())
            s.send("y\r")
            need(s.until(lambda t: "restart solo-sdd" in t, 60, raw=True), "the steps end", s.term.plain())
            need('stand-in pip in /: ["install", "--upgrade", "solo-sdd"]' in s.term.plain(), "pip ran", s.term.plain())
            need(s.wait(30) == 0, "solo-sdd exits")
        finally:
            s.close()
        need(marks.taken(mark) == [], "no file of the project ran")
        need("ok project-rules: " in place.sdd("doctor")[1], "init refreshed the rules")

    try:
        uc.row("the wrapper of %s in a folder with json.py: the file runs" % BASE, before)
        uc.row("the packed npm tarball in the same folder, every Python found: no file runs, the answer of an empty folder", packed)
        uc.row("the menu's update of a pip install in a project with these files: no file runs, every step passes", update)
    finally:
        shutil.rmtree(base, True)
    failed = uc.results.count(False)
    print("SUMMARY: " + ("%d of %d rows failed" % (failed, len(uc.results)) if failed else "all rows passed"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
