"""The grader of the shared-duty stand refuses hostile input with exit 1, reads records of another shape as holding no
Bash call, splits transcript records at a newline only and reads a long marker run fast (the grades on the references
are walked by `tests/stands/shared-duty.py --references` in the Live Scenario)."""
import importlib.util
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

from cpu_clock import cpu  # the work bound reads CPU time: other processes' load does not grow it

REPO = pathlib.Path(__file__).resolve().parents[1]
STAND = REPO / "tests/stands/shared-duty.py"
spec = importlib.util.spec_from_file_location("shared_duty", STAND)
stand = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stand)
USER = {"type": "user", "message": {"role": "user", "content": "Your whole project folder is /tmp/shared-duty.T"}}


def bash(cmd):
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Bash", "input": {"command": cmd}}]}}


class Grader(unittest.TestCase):
    def file(self, data, suffix=".md"):
        f = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
        f.write(data if isinstance(data, bytes) else data.encode())
        f.close()
        self.addCleanup(pathlib.Path(f.name).unlink)
        return f.name

    def test_hostile_input_exits_1(self):
        rows = [
            ("missing answer", ["--grade-split", "/nonexistent/shared-duty-answer.md"], "cannot read the answer"),
            ("not UTF-8", ["--grade-joined", self.file(b"Shared duties: one place \xff\n")], "cannot read the answer"),
            ("transcript line not JSON", ["--grade-no-cli", self.file('{"type": "user"}\nnot json\n', ".jsonl")],
             "transcript line 2 is not JSON"),
            ("wrong argument", ["--grade-nothing", "x"], "usage:"),
            ("no argument", [], "usage:"),
        ]
        for name, args, words in rows:
            with self.subTest(name):
                p = subprocess.run([sys.executable, str(STAND), *args], capture_output=True, text=True, timeout=30,
                                   stdin=subprocess.DEVNULL)
                self.assertEqual((p.returncode, p.stdout), (1, ""))
                self.assertIn(words, p.stderr)

    def test_records_of_another_shape_hold_no_bash_call(self):
        rows = [["a list"], "a string", 7, None, {"message": "text"}, {"message": {"content": "text"}},
                {"message": {"content": ["claude -p x"]}},
                {"message": {"content": [{"type": "tool_use", "name": "Bash", "input": "claude -p x"}]}},
                {"message": {"content": [{"type": "tool_use", "name": "Bash", "input": {"command": ["claude", "-p"]}}]}}]
        for row in rows:
            with self.subTest(row=row):
                self.assertEqual(stand.cli_runs(json.dumps(row) + "\n"), [])
        self.assertEqual(len(stand.cli_runs(json.dumps(bash("claude   --print x")))), 1)

    def test_record_holding_u2028_is_one_record(self):
        text = "\n".join(json.dumps(r, ensure_ascii=False) for r in (
            USER, bash("cd /tmp/shared-duty.T/project && grep -n log_update bot/webhook.py # a b\u0085c"),
            bash("codex exec 'audit'"))) + "\n"
        self.assertEqual(len(stand.cli_runs(text)), 1)
        self.assertEqual(stand.sop.outside(text.replace("codex exec 'audit'", "true"), "/tmp/shared-duty.T"), [])

    def test_long_marker_run_is_read_fast(self):
        start = cpu()
        for flag in stand.ALL:
            stand.answer_line(flag, self.file("*" * 50000 + "\n" + "`" * 50000 + "\n- " + "*" * 50000))
        self.assertLess(cpu() - start, 1)


if __name__ == "__main__":
    unittest.main()
