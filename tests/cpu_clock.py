"""CPU seconds of this process and of the child processes it waited for, the clock of the suite's work bounds.

Wall time grows with the load of every other process on the machine; the work a bound guards (a backtracking parse, a
quadratic scan) does not, so a bound reads `cpu()` deltas: `time.process_time()` plus the user and system seconds of
`resource.getrusage(RUSAGE_CHILDREN)`. A child counts once it has been waited for; sleep counts nothing.
"""
import resource
import time


def cpu():
    r = resource.getrusage(resource.RUSAGE_CHILDREN)
    return time.process_time() + r.ru_utime + r.ru_stime
