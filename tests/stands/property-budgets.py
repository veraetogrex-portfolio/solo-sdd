#!/usr/bin/env python3
"""Stand of change fix-property-test-budgets, over a copy of the repository in a temporary folder it removes itself.

1. The copy's tests/run.py passes tests/test_sync.py as it is.
2. With the fixed count 25 put back into its property test the run fails and names the test and the count.
3. tests/script_group.py runs a script that starts endless copies and output in the background: ps shows no process of
   its group afterwards, and a file holds at most the limit for each of its writers.
"""
import pathlib
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests"))
import script_group  # noqa: E402

FILE = "tests/test_sync.py"
TEST = "SyncTest.test_unknown_arguments_refused_property"
SCRIPT = "echo $$ > pid; echo x > n; for i in 1 2 3; do cat n >> n & done; yes > y & sleep 60 & echo ok"
results = []


def check(name, ok, seen=""):
    results.append(ok)
    print("%s %s%s" % ("PASS" if ok else "FAIL", name, "" if ok else ": %s" % seen), flush=True)


def suite(copy):
    p = subprocess.run([sys.executable, "tests/run.py", FILE], cwd=copy, stdin=subprocess.DEVNULL, capture_output=True,
                       text=True, timeout=600)
    return p.returncode, p.stdout + p.stderr


def main():
    with tempfile.TemporaryDirectory() as tmp:
        copy = pathlib.Path(tmp).resolve() / "repo"
        shutil.copytree(ROOT, copy, symlinks=True, ignore=shutil.ignore_patterns(
            ".git", ".claude", "archive", "node_modules", ".venv", "__pycache__", ".hypothesis", "dist"))
        code, out = suite(copy)
        check("the tree passes %s" % FILE, code == 0, out[-2000:])
        text = (copy / FILE).read_text(encoding="utf-8")
        fixed = text.replace("max_examples=marks.examples(25)", "max_examples=25")
        (copy / FILE).write_text(fixed, encoding="utf-8")
        code, out = suite(copy)
        line = [ln for ln in out.splitlines() if ln.startswith("test_sync.py: %s: " % TEST) and "max_examples=25:" in ln]
        check("a fixed count put back fails the file and is named", fixed != text and code == 1 and len(line) == 1, out[-2000:])
        work = pathlib.Path(tmp, "work")
        work.mkdir()
        out = script_group.run(["bash", "-c", SCRIPT], cwd=work, timeout=10).stdout
        group = (work / "pid").read_text().strip()
        rows = subprocess.run(["ps", "-axo", "pgid=,stat=,command="], capture_output=True, text=True, check=True,
                              stdin=subprocess.DEVNULL, timeout=30).stdout.splitlines()
        left = [r for r in rows if r.split(None, 2)[0] == group and not r.split(None, 2)[1].startswith("Z")]
        check("a script of endless jobs leaves no process of its group", out == b"ok\n" and not left, (out, left))
        sizes = {p.name: p.stat().st_size for p in work.iterdir()}
        check("the files are within the limit of their writers", sizes["n"] <= 3 * script_group.FILE_LIMIT and
              sizes["y"] <= script_group.FILE_LIMIT, sizes)
    print("SUMMARY: all steps passed" if all(results) else "SUMMARY: %d of %d steps failed" % (results.count(False), len(results)))
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
