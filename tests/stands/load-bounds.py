#!/usr/bin/env python3
"""Live scenario of change fix-load-bound-tests, without model calls: tests whose bounds a busy computer used to break.

Starts four busy processes per core at the priority of the tests, waits until each is seen spinning, and runs in that
load, one after another:
1. the parallel test of tests/test_runner.py and the two tests of tests/test_work_hooks.py with a hang guard beside a CPU
   bound: one `ok`/`FAILED` line each with its wall seconds; a test still running after CAP seconds is cut and fails;
2. the timeout tests of tests/test_sdd_dispatch.py and the parallel test of 866ff28 (main before this change): `recorded`
   lines, which change neither the count nor the exit code.
A busy process ends by itself once the stand is gone, so killing the stand leaves no load; a test it had started runs to
its own end. Run from the repository root: /usr/bin/python3 tests/stands/load-bounds.py. The last line is
"<n> of <n> tests passed under load" (code 0 when all did, else 1)."""
import io, os, pathlib, subprocess, sys, tarfile, tempfile, time, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests"))
import script_group  # noqa: E402

PER_CORE = 4
CAP = 240  # seconds of load per test: the slowest takes 9.5 s of quiet CPU, at five processes per core about 60 s
BASE = "866ff28"
PARALLEL = "test_runner.OneTestCommand.test_files_run_in_parallel_up_to_jobs"
GATED = (PARALLEL,
         "test_work_hooks.SecretFiles.test_text_in_a_command_that_is_not_plain_long_text_answered_in_time",
         "test_work_hooks.SecretFiles.test_secret_file_reads_in_bash_a_long_token_answered_in_time")
BUSY = "import os, sys\nwhile os.getppid() == int(sys.argv[1]):\n    for _ in range(100_000):\n        pass\n"


def spinning(pids):
    """The pids ps shows at this process's nice value with over 0.3 s of CPU, more than the start of Python takes."""
    out = subprocess.run(["ps", "-o", "pid=,nice=,time=", "-p", ",".join(map(str, pids))], capture_output=True, text=True).stdout
    rows = [line.split() for line in out.splitlines()]
    seconds = lambda t: sum(float(x) * 60 ** i for i, x in enumerate(reversed(t.split(":"))))
    return [pid for pid, nice, used in rows if int(nice) == os.nice(0) and seconds(used) > 0.3]


def run(test, tests=ROOT / "tests"):
    """(passed, wall seconds, output) of one test in a process group of its own."""
    start = time.monotonic()
    p = subprocess.Popen([sys.executable, "-m", "unittest", test], cwd=tests, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True, start_new_session=True)
    try:
        out = p.communicate(timeout=CAP)[0]
    except subprocess.TimeoutExpired:
        script_group.end_group(p)
        out = p.communicate()[0] + "\ncut after %d s" % CAP
    good = p.returncode == 0 and "Ran 1 test " in out and "skipped" not in out
    return good, time.monotonic() - start, out


def report(word, test, wall, out, good):
    print("%s %s: %.1f s" % (word, test, wall), flush=True)
    if not good:
        print("    " + "\n    ".join(out.strip().splitlines()[-8:]), flush=True)


def timeout_tests():
    """The ids of the tests of tests/test_sdd_dispatch.py with `timeout` in their name."""
    def walk(suite):
        for t in suite:
            yield from walk(t) if isinstance(t, unittest.TestSuite) else [t.id()]
    return [t for t in walk(unittest.defaultTestLoader.loadTestsFromName("test_sdd_dispatch")) if "timeout" in t]


def main():
    recorded = timeout_tests()
    if not recorded:
        raise SystemExit("no timeout test found in tests/test_sdd_dispatch.py")
    with tempfile.TemporaryDirectory() as old:
        data = subprocess.run(["git", "archive", BASE, "tests"], cwd=ROOT, capture_output=True, check=True).stdout
        with tarfile.open(fileobj=io.BytesIO(data)) as tar:
            tar.extractall(old)
        busy = []
        try:
            for _ in range(PER_CORE * (os.cpu_count() or 1)):
                busy.append(subprocess.Popen([sys.executable, "-c", BUSY, str(os.getpid())], stdin=subprocess.DEVNULL))
            pids, end = [b.pid for b in busy], time.monotonic() + 60
            while len(spinning(pids)) < len(pids):
                if time.monotonic() > end:
                    raise SystemExit("only %d of %d busy processes spin" % (len(spinning(pids)), len(pids)))
                time.sleep(0.5)
            print("load: %d busy processes on %d cores, all seen spinning at nice %d" % (len(pids), os.cpu_count() or 1, os.nice(0)), flush=True)
            peak, passed = 0.0, 0
            for test in GATED:
                good, wall, out = run(test)
                peak, passed = max(peak, os.getloadavg()[0]), passed + good
                report("ok" if good else "FAILED", test, wall, out, good)
            for name, test, tests in [(t, t, ROOT / "tests") for t in recorded] + [(BASE + " " + PARALLEL, PARALLEL, pathlib.Path(old, "tests"))]:
                good, wall, out = run(test, tests)
                peak = max(peak, os.getloadavg()[0])
                report("recorded %s" % ("green" if good else "red"), name, wall, out, good)
            if any(b.poll() is not None for b in busy):
                raise SystemExit("a busy process ended before the tests did: the run proves nothing")
        finally:
            for b in busy:
                b.kill()
                b.wait()
    print("load average reached: %.1f" % peak)
    print("%d of %d tests passed under load" % (passed, len(GATED)))
    return 0 if passed == len(GATED) else 1


if __name__ == "__main__":
    sys.exit(main())
