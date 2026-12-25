"""Runs a script a generator drew, or a hostile one, so that it leaves nothing behind.

`subprocess.run(timeout=)` ends the shell only: on 2026-12-25 drawn scripts left 15 `cat n` processes that copied a file
into itself for four hours. Here the script gets a process group of its own, which is ended whole, and every
process of it a limit on what it writes to one file. The output goes to such a file, so output without end is limited
too. macOS checks an append by the writer's own offset, so a loop that starts new `cat n >> n` grows n until the
timeout: keep it short. A child that leaves the group (`setsid`) is not ended: do not draw one.
"""
import os
import resource
import signal
import subprocess
import tempfile
import time

FILE_LIMIT = 1 << 20  # bytes a process of the script writes to one file, the output included
GRACE = 2.0  # seconds the rest of the group gets once the script itself ended


def alive(group, sig=0):
    """True while the group holds a process, each of which gets the signal."""
    try:
        os.killpg(group, sig)
    except ProcessLookupError:
        return False
    except PermissionError:  # macOS: only zombies are left, until launchd reaps them
        pass
    return True


def wait_gone(group, seconds, sig=0):
    end = time.monotonic() + seconds
    while alive(group, sig):
        if time.monotonic() >= end:
            return False
        time.sleep(0.005)
    return True


def end_group(p):
    """Ends every process of the group p leads."""
    # ponytail: an empty group's id is free once p is reaped, so a new group could take it within the 5 ms of a turn;
    # solo_sdd/integration_run.py holds the id with a keeper process if that ever matters
    alive(p.pid, signal.SIGKILL)
    p.wait()
    if not wait_gone(p.pid, 10, signal.SIGKILL):  # again on every turn: macOS misses a child forked meanwhile
        raise RuntimeError("process group %d is still there after SIGKILL" % p.pid)


def run(args, cwd=None, env=None, timeout=30, limit=FILE_LIMIT):
    """The exit code and the stdout bytes of args, stdin closed and stderr dropped. Raises subprocess.TimeoutExpired
    when args itself runs longer than timeout; the group is gone in either case."""
    with tempfile.TemporaryFile() as out:
        p = subprocess.Popen(args, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.DEVNULL,
                             start_new_session=True,
                             preexec_fn=lambda: resource.setrlimit(resource.RLIMIT_FSIZE, (limit, limit)))
        try:
            end = time.monotonic() + timeout
            p.wait(timeout)
            wait_gone(p.pid, min(GRACE, max(0, end - time.monotonic())))
        finally:
            end_group(p)
        out.seek(0)
        return subprocess.CompletedProcess(args, p.returncode, out.read())
