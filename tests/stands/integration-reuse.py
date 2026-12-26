#!/usr/bin/python3
"""Live scenario of change fix-integration-record-reuse: `solo-sdd check --point checks` runs an owner integration
again when a file of its folder, or the machine, changed.

The real `python3 -m solo_sdd` of this tree in a temporary git project with a temporary HOME: an edited owner script,
an edited script behind a linked owner folder, a tool installed after `missing: fail`. The script appends a line to a
counter outside the folder on every start. Run from the repository root: /usr/bin/python3 tests/stands/integration-reuse.py.
The temporary folder is removed; the last line is the summary."""
import os, pathlib, shutil, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
TEXT = ("name: marker-check\nabout: a stand\npoints: checks\nmode: gate\n"
        'command: sh "$SOLO_SDD_INTEGRATION_DIR/check.sh"\n')
passed = total = 0


def put(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def main():
    tmp = tempfile.mkdtemp(prefix="integration-reuse-")
    try:
        proj, home, tools, counter = (os.path.join(tmp, n) for n in ("proj", "home", "tools", "counter"))
        folder = os.path.join(home, ".local", "share", "solo-sdd", "integrations", "marker-check")
        env = {"PATH": tools + ":/usr/bin:/bin", "HOME": home, "LANG": "C.UTF-8", "PYTHONPATH": str(ROOT),
               "PYTHONDONTWRITEBYTECODE": "1"}

        def script(where, body):
            put(os.path.join(where, "check.sh"), "echo x >> %s\n%s\n" % (counter, body))

        def expect(name, line, code, starts, reused):
            """One call: its first line, exit code, starts of the command so far, and whether it was reused."""
            global passed, total
            p = subprocess.run([sys.executable, "-m", "solo_sdd", "check", "--point", "checks"], cwd=proj, env=env,
                               capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
            out = p.stdout + p.stderr
            ran = len(open(counter).readlines()) if os.path.exists(counter) else 0
            good = (out.split("\n")[0], p.returncode, ran, "\nreused " in out) == (line, code, starts, reused)
            total += 1
            passed += good
            print("%s %s: exit %d, %d start(s): %s" % ("ok" if good else "FAIL", name, p.returncode, ran,
                                                       out.strip().replace("\n", " | ")))

        put(os.path.join(proj, "solo-sdd", "changes", ".keep"), "")
        put(os.path.join(proj, "solo-sdd", "config"), "integrations: marker-check\n")
        subprocess.run(["git", "init", "-q", proj], env=env, check=True, stdin=subprocess.DEVNULL)
        put(os.path.join(folder, "integration"), TEXT)

        script(folder, "echo fine")
        expect("1 first run", "PASS marker-check: fine", 0, 1, False)
        expect("2 nothing changed", "PASS marker-check: fine", 0, 1, True)
        script(folder, "echo broken; exit 1")
        expect("3 the owner script edited", "FAIL marker-check: broken", 1, 2, False)

        real = os.path.join(tmp, "elsewhere")
        os.rename(folder, real)
        os.symlink(real, folder)
        script(real, "echo linked")
        expect("4 the folder is a link", "PASS marker-check: linked", 0, 3, False)
        expect("5 nothing changed behind the link", "PASS marker-check: linked", 0, 3, True)
        script(real, "echo broken again; exit 1")
        expect("6 the script behind the link edited", "FAIL marker-check: broken again", 1, 4, False)

        script(real, "echo with the tool")
        put(os.path.join(real, "integration"), TEXT + "requires: stand-tool\nmissing: fail\n")
        expect("7 the tool is missing", "FAIL marker-check: stand-tool not found", 1, 4, False)
        put(os.path.join(tools, "stand-tool"), "#!/bin/sh\n")
        os.chmod(os.path.join(tools, "stand-tool"), 0o755)
        expect("8 the tool is installed", "PASS marker-check: with the tool", 0, 5, False)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("%d of %d checks passed" % (passed, total))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
