"""The git commands of step 6.1 of the skill `review-principles` (Requirements: Commits of a measured change, Diff of a
measured change), run by the stand `tests/stands/review-principles.py` on real repositories."""
import importlib.util
import pathlib
import subprocess
import sys
import tempfile
import unittest

import marks
from hypothesis import given, settings, strategies as st

REPO = pathlib.Path(__file__).resolve().parents[1]
STAND = REPO / "tests/stands/review-principles.py"
spec = importlib.util.spec_from_file_location("review_principles", STAND)
stand = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stand)
MINE = st.sampled_from(["{0}", "{0} (#4)", "{0}: part", "{0} archived (#4)", "{0}: archived (#4)", "change: {0} (#4)",
                        "change: {0}", "{0}, other (#4)", "other, {0}: archived (#4)", "change: a, {0}, b2 (#4)"])
OTHER = st.sampled_from(["{0}-home (#4)", "the-{0}: part", "{0}2 (#4)", "{0}.x: part", "other, {0}-home (#4)",
                         "change: the-{0} (#4)", "light: follow-up of {0} (#4)", 'Revert "{0} (#4)"', "fix {0} (#4)",
                         "other: {0}, part", "0a {0} (#4)"])
BODY = st.sampled_from(["", "\n\n{0}: a line of the body\n{0} (#5)"])


@marks.slow
class Commands(unittest.TestCase):
    def test_diff_of_a_measured_change(self):
        for argument, last in (("selftest", "selftest: 16 of 16 checks passed"), ("--references", "as expected")):
            p = subprocess.run([sys.executable, str(STAND), argument], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertTrue(p.stdout.rstrip().endswith(last), p.stdout)

    @settings(max_examples=marks.examples(60), deadline=None)
    @given(st.lists(st.tuples(st.booleans().flatmap(lambda m: st.tuples(st.just(m), MINE if m else OTHER)), BODY),
                    min_size=1, max_size=8), st.sampled_from(["x", "fix-cart", "a1-b2-c3"]))
    def test_commits_of_a_measured_change(self, log, change):
        """The listing holds exactly the commits whose subject opens with the id, oldest first; it fails when the id
        boundary is cut from the command or the message body is matched."""
        listing, _, every = stand.set_commands()
        with tempfile.TemporaryDirectory() as tmp:
            stream, want = [], []
            for n, ((mine, form), body) in enumerate(log, 1):
                message = (form + body).format(change).encode()
                stream.append(b"commit refs/heads/main\nmark :%d\ncommitter s <s@example.com> %d +0000\ndata %d\n%s\n"
                              b"M 100644 inline f%d\ndata 1\nx\n" % (n, 1700000000 + n, len(message), message, n))
                want += [form.format(change)] if mine else []
            stand.run(["init", "-q"], tmp)
            subprocess.run(stand.GIT + ["fast-import", "--quiet"], cwd=tmp, input=b"".join(stream), check=True)
            copy = pathlib.Path(tmp)
            self.assertEqual([s for _, s in stand.subjects(listing, change, copy)], want)
            self.assertEqual([s for _, s in stand.subjects(every, change, copy)], want[::-1])


if __name__ == "__main__":
    unittest.main()
