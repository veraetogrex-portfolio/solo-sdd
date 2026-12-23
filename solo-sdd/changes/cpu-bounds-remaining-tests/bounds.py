"""Print the value each float bound of the named tests reads, then the test's outcome.

Run from tests/: /usr/bin/python3 ../solo-sdd/changes/cpu-bounds-remaining-tests/bounds.py <runs> <test id>...
Every assertLess, assertGreater and assertGreaterEqual on a float prints `<test> <assert>(<value>, <bound>)`.
"""
import os
import sys
import unittest

sys.path.insert(0, os.getcwd())
for name in ("assertLess", "assertGreater", "assertGreaterEqual"):
    def wrap(self, a, b, *rest, _orig=getattr(unittest.TestCase, name), _name=name, **kw):
        if isinstance(a, float):
            print("  %s %s(%.3f, %s)" % (self.id().split(".", 1)[1], _name, a, b), flush=True)
        return _orig(self, a, b, *rest, **kw)
    setattr(unittest.TestCase, name, wrap)
for _ in range(int(sys.argv[1])):
    for test in sys.argv[2:]:
        with open(os.devnull, "w") as quiet:
            r = unittest.TextTestRunner(stream=quiet).run(unittest.defaultTestLoader.loadTestsFromName(test))
        print(test, "ok" if r.wasSuccessful() else "FAIL %s" % [str(e[1])[-300:] for e in r.failures + r.errors],
              flush=True)
