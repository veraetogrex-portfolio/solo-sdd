#!/usr/bin/env python3
"""Stand of change fix-cli-update-and-doctor: `solo-sdd update`, `doctor`, `install --hooks` and `uninstall` as processes
on temporary homes the stand removes. One line per step, then `PASS <n>/5`."""
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[2]
PY = "/usr/bin/python3"
D = "CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH"
RUN = "import sys; sys.modules['tomllib'] = None; from solo_sdd import cli; sys.exit(cli.main())"  # as on Python < 3.11
passed = []


def step(name, good, seen):
    passed.append(bool(good))
    print("%s %d %s%s" % ("ok  " if good else "FAIL", len(passed), name, "" if good else ": %r" % (seen,)))


def variables(home):
    return {"HOME": home, "PATH": "/usr/bin:/bin", "PYTHONPATH": str(REPO), "PYTHONDONTWRITEBYTECODE": "1"}


def cli(home, *args, cwd=None):
    r = subprocess.run([PY, "-c", RUN, *args], cwd=cwd or home, env=variables(home), capture_output=True, text=True,
                       stdin=subprocess.DEVNULL, timeout=120)
    return r.returncode, r.stdout.splitlines()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def row(lines, name):
    return next((x for x in lines if re.match(r"(ok|warn|fail) %s: " % re.escape(name), x)), "")


with tempfile.TemporaryDirectory(prefix="ud-update-") as home:
    write(home + "/.local/share/solo-sdd/state.json", "{broken")
    code, out = cli(home, "update")
    step("update on a broken state: the failure, then the upgrade command", code == 1 and len(out) == 2
         and out[0].startswith("fail state: ") and re.match(r"git pull|.* upgrade |npm update ", out[1]), (code, out))

with tempfile.TemporaryDirectory(prefix="ud-toml-") as home:
    os.makedirs(home + "/repo/.git")
    write(home + "/repo/AGENTS.md", "x" * 33000)
    write(home + "/.codex/config.toml", "project_doc_max_bytes = 65536\nfoo = [broken\n")
    broken = row(cli(home, "doctor", cwd=home + "/repo")[1], "rules-size")
    write(home + "/.codex/config.toml",
          'foo = [\n  [1],\n]\nbar = """\n[x]\n"""\nproject_doc_max_bytes = 65536\n[t]\nproject_doc_max_bytes = 1\n')
    good = row(cli(home, "doctor", cwd=home + "/repo")[1], "rules-size")
    step("rules-size without tomllib: broken config.toml unreadable, valid one read",
         broken.startswith("fail rules-size: 33000 of 32768 ") and "config.toml unreadable" in broken
         and good.startswith("ok rules-size: 33000 of 65536 ") and "unreadable" not in good, (broken, good))

with tempfile.TemporaryDirectory(prefix="ud-hooks-") as home:
    path = home + "/.claude/settings.json"
    code, out = cli(home, "install", "--agents", "claude", "--hooks")
    with open(path, encoding="utf-8") as f:
        full = f.read()

    def doctor(edit):
        s = json.loads(full)
        edit(s)
        write(path, json.dumps(s))
        lines = cli(home, "doctor")[1]
        return row(lines, "hooks"), row(lines, "depth").split(",")[0]

    def no_guard(s):
        s["hooks"]["PreToolUse"] = [g for g in s["hooks"]["PreToolUse"] if "process-guard.py" not in json.dumps(g)]

    seen = [doctor(e) for e in (lambda s: s["env"].pop(D), lambda s: s.pop("statusLine"),
                                lambda s: s["permissions"]["deny"].pop(0), lambda s: s["autoMode"]["allow"].pop())]
    guard = doctor(no_guard)
    step("the hooks row counts hook entries only", code == 0 and [h for h, _ in seen] == ["ok hooks: in place"] * 4
         and [d for _, d in seen] == ["warn depth: not set"] + ["ok depth: 2"] * 3 and guard[0].startswith("fail hooks: "),
         (code, seen, guard))

with tempfile.TemporaryDirectory(prefix="ud-log-") as home:
    os.makedirs(home + "/.claude/hook-state/errors.log")
    seen = row(cli(home, "doctor")[1], "hook errors")
    step("an errors.log that cannot be read", seen.startswith("warn hook errors: unreadable"), seen)

with tempfile.TemporaryDirectory(prefix="ud-guard-") as home:
    path = home + "/.claude/settings.json"
    docs = (REPO / "docs/hooks.md").read_text(encoding="utf-8")
    command = re.search(r"The hook command: `([^`]+)`", docs).group(1)
    mine = {"matcher": "Bash|Monitor", "hooks": [{"type": "command", "command": command, "timeout": 5, "onFailure": "block"}]}
    write(path, json.dumps({"hooks": {"PreToolUse": [mine]}}))

    def call(text):
        event = {"session_id": "s", "cwd": home, "tool_name": "Bash", "tool_input": {"command": text}}
        r = subprocess.run(["/bin/sh", "-c", command], env=variables(home), capture_output=True, text=True, timeout=30,
                           input=json.dumps(event))
        return r.returncode, r.stdout + r.stderr

    codes = [cli(home, "install", "--agents", "claude", "--hooks")[0], call("pkill node")[0], cli(home, "uninstall")[0]]
    with open(path, encoding="utf-8") as f:
        left = json.load(f)["hooks"]["PreToolUse"]
    after = call("ls")
    step("the process guard connected by hand lets a call through after uninstall",
         codes == [0, 2, 0] and left == [mine] and after == (0, ""), (codes, left, after))

print("%s %d/%d" % ("PASS" if all(passed) else "FAIL", sum(passed), len(passed)))
sys.exit(0 if all(passed) else 1)
