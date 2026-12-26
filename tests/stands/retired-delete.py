#!/usr/bin/env python3
"""Stand of change fix-push-retired-delete: a recorded retired copy the system refuses to delete.

Runs the real `sync.py push`, `solo_sdd install` and `solo_sdd update` of this tree (or of the tree given as the
argument) with a temporary home it creates and removes; the real home is not touched. The mode of a folder does not
stop root: under root it refuses with exit 2.
"""
import hashlib, json, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROOT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else HERE
KEY = "~/.local/bin/openspec-after-update.py"
PUSH, INSTALL, UPDATE = ("sync.py", "push"), ("-m", "solo_sdd", "install"), ("-m", "solo_sdd", "update")
checks = []


def kept_lines(out):
    return [line for line in out.splitlines() if line.startswith("kept") and KEY in line]


def check(name, good, code, out):
    checks.append(good)
    print(f"{'ok  ' if good else 'FAIL'} {name}: exit {code}; {' | '.join(kept_lines(out)) or 'no kept line'}")
    if not good:
        print(out.strip()[-600:])


def run(home, args):
    p = subprocess.run([sys.executable, *args], cwd=ROOT, capture_output=True, text=True, stdin=subprocess.DEVNULL,
                       timeout=300, env={"HOME": home, "PATH": "/usr/bin:/bin", "PYTHONPATH": ROOT})
    return p.returncode, p.stdout + p.stderr


def main():
    if os.geteuid() == 0:
        print("needs a user other than root")
        return 2
    home = tempfile.mkdtemp()
    copy = os.path.join(home, KEY[2:])
    folder = os.path.dirname(copy)
    state_file = os.path.join(home, ".local/share/solo-sdd/state.json")

    def recorded():
        with open(state_file) as f:
            return KEY in json.load(f)

    def refused(code, out):
        lines = kept_lines(out)
        return (code == 1 and len(lines) == 1 and "not deleted" in lines[0] and "Permission denied" in lines[0]
                and "not readable" not in lines[0] and os.path.exists(copy) and recorded())

    try:
        os.makedirs(os.path.join(home, ".claude"))
        code, out = run(home, INSTALL)
        check("setup, a clean install", code == 0, code, out)
        os.makedirs(folder, exist_ok=True)
        with open(copy, "w") as f:
            f.write("old\n")
        with open(state_file) as f:
            state = json.load(f)
        state[KEY] = hashlib.sha256(b"old\n").hexdigest()
        with open(state_file, "w") as f:
            json.dump(state, f)

        os.chmod(folder, 0o555)
        for name, args in (("push", PUSH), ("install", INSTALL), ("update", UPDATE)):
            code, out = run(home, args)
            check(f"folder without the write right, {name}", refused(code, out), code, out)

        other = os.path.join(home, ".claude/skills/ship/SKILL.md")
        os.remove(other)
        code, out = run(home, PUSH)
        check("another copy is missing, push lays it out", refused(code, out) and os.path.exists(other), code, out)

        with open(copy, "a") as f:
            f.write("edited\n")
        code, out = run(home, PUSH)
        lines = kept_lines(out)
        check("edited retired copy, push", code == 0 and len(lines) == 1 and "drift" in lines[0]
              and os.path.exists(copy) and recorded(), code, out)

        with open(copy, "w") as f:
            f.write("old\n")
        os.chmod(folder, 0o755)
        code, out = run(home, PUSH)
        check("the folder is opened, push removes the copy and the record",
              code == 0 and not os.path.lexists(copy) and not recorded(), code, out)
    finally:
        if os.path.isdir(folder):
            os.chmod(folder, 0o755)
        shutil.rmtree(home)
    print(f"{sum(checks)} of {len(checks)} checks passed")
    return 0 if all(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
