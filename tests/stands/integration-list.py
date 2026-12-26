#!/usr/bin/python3
"""Live scenario of change fix-integration-list-checks: `solo-sdd config set integrations` and `config unset
integrations` take the path of `integrations enable` and `disable`, and an enabled integration whose folder is gone
refuses `init`. The real `python3 -m solo_sdd` commands of this tree in temporary git projects with a temporary HOME.
Run from the repository root: /usr/bin/python3 tests/stands/integration-list.py. The temporary folder is removed; the
last line is the summary."""
import os, pathlib, shutil, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
passed, total = 0, 0


def step(name, good, detail):
    global passed, total
    total += 1
    passed += bool(good)
    print("%s %s: %s" % ("ok" if good else "FAIL", name, detail.strip().replace("\n", " | ")[:300]))


def main():
    tmp = tempfile.mkdtemp(prefix="integration-list-")
    home = os.path.join(tmp, "home")
    os.mkdir(home)
    env = {"PATH": "/usr/bin:/bin", "HOME": home, "LANG": "C.UTF-8", "PYTHONPATH": str(ROOT)}

    def project(name, *integrations, init=True):
        """(sdd, files, folder) of a new project with a rules.md per integration."""
        root = os.path.join(tmp, name)
        os.makedirs(os.path.join(root, "solo-sdd", "changes"))
        subprocess.run(["git", "init", "-q", root], env=env, check=True, stdin=subprocess.DEVNULL)

        def sdd(*args):
            p = subprocess.run([sys.executable, "-m", "solo_sdd", *args], cwd=root, env=env, capture_output=True,
                               text=True, timeout=120, stdin=subprocess.DEVNULL)
            return p.returncode, p.stdout + p.stderr

        def files():
            return {str(p): p.read_bytes() for p in pathlib.Path(root).rglob("*")
                    if p.is_file() and ".git" not in p.relative_to(root).parts}
        folder = os.path.join(root, "solo-sdd", "integrations")
        for i in integrations:
            os.makedirs(os.path.join(folder, i))
            with open(os.path.join(folder, i, "integration"), "w") as f:
                f.write("name: %s\nabout: a rule\npoints: checks\ncommand: true\n" % i)
            with open(os.path.join(folder, i, "rules.md"), "w") as f:
                f.write("Rules of %s.\n" % i)
        if init:
            with open(os.path.join(root, "AGENTS.md"), "w") as f:
                f.write("# Team rules\nown line\n")
            code, out = sdd("init", "--yes")
            if code:
                raise SystemExit("init failed: " + out)
        return sdd, files, folder
    try:
        sdd, files, folder = project("one", "own")
        agents = os.path.join(tmp, "one", "AGENTS.md")
        start = files()
        code, out = sdd("config", "set", "integrations", "nope,antislop")
        step("an unknown name", code == 1 and "nope" in out and "own" in out and files() == start, "exit %d: %s" % (code, out))
        code, out = sdd("config", "set", "integrations", "antislop")
        step("a bundled name", code == 1 and "antislop" in out and "integrations.off" in out and files() == start,
             "exit %d: %s" % (code, out))

        sdd("integrations", "enable", "own")
        enabled = files()
        sdd("integrations", "disable", "own")
        code, out = sdd("config", "set", "integrations", "own")
        value = sdd("config", "get", "integrations")[1].splitlines()[0]
        step("a name the project has", code == 0 and value == "own" and files() == enabled
             and b"## Integration: own" in enabled[agents], "exit %d, config get: %s, as enable: %s" % (
                 code, value, files() == enabled))
        code, out = sdd("config", "unset", "integrations")
        step("the list removed", code == 0 and files()[agents] == start[agents], "exit %d: %s" % (code, out))

        description = os.path.join(folder, "own", "integration")
        with open(description, "a") as f:
            f.write("colour: red\n")
        before = files()
        code, out = sdd("config", "set", "integrations", "own")
        step("a broken description", code == 1 and "solo-sdd/integrations/own/integration:5" in out and files() == before,
             "exit %d: %s" % (code, out))

        sdd, files, folder = project("two", "own", init=False)
        code, out = sdd("config", "set", "integrations", "own")
        step("no block in the project", code == 0 and not os.path.exists(os.path.join(tmp, "two", "AGENTS.md"))
             and "the rules of own are not written" in out and "solo-sdd init" in out, "exit %d: %s" % (code, out))

        sdd, files, folder = project("three", "own")
        sdd("integrations", "enable", "own")
        shutil.rmtree(folder)
        before = files()
        code, out = sdd("init", "--yes")
        step("the folder is gone", code == 1 and any("own" in ln and "no folder in" in ln for ln in out.splitlines())
             and files() == before and b"## Integration: own" in before[os.path.join(tmp, "three", "AGENTS.md")],
             "exit %d: %s" % (code, out))

        sdd, files, folder = project("four", "gone1", "gone2")
        sdd("config", "set", "integrations", "gone1,gone2")
        shutil.rmtree(folder)
        code, out = sdd("integrations", "disable", "gone1")
        value = sdd("config", "get", "integrations")[1].splitlines()[0]
        step("two missing ones", code == 0 and value == "gone2" and b"## Integration: gone" not in files()[
            os.path.join(tmp, "four", "AGENTS.md")] and any("gone2" in ln and "no folder in" in ln for ln in out.splitlines()),
             "exit %d, config get: %s: %s" % (code, value, out))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("integration-list: %d of %d checks passed" % (passed, total))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
