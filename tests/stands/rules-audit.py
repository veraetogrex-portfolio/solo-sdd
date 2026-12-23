"""rules-audit stand: checks docs/rules-audit.md against the rules files and the saved guide runs.

A fixed finding is no longer quoted in its file, an amended one has the added text in the file, a kept one has a reason,
a moved one names a change that exists; signals of outdated prompting and capitalised pressure words are not found in
the prompt surface (skills with their step files, the global rules, the algorithm, templates) unless a kept row quotes
the line. Rows of every run are read: `A-` (09.11.2026), `B-` (prompt audit), `H-` (harness audit, matched by rows only),
`R-` (findings only the repeat audit gave).
Each guide report in docs/rules-audit-runs/ (`<date>-prompt.md`, `-harness.md`, `-repeat.md`) opens with a line
`Transcript: <path>` and holds the last answer of that subagent transcript verbatim; every `B-` and `H-` quote stands in
its report, and every repeat finding still in its file has a row. Then the same checks on temporary copies, each with one
fault planted: the stand must catch it.
Run from the repository root: python3 tests/stands/rules-audit.py. Creates and removes its temporary folders itself."""
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
SURFACE = ["skills/*/*.md", "global/AGENTS.md", "ALGORITHM.md", "templates/**/*.*"]
SIGNALS = re.compile(
    r"step by step|deep breath|scratchpad|take your time|double-check|"
    r"claude-(2|3|instant)|(sonnet|opus|haiku) 4\b", re.I)
PRESSURE = re.compile(r"\bIMPORTANT\b|\bYOU MUST\b")
RUNS = "docs/rules-audit-runs"
REPORT = {"B": "prompt", "H": "harness", "R": "repeat"}
EDITS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}


def projects(root):
    """The Claude Code folder of this project's session transcripts."""
    return pathlib.Path.home() / ".claude/projects" / re.sub(r"[^A-Za-z0-9]", "-", str(pathlib.Path(root).resolve()))


def cells(line):
    """The cells of a markdown table row by its own rules: split on unescaped `|`, `\\|` and `\\"` unescaped."""
    parts = re.split(r"(?<!\\)\|", line.strip().strip("|"))
    return [x.strip().replace("\\|", "|").replace('\\"', '"') for x in parts]


def unquote(text):
    """A quote cell without its one outer pair of double quotes; inner quotes kept."""
    return text[1:-1] if len(text) >= 2 and text[0] == text[-1] == '"' else text


def rows(root):
    """(id, path, quote, status) of every `A-`, `B-`, `H-` and `R-` row."""
    for line in (root / "docs/rules-audit.md").read_text(encoding="utf-8").splitlines():
        if re.match(r"\| [ABHR]-\d", line):
            c = cells(line)
            yield c[0], re.split(r"[: ]", c[1], maxsplit=1)[0], unquote(c[2]), c[-1]


def answer(transcript):
    """(last answer, edit tools called) of a subagent transcript: its last text block or SubagentHandback message;
    (None, set()) if unreadable."""
    last, edits = None, set()
    try:
        lines = pathlib.Path(transcript).read_text(encoding="utf-8").splitlines()
    except OSError:
        return None, edits
    for line in lines:
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("type") != "assistant":
            continue
        for c in r.get("message", {}).get("content", []) or []:
            if not isinstance(c, dict):
                continue
            if c.get("type") == "text" and c.get("text", "").strip():
                last = c["text"]
            elif c.get("type") == "tool_use" and c.get("name") == "SubagentHandback":
                last = (c.get("input") or {}).get("message", last)
            elif c.get("type") == "tool_use" and c.get("name") in EDITS:
                edits.add(c["name"])
    return last, edits


def reports(root, base=None):
    """{kind: [body, ...]} of every report of each kind, and the problems of every report. A transcript is one of this
    project's subagent transcripts (`<base>/<session>/subagents/agent-*.jsonl`) that called no edit tool."""
    found, problems = {}, []
    base = pathlib.Path(base or projects(root)).resolve()
    folder = root / RUNS
    for f in sorted(folder.glob("*.md")) if folder.is_dir() else []:
        m = re.fullmatch(r"(\d{4}-\d{2}-\d{2})-(prompt|harness|repeat)\.md", f.name)
        if not m:
            continue
        head, _, body = f.read_text(encoding="utf-8").partition("\n\n")
        if not head.startswith("Transcript: "):
            problems.append("report: %s has no Transcript line" % f.name)
            continue
        path = pathlib.Path(head[len("Transcript: "):].strip())
        real = path.resolve()
        if real.parent.name != "subagents" or real.parent.parent.parent != base or not real.name.startswith("agent-"):
            problems.append("report: %s: transcript outside %s/<session>/subagents" % (f.name, base))
            continue
        session = base / (real.parent.parent.name + ".jsonl")
        agent = real.stem[len("agent-"):]
        try:
            named = agent in session.read_text(encoding="utf-8")
        except OSError:
            named = False
        if not named:
            problems.append("report: %s: session %s does not name agent %s" % (f.name, session.name, agent))
            continue
        said, edits = answer(real)
        if edits:
            problems.append("report: %s: its subagent called %s" % (f.name, ", ".join(sorted(edits))))
        if said is None:
            problems.append("report: %s: transcript not readable" % f.name)
        elif said.strip() != body.strip():
            problems.append("report: %s differs from its transcript" % f.name)
        found.setdefault(m.group(2), []).append(body)
    return found, problems


def requirements(root, capability):
    """The `### Requirement:` names of a main spec."""
    try:
        text = (root / "solo-sdd/specs" / capability / "spec.md").read_text(encoding="utf-8")
    except OSError:
        return set()
    return {m.group(1).strip() for m in re.finditer(r"(?m)^### Requirement: (.+)$", text)}


def changes(root):
    base = root / "solo-sdd/changes"
    names = {p.name for p in base.iterdir()} if base.is_dir() else set()
    names |= {re.sub(r"^\d{4}-\d{2}-\d{2}-", "", p.name) for p in (base / "archive").iterdir()} \
        if (base / "archive").is_dir() else set()
    return names


def check(root, base=None):
    problems, fixed, kept = [], 0, 0
    # personal skills of a working copy lie on disk outside git: only tracked files are audited
    tracked = set(subprocess.run(["git", "-C", str(root), "ls-files"], capture_output=True, text=True,
                                 stdin=subprocess.DEVNULL).stdout.split())
    found, problems = reports(root, base)
    all_rows = list(rows(root))
    kept_quotes = []
    for fid, path, quote, status in all_rows:
        f = root / path
        if status == "fixed" or re.fullmatch(r"fixed \(run \d{4}-\d{2}-\d{2} [\w.-]+\)", status):
            fixed += 1
            if not f.is_file():
                problems.append("%s: no file %s" % (fid, path))
            elif quote in f.read_text(encoding="utf-8"):
                problems.append("%s: quote remained in %s" % (fid, path))
        elif status.startswith("amended:"):
            fixed += 1
            added = unquote(status[len("amended:"):].strip())
            if not added or not f.is_file() or added not in f.read_text(encoding="utf-8"):
                problems.append("%s: no addition in %s" % (fid, path))
        elif status.startswith("kept:") and status[len("kept:"):].strip():
            kept += 1
            kept_quotes.append(quote)
            moved = re.match(r"kept: moved to change ([\w-]+)", status)
            if moved and moved.group(1) not in changes(root):
                problems.append("%s: no change %s" % (fid, moved.group(1)))
        else:
            problems.append("%s: status without a reason: %s" % (fid, status))
        if "not made:" in status:
            named = re.findall(r"Requirement (.+?) of `([\w-]+)`", status.split("not made:", 1)[1])
            if not named:
                problems.append("%s: not made names no requirement" % fid)
            for name, cap in named:
                if name not in requirements(root, cap):
                    problems.append("%s: no requirement %s in %s" % (fid, name, cap))
        kind = REPORT.get(fid[0])
        if kind:
            texts = [" | ".join(cells(line)) for body in found.get(kind, []) for line in body.splitlines()]
            if not any(quote in line for line in texts):
                problems.append("%s: not in the run report" % fid)
    for pattern in SURFACE:
        for f in sorted(root.glob(pattern)):
            rel = str(f.relative_to(root))
            if rel not in tracked:
                continue
            for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
                if SIGNALS.search(line):
                    problems.append("signal: %s:%d" % (rel, n))
                elif PRESSURE.search(line) and not any(q and q in line for q in kept_quotes):
                    problems.append("signal: %s:%d" % (rel, n))
    for body in found.get("repeat", []):
        for line in body.splitlines():
            c = cells(line)
            if not line.startswith("|") or c[0] == "file" or (c[0] and set(c[0]) <= set("-: ")):
                continue
            if len(c) < 3 or not c[0]:
                problems.append("repeat: unreadable row: %s" % line[:60])
                continue
            path, quote = c[0].strip("`").split(":")[0], unquote(c[1])
            f = root / path
            held = [r for r in all_rows if r[2] and r[1] == path and (quote in r[2] or r[2] in quote)]
            if not quote or not f.is_file():
                problems.append("repeat: %s: quote not found" % path)
            elif quote in f.read_text(encoding="utf-8"):
                if not held:
                    problems.append("repeat: %s: no row" % path)
            elif not any(r[3].startswith(("fixed", "amended:")) for r in held):
                problems.append("repeat: %s: quote not found" % path)
    return fixed, kept, problems


DOC = """# audit

| ID | Where | Quote | Pattern | Why | Confidence | Action | Status |
|---|---|---|---|---|---|---|---|
| A-01 | skills/a/SKILL.md:1 | "old fixed line" | 2 | x | high | rewrite | fixed |
| A-02 | skills/a/SKILL.md:2 | "kept line" | 2 | x | high | flag | amended: "added line" |
| B-01 | skills/a/step.md:1 | "step line gone" | 1d | x | high | rewrite | fixed |
| B-02 | skills/a/SKILL.md:3 | "IMPORTANT: stop before a paid call" | 1a | x | high | flag | kept: boundary |
| H-01 | global/work_hooks.py:1 | "a hook check" | h | x | high | flag | kept: proposed drop, waits for a run |
"""


def fixture(d, repeat=None):
    """A temporary repository with one row of each kind and its run reports; returns its root. Its transcripts lie in
    `<root>/projects/s/subagents`, the base check() gets."""
    root = pathlib.Path(d)
    (root / "skills/a").mkdir(parents=True)
    (root / "global").mkdir()
    (root / "docs" / "rules-audit-runs").mkdir(parents=True)
    (root / "docs/rules-audit.md").write_text(DOC, encoding="utf-8")
    (root / "skills/a/SKILL.md").write_text("new line\nkept line\nadded line\nIMPORTANT: stop before a paid call\n",
                                            encoding="utf-8")
    (root / "skills/a/step.md").write_text("step line now\n", encoding="utf-8")
    (root / "global/work_hooks.py").write_text("# a hook check\n", encoding="utf-8")
    for kind, text in (("prompt", '| skills/a/step.md | "step line gone" |\n| skills/a/SKILL.md | '
                                  '"IMPORTANT: stop before a paid call" |\n'),
                       ("harness", '| global/work_hooks.py | "a hook check" |\n'),
                       ("repeat", repeat or "| file | quote | pattern |\n|---|---|---|\n")):
        (root / "projects/s/subagents").mkdir(parents=True, exist_ok=True)
        with open(root / "projects/s.jsonl", "a", encoding="utf-8") as sess:
            sess.write(json.dumps({"agentId": kind}) + "\n")
        t = root / "projects/s/subagents" / ("agent-%s.jsonl" % kind)
        t.write_text(json.dumps({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "SubagentHandback", "input": {"message": text}}]}}) + "\n", encoding="utf-8")
        (root / RUNS / ("2026-12-23-%s.md" % kind)).write_text("Transcript: %s\n\n%s" % (t, text), encoding="utf-8")
    subprocess.run(["git", "-C", str(root), "init", "-q"], check=True, stdin=subprocess.DEVNULL)
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True, stdin=subprocess.DEVNULL)
    return root


def selfchecks():
    """(name, caught) for each planted fault; the clean fixture must give no problem."""
    out = []
    with tempfile.TemporaryDirectory() as d:
        root = fixture(d)
        clean = check(root, root / "projects")[2]
        out.append(("clean copy has no problem", not clean))

        def planted(name, edit, want):
            with tempfile.TemporaryDirectory() as e:
                r = pathlib.Path(e) / "r"
                shutil.copytree(root, r)
                for rep in (r / RUNS).glob("*.md"):
                    rep.write_text(rep.read_text(encoding="utf-8").replace(str(root), str(r)), encoding="utf-8")
                edit(r)
                subprocess.run(["git", "-C", str(r), "add", "-A"], check=True, stdin=subprocess.DEVNULL)
                out.append((name, any(p.startswith(want) for p in check(r, r / "projects")[2])))

        def append(path, text):
            return lambda r: (r / path).write_text((r / path).read_text(encoding="utf-8") + text, encoding="utf-8")

        planted("a B- quote returned in a step file", append("skills/a/step.md", "step line gone\n"),
                "B-01: quote remained in skills/a/step.md")
        planted("a report edited after its run", append(RUNS + "/2026-12-23-prompt.md", "added later\n"),
                "report: 2026-12-23-prompt.md differs from its transcript")

        def drop_row_quote(r):
            for name in ("projects/s/subagents/agent-prompt.jsonl", RUNS + "/2026-12-23-prompt.md"):
                p = r / name
                p.write_text(p.read_text(encoding="utf-8").replace("step line gone", "another line"), encoding="utf-8")
        planted("a row missing from its report", drop_row_quote, "B-01: not in the run report")

        def repeat_without_row(r):
            text = "| file | quote | pattern |\n|---|---|---|\n| skills/a/SKILL.md | \"new line\" | 1a |\n"
            p, t = r / RUNS / "2026-12-23-repeat.md", r / "projects/s/subagents/agent-repeat.jsonl"
            t.write_text(json.dumps({"type": "assistant", "message": {"content": [
                {"type": "text", "text": text}]}}) + "\n", encoding="utf-8")
            p.write_text("Transcript: %s\n\n%s" % (t, text), encoding="utf-8")
        planted("a repeat finding without a row", repeat_without_row, "repeat: skills/a/SKILL.md: no row")
        planted("a capitalised IMPORTANT without a kept row", append("skills/a/step.md", "IMPORTANT: run it\n"),
                "signal: skills/a/step.md:2")
        def outside(r):
            t = r / "agent-prompt.jsonl"
            shutil.copy(r / "projects/s/subagents/agent-prompt.jsonl", t)
            p = r / RUNS / "2026-12-23-prompt.md"
            p.write_text(p.read_text(encoding="utf-8").replace(str(r / "projects/s/subagents/agent-prompt.jsonl"),
                                                               str(t)), encoding="utf-8")
        planted("a transcript outside the project's subagents folder", outside,
                "report: 2026-12-23-prompt.md: transcript outside")

        def editing(r):
            t = r / "projects/s/subagents/agent-harness.jsonl"
            t.write_text(json.dumps({"type": "assistant", "message": {"content": [
                {"type": "tool_use", "name": "Edit", "input": {}}]}}) + "\n" + t.read_text(encoding="utf-8"),
                encoding="utf-8")
        planted("a transcript whose subagent edited a file", editing, "report: 2026-12-23-harness.md: its subagent called Edit")

        def unreadable(r):
            text = '| file | quote | pattern |\n|---|---|---|\n| skills/a/SKILL.md | "new \\"line" | 1a |\n'
            p, t = r / RUNS / "2026-12-23-repeat.md", r / "projects/s/subagents/agent-repeat.jsonl"
            t.write_text(json.dumps({"type": "assistant", "message": {"content": [
                {"type": "text", "text": text}]}}) + "\n", encoding="utf-8")
            p.write_text("Transcript: %s\n\n%s" % (t, text), encoding="utf-8")
        planted("a repeat quote that stands in no file and no fixed row", unreadable,
                "repeat: skills/a/SKILL.md: quote not found")
        def unnamed(r):
            (r / "projects/s.jsonl").write_text(json.dumps({"agentId": "prompt"}) + "\n", encoding="utf-8")
        planted("a transcript its session does not name", unnamed, "report: 2026-12-23-harness.md: session s.jsonl does not name agent harness")
        def empty_cell(r):
            text = '| file | quote | pattern |\n|---|---|---|\n|  | "new line" | 1a |\n'
            p, t = r / RUNS / "2026-12-23-repeat.md", r / "projects/s/subagents/agent-repeat.jsonl"
            t.write_text(json.dumps({"type": "assistant", "message": {"content": [
                {"type": "text", "text": text}]}}) + "\n", encoding="utf-8")
            p.write_text("Transcript: %s\n\n%s" % (t, text), encoding="utf-8")
        planted("a repeat row with an empty file cell", empty_cell, "repeat: unreadable row")
        def wrong_requirement(r):
            (r / "solo-sdd/specs/x").mkdir(parents=True)
            (r / "solo-sdd/specs/x/spec.md").write_text("### Requirement: Real one\n", encoding="utf-8")
            (r / "docs/rules-audit.md").write_text(DOC.replace(
                "kept: proposed drop, waits for a run", "kept: not made: Requirement Wrong one of `x` holds it"),
                encoding="utf-8")
        planted("a not-made row naming a requirement its spec lacks", wrong_requirement, "H-01: no requirement Wrong one in x")

        with tempfile.TemporaryDirectory() as e:
            r = pathlib.Path(e) / "r"
            shutil.copytree(root, r)
            for rep in (r / RUNS).glob("*.md"):
                rep.write_text(rep.read_text(encoding="utf-8").replace(str(root), str(r)), encoding="utf-8")
            wrong_requirement(r)
            (r / "docs/rules-audit.md").write_text(DOC.replace(
                "kept: proposed drop, waits for a run", "kept: not made: Requirement Real one of `x` holds it"),
                encoding="utf-8")
            out.append(("clean: a not-made row naming a real requirement", not check(r, r / "projects")[2]))
        planted("a moved row naming no change",
                lambda r: (r / "docs/rules-audit.md").write_text(DOC.replace(
                    "kept: proposed drop, waits for a run", "kept: moved to change no-such-change"), encoding="utf-8"),
                "H-01: no change no-such-change")
    return out


fixed, kept, problems = check(ROOT)
for p in problems:
    print("FAILED", p)
counts = {k: sum(1 for r in rows(ROOT) if r[0].startswith(k + "-")) for k in "ABHR"}
print("repository: rows A %d, B %d, H %d, R %d; fixed %d, kept with a reason %d, open %d"
      % (counts["A"], counts["B"], counts["H"], counts["R"], fixed, kept, len(problems)))

caught = True
with tempfile.TemporaryDirectory() as d:
    tmp = pathlib.Path(d)
    (tmp / "docs").mkdir()
    shutil.copy(ROOT / "docs/rules-audit.md", tmp / "docs/rules-audit.md")
    fid, path, quote, _ = next(r for r in rows(ROOT) if r[3] == "fixed" and r[0].startswith("A-"))
    (tmp / path).parent.mkdir(parents=True, exist_ok=True)
    (tmp / path).write_text((ROOT / path).read_text(encoding="utf-8") + "\n" + quote + "\n", encoding="utf-8")
    hit = any(p.startswith(fid + ": quote remained") for p in check(tmp)[2])
    print("copy with the returned quote %s: %s" % (fid, "caught" if hit else "NOT caught"))
    caught = caught and hit
    fid, path, _, _ = next(r for r in rows(ROOT) if r[3].startswith("amended:"))
    (tmp / path).parent.mkdir(parents=True, exist_ok=True)
    (tmp / path).write_text("", encoding="utf-8")
    hit = any(p.startswith(fid + ": no addition") for p in check(tmp)[2])
    print("copy without the addition %s: %s" % (fid, "caught" if hit else "NOT caught"))
    caught = caught and hit
for name, hit in selfchecks():
    label = name if name.startswith("clean") else "copy with " + name
    print("%s: %s" % (label, ("clean" if name.startswith("clean") else "caught") if hit else "NOT caught"))
    caught = caught and hit

ok = not problems and caught
print("total: %s" % ("open findings 0" if ok else "there are open findings"))
sys.exit(0 if ok else 1)
