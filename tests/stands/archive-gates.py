#!/usr/bin/python3
"""Live scenario of the archive gates: steps 1-5 on copies of examples/demo (solo-sdd from this repository).

1. `split-bill` with its tasks unticked: `archive split-bill --yes` exits 1 naming the open tasks and Result,
   `git status` of the copy is clean.
2. The same with `--yes --force`: archived, the output has `forced:`.
3. A fresh copy, the delta of `split-bill` gets MODIFIED `No such requirement`: `validate split-bill` exits 1 naming
   the file and the name.
4. A fresh copy with two open changes modifying "Tip and total", the first ticked and with a Result:
   archiving it prints `sibling: <second> MODIFIED Tip and total`.
5. `validate --all` on this repository: 0 errors.
6. `global/work_hooks.py guard` as a process with a temporary HOME, a row per scenario of "A review launched in the
   background": the lines have the shape of a real session (2026-12-26), ids and texts replaced.
Run from the repository root: python3 tests/stands/archive-gates.py. Temporary folders are removed; the last line is
the summary."""
import json, os, pathlib, shutil, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
DEMO = ROOT / "examples" / "demo"
ENV = dict(os.environ, PYTHONPATH=str(ROOT))
CHANGE = "solo-sdd/changes/split-bill"
REQ = "### Requirement: %s\nThe system SHALL %s.\n\n#### Scenario: S\n- **WHEN** a\n- **THEN** b\n"
ok = True


def step(name, good, detail):
    global ok
    ok &= good
    print("%s %s: %s" % ("ok " if good else "FAILED", name, detail))


def sdd(cwd, *args):
    p = subprocess.run([sys.executable, "-m", "solo_sdd", *args], cwd=cwd, env=ENV, capture_output=True,
                       text=True, stdin=subprocess.DEVNULL, timeout=120)
    return p.returncode, p.stdout


def git(cwd, *args):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=cwd, capture_output=True,
                          text=True, stdin=subprocess.DEVNULL, timeout=60).stdout


def copy(t, name):
    d = pathlib.Path(t) / name
    shutil.copytree(DEMO, d)
    git(d, "init", "-q", "-b", "main")
    git(d, "add", "-A")
    git(d, "commit", "-qm", "demo")
    return d


def finish(d, cid):
    """Ticks every task before the Acceptance group and writes a Result."""
    tasks = d / "solo-sdd/changes" / cid / "tasks.md"
    head, acc = tasks.read_text(encoding="utf-8").split("## 2. Acceptance")
    tasks.write_text(head.replace("- [ ]", "- [x]") + "## 2. Acceptance" + acc, encoding="utf-8")
    v = d / "solo-sdd/changes" / cid / "verification.md"
    text = v.read_text(encoding="utf-8")
    start = text.index("## Result")
    end = text.index("\n## ", start + 1)
    v.write_text(text[:start] + "## Result\n\nRan the stand.\n" + text[end:], encoding="utf-8")


with tempfile.TemporaryDirectory() as t:
    d = copy(t, "one")
    code, out = sdd(d, "archive", "split-bill", "--yes")
    clean = git(d, "status", "--porcelain") == ""
    step("1 refused", code == 1 and "open task: 1.1" in out and "open task: 1.2" in out
         and "empty section: Result" in out and clean,
         "exit %d, %s, git status %s" % (code, " | ".join(l for l in out.splitlines() if l.startswith(("open", "empty"))),
                                         "clean" if clean else "dirty"))
    code, out = sdd(d, "archive", "split-bill", "--yes", "--force")
    forced = [l for l in out.splitlines() if l.startswith("forced:")]
    step("2 forced", code == 0 and forced == ["forced: 1.1, 1.2, Result"] and not (d / CHANGE).exists(),
         "exit %d, %s" % (code, forced))

    d = copy(t, "two")
    delta = d / CHANGE / "specs/tip/spec.md"
    delta.write_text(delta.read_text(encoding="utf-8") + "\n## MODIFIED Requirements\n\n"
                     + REQ % ("No such requirement", "do it"), encoding="utf-8")
    code, out = sdd(d, "validate", "split-bill")
    errs = [l for l in out.splitlines() if ": delta: " in l]
    step("3 dry run", code == 1 and len(errs) == 1 and errs[0].startswith(CHANGE + "/specs/tip/spec.md: delta: ")
         and "No such requirement" in errs[0] and git(d, "status", "--porcelain") == " M %s/specs/tip/spec.md\n" % CHANGE,
         "exit %d, %s" % (code, errs))

    d = copy(t, "three")
    for cid in ("tip-round", "tip-cents"):
        shutil.copytree(d / CHANGE, d / "solo-sdd/changes" / cid)
        (d / "solo-sdd/changes" / cid / "specs/tip/spec.md").write_text(
            "## MODIFIED Requirements\n\n" + REQ % ("Tip and total", "print the tip and the total of " + cid),
            encoding="utf-8")
    finish(d, "tip-round")
    code, out = sdd(d, "archive", "tip-round", "--yes")
    sib = [l for l in out.splitlines() if l.startswith("sibling:")]
    step("4 sibling", code == 0 and sib == ["sibling: tip-cents MODIFIED Tip and total"], "exit %d, %s" % (code, sib))


CALL, OTHER = "toolu_01Review", "toolu_01Lookup"


def launch(call, description):
    return {"type": "assistant", "message": {"role": "assistant", "content": [
        {"type": "tool_use", "id": call, "name": "Agent", "input": {"description": description, "prompt": "x"}}]}}


def launched(call):
    return {"type": "user", "message": {"role": "user", "content": [{"tool_use_id": call, "type": "tool_result", "content": [
        {"type": "text", "text": "Async agent launched successfully.\nagentId: a1\nThe agent is working in the background."}]}]},
            "toolUseResult": {"isAsync": True, "status": "async_launched", "agentId": "a1", "description": "x"}}


def notice(call, status="completed", result="Important: 0"):
    return ("<task-notification>\n<task-id>a1</task-id>\n<tool-use-id>%s</tool-use-id>\n<output-file>/tmp/a1.output"
            "</output-file>\n<status>%s</status>\n<summary>Agent \"x\" finished</summary>\n<result>%s</result>\n"
            "</task-notification>" % (call, status, result))


def host_user(text):
    return {"type": "user", "message": {"role": "user", "content": text}, "promptSource": "system",
            "origin": {"kind": "task-notification", "producer": "session-task"}}


def host_queued(text):
    return {"type": "attachment", "attachment": {"type": "queued_command", "prompt": text, "commandMode": "task-notification",
                                                 "origin": {"kind": "task-notification", "producer": "session-task"}}}


def archive_guard(t, lines, agent=False):
    """The refusal reason of `guard` for the archive with this transcript of the actor, or "passed"."""
    proj, home, tr = t / "proj", t / "home", t / "s.jsonl"
    text = "".join(json.dumps(line) + "\n" for line in lines)
    tr.write_text("" if agent else text, encoding="utf-8")
    inp = {"session_id": "S1", "cwd": str(proj), "tool_name": "Bash", "transcript_path": str(tr),
           "tool_input": {"command": "solo-sdd archive x --yes"}}
    if agent:
        (t / "s/subagents").mkdir(parents=True, exist_ok=True)
        (t / "s/subagents/agent-o1.jsonl").write_text(text, encoding="utf-8")
        inp["agent_id"] = "o1"
    p = subprocess.run([sys.executable, str(ROOT / "global/work_hooks.py"), "guard"], input=json.dumps(inp),
                       capture_output=True, text=True, env=dict(os.environ, HOME=str(home)), timeout=60)
    log = home / ".claude/hook-state/errors.log"
    if p.returncode or p.stderr or log.exists():  # a crash lets the archive pass: never read it as a pass
        return "HOOK ERROR %s %s" % (p.stderr, log.read_text(encoding="utf-8") if log.exists() else "")
    return json.loads(p.stdout)["hookSpecificOutput"]["permissionDecisionReason"] if p.stdout.strip() else "passed"


with tempfile.TemporaryDirectory() as t:
    t = pathlib.Path(t).resolve()
    app = t / "proj/src/app.py"
    app.parent.mkdir(parents=True)
    app.write_text("x\n", encoding="utf-8")
    (t / "home").mkdir()
    git(t / "proj", "init", "-q")
    edit = {"type": "assistant", "message": {"role": "assistant", "content": [
        {"type": "tool_use", "id": "toolu_01Edit", "name": "Edit", "input": {"file_path": str(app)}}]}}
    runs = [edit, launch(CALL, "Review: x"), launched(CALL)]
    done = notice(CALL)
    read = {"type": "user", "message": {"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": "toolu_01Read", "content": done}]}, "toolUseResult": {"type": "text", "text": done}}
    said = {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": done}]}}
    typed = {"type": "user", "message": {"role": "user", "content": done}, "origin": {"kind": "human"}, "promptSource": "typed"}
    queued = {"type": "attachment", "attachment": {"type": "queued_command", "prompt": done, "commandMode": "prompt"}}
    operation = {"type": "queue-operation", "operation": "enqueue", "content": done}
    lookup = [launch(OTHER, "Lookup: y"), launched(OTHER), host_user(notice(OTHER))]
    foreground = {"type": "user", "message": {"role": "user", "content": [
        {"tool_use_id": CALL, "type": "tool_result", "content": [{"type": "text", "text": "Important: 0"}]}]}}
    STILL = "still runs"
    rows = [("Launched and still running", runs, STILL),
            ("The review ended: user line", runs + [host_user(done)], None),
            ("The review ended: queued_command attachment", runs + [host_queued(done)], None),
            *(("The review failed or was stopped: " + s, runs + [line(notice(CALL, s))], "Run the independent acceptance")
              for s in ("failed", "stopped", "killed") for line in (host_user, host_queued)),
            ("A second round still running", runs + [host_user(done), launch("toolu_02", "Review: x"), launched("toolu_02")], None),
            ("A notice of another agent", runs + lookup, STILL),
            ("A quoted notice: a file read", runs + [read], STILL),
            ("A quoted notice: the agent's own text", runs + [said], STILL),
            ("A quoted notice: a typed message", runs + [typed], STILL),
            ("A quoted notice: a typed message, queued", runs + [queued, operation], STILL),
            ("A quoted notice: in the report of another agent", runs + [host_user(notice(OTHER, result=done))], STILL)]
    for name, lines, want in rows:
        got = archive_guard(t, lines)
        step("6 " + name, got == "passed" if want is None else "src/app.py" in got and want in got, got)
    got = archive_guard(t, [edit, launch(CALL, "Review: x"), foreground], agent=True)
    step("6 A foreground review", got == "passed", got)

code, out = sdd(ROOT, "validate", "--all")
step("5 validate --all", code == 0 and out.strip().endswith("0 errors"), "exit %d, %s" % (code, out.strip().splitlines()[-1]))
print("archive-gates stand: %s" % ("all steps passed" if ok else "FAILED"))
sys.exit(0 if ok else 1)
