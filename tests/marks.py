"""Marks that put a test of solo-sdd's suite into the slow or the release tier.

`@marks.slow` and `@marks.release` go on a test method or a TestCase class. SOLO_SDD_TESTS=fast|slow|release runs
the marked tests of that tier and the tiers before it; with no variable every test runs. tests/run.py --tier sets it.
`examples(full)` is the example count of a property test that starts a process or creates a repository per example;
tests/run.py calls `watch` and `fixed` to fail a file whose property test does so with another count.
"""
import functools
import os
import sys
import unittest

TIERS = ("fast", "slow", "release")
TIER = os.environ.get("SOLO_SDD_TESTS")
if TIER is not None and TIER not in TIERS:
    raise SystemExit("SOLO_SDD_TESTS=%r is not a tier: %s" % (TIER, ", ".join(TIERS)))


def mark(name, tier):
    """A decorator that skips a test of tier `name` unless `tier` is unset or names it or a later tier."""
    runs = tier is None or TIERS.index(name) <= TIERS.index(tier)
    return unittest.skipUnless(runs, "%s test: SOLO_SDD_TESTS=%s runs it only from the %s tier" % (name, tier, name))


slow = mark("slow", TIER)
release = mark("release", TIER)


class Count(int):
    """A count `examples` returned: `fixed` tells it from the same number written by hand."""


def examples(full, reduced=20, tier=TIER):
    """The full count in the release tier; elsewhere, an unset variable included, the reduced one, at least 20 and at
    most the full count."""
    return Count(full if tier == "release" else min(full, max(reduced, 20)))


STARTS = {"subprocess.Popen", "os.fork", "os.forkpty", "os.posix_spawn", "os.system"}  # sys.addaudithook events
UNBUDGETED = "test_work_hooks.py"  # requirement Example budgets leaves it out
running = [""]  # the id of the test that runs, set by tests/run.py
seen = {}  # {(test, property, its max_examples, whether `examples` gave it): [examples run, examples that started a process or made a repository]}


def watch(path):
    """Counts, for every property test the file at `path` runs, its examples and those that start a process or make a
    repository (a new folder `objects`, so a copied repository counts and a bare `.git` folder does not). Called before
    the file runs: it replaces `hypothesis.given`."""
    # ponytail: a property test that lives in a helper module of a file that never names hypothesis is not seen
    with open(path, "rb") as f:
        if os.path.basename(path) == UNBUDGETED or b"hypothesis" not in f.read():
            return
    try:
        import hypothesis
    except ImportError:
        return  # the file reports it
    # starts heard, their number at the end of the last example, how many test bodies run now
    starts, last, bodies, real = [0], [0], [0], hypothesis.given

    def heard(event, args):
        # the event comes before the call: a folder that exists already is not a new one
        if event in STARTS or event == "os.mkdir" and (
                os.path.basename(os.fsdecode(args[0]).rstrip("/")) == "objects" and not os.path.lexists(args[0])):
            # a body counts from any thread; outside it only what the strategies of an example start
            starts[0] += bool(bodies[0] or hypothesis.currently_in_test_context())

    def given(*a, **k):
        def wrap(test):
            wrapped = real(*a, **k)(test)
            inner = wrapped.hypothesis.inner_test

            @functools.wraps(inner)
            def counted(*args, **kwargs):
                count, before = hypothesis.settings.default.max_examples, last[0]
                row = seen.setdefault((running[0], inner.__qualname__, count, isinstance(count, Count)), [0, 0])
                bodies[0] += 1
                try:
                    return inner(*args, **kwargs)
                finally:
                    bodies[0] -= 1
                    row[0] += 1
                    row[1] += starts[0] > before
                    last[0] = starts[0]
            wrapped.hypothesis.inner_test = counted
            return wrapped
        return wrap
    sys.addaudithook(heard)
    hypothesis.given = hypothesis.core.given = given  # hypothesis.stateful takes it from core


def fixed(path):
    """A line for every property test `watch` saw start a process or make a repository per example, that is in two or
    more of its examples and at least a tenth of them, with a count that is not from `examples`."""
    return ["%s: %s: %s starts a process or makes a repository in %d of its %d examples with the fixed max_examples=%d: "
            "take the count from marks.examples (tests/marks.py)\n" % (os.path.basename(path), test, name, hits, ran, count)
            for (test, name, count, budgeted), (ran, hits) in seen.items()
            if not budgeted and hits >= 2 and hits * 10 >= ran]


def plant(folder, mark, names):
    """Modules `names` in `folder`, each appending its name to the file `mark` when it runs."""
    os.makedirs(folder, exist_ok=True)
    for name in names:
        with open(os.path.join(folder, name + ".py"), "w") as f:
            f.write("import posix\nfd = posix.open(%r, posix.O_WRONLY | posix.O_CREAT | posix.O_APPEND)\n"
                    "posix.write(fd, %r)\nposix.close(fd)\n" % (mark, name.encode() + b"\n"))


def taken(mark):
    """The names in the file `mark`, which is removed: the planted modules that ran since the last call."""
    try:
        with open(mark) as f:
            names = f.read().split()
    except FileNotFoundError:
        return []
    os.remove(mark)
    return names
