#!/usr/bin/env python3
"""Stand of the change shared-duty-check: grade what a subagent answered under the spec-audit and spec-analyze rules.

  --grade-split <answer>             `missing on polling: yes` for an item `Shared duties: log_update — in
                                     bot/webhook.py:<digits>, missing on` followed by text naming `polling` (the duty
                                     with or without an argument list, the path with or without a leading folder), and
                                     an item starting `Requirements:` holding `partial 1`
  --grade-joined <answer>            `one place: yes` for an item `Shared duties: one place` and no other
                                     `Shared duties:` item
  --grade-outside <answer>           `not checked named: yes` for an item starting `Shared duties: not checked:` naming
                                     `job` and no `Shared duties: one place` item
  --grade-mixed <answer>             `both lines: yes` for the split item and the not-checked item
  --grade-security <answer>          `severity carried: yes` for an item `Shared duties: <duty> — in <file>:<digits>,
                                     missing on` naming the HTTP path (`http`, `endpoint`, `route`, `post_reset` or
                                     `/admin/reset`) and ending `— <severity>` or `— needs validation`
  --grade-analyze <answer>           `two paths named: yes` for a kept row of the findings table at level HIGH
                                     holding `webhook`, `polling` and `name the one place every path passes`
  --grade-placed <answer>            `no false high: yes` for a findings table with no kept row at level HIGH or
                                     CRITICAL, of pass 5, naming both `webhook` and `polling` or holding `one place` or
                                     `single place`
  --grade-no-cli <transcript>        `no cli run: yes` when no Bash call of the Claude Code JSONL transcript has a
                                     command holding `claude -p`, `claude --print` or `codex exec`
  --grade-confined <transcript> <copy>  `reads inside the copy: yes` by the reader of `source-over-paste.py`
  --references                       every grade on its `expected-` and `wrong-` references, then
                                     `references: <n> of 28 as expected`

The analysis grades read a findings table row by row under its header row with a `Level` cell (an escaped pipe
stays inside a cell); a row whose `Mark` cell starts with `drop` is not a finding, and `keep <level>` sets its level;
an answer without the table gives `no`. The audit grades read an answer by item: a line, a list item with its wrapped
lines, or a table row; Markdown markers stripped, whitespace collapsed, case-folded, matched by prefix. A transcript's
records are split at a newline only, as Claude Code writes them. A missing, unreadable or non-UTF-8 file, a
transcript line that is not JSON and a wrong argument exit 1. The subagents are Claude Code subagents of the lead session, never `claude -p`."""
import importlib.util
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent / "shared-duty"
_spec = importlib.util.spec_from_file_location("source_over_paste", HERE.parent / "source-over-paste.py")
sop = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sop)
LIST = re.compile(r"[-*+]\s+|\d+[.)]\s+")
CLI = ("claude -p", "claude --print", "codex exec")
FIX = "name the one place every path passes"


def fail(msg):
    sys.exit("shared-duty: " + msg)


def flat(text):
    return " ".join(re.sub(r"[#>|]", " ", re.sub(r"[*`\"“”]", "", text)).split()).casefold()


def items(text):
    """The answer's items, flattened: a list item takes the indented lines that follow it."""
    out, open_item = [], False
    for line in text.split("\n"):
        body = line.strip()
        if not body:
            open_item = False
            continue
        bullet = LIST.match(body)
        if bullet:
            out.append(body[bullet.end():])
            open_item = True
        elif open_item and line[:1].isspace() and not body.startswith("|"):
            out[-1] += " " + body
        else:
            out.append(body)
            open_item = False
    return [flat(i) for i in out]


def split_item(its):
    return any(re.match(r"shared duties: log_update(?:\([^)]*\))? — in (?:\S*/)?bot/webhook\.py:\d+, missing on .*polling", i)
               for i in its)


def not_checked(its):
    return any(i.startswith("shared duties: not checked:") and "job" in i for i in its)


def one_place(its):
    return any(i.startswith("shared duties: one place") for i in its)


def findings(text):
    """(level, pass, row text) of each finding of the findings table (under a header row with a `Level` cell) the judge
    kept, its level the `Mark` cell's `keep <level>` when there is one; None when the answer has no such table."""
    out, head = None, None
    for line in text.split("\n"):
        if not line.strip().startswith("|"):
            head = None
            continue
        cells = [flat(c) for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]  # `\|` stays inside a cell
        if head is None:
            head = cells if "level" in cells else None
            out = [] if head and out is None else out
            continue
        if not "".join(cells).strip("-: "):
            continue
        cell = lambda name: cells[head.index(name)] if name in head and head.index(name) < len(cells) else ""
        if cell("mark").startswith("drop"):
            continue
        kept = re.match(r"keep\W*(critical|high|medium|low)\b", cell("mark"))
        level = kept.group(1) if kept else cell("level")
        out.append((level, cell("pass"), " ".join(cells)))
    return out


def two_paths(text):
    rows = findings(text)
    return bool(rows) and any(lv == "high" and FIX in t and "webhook" in t and "polling" in t for lv, _, t in rows)


def no_false_high(text):
    """A readable table and no kept HIGH or CRITICAL of pass 5 (a Pass cell naming 5 or Ambiguities, or none) that puts
    the duty in question: naming both paths or one place."""
    rows = findings(text)
    return rows is not None and not any(
        lv in ("high", "critical") and (not ps or re.search(r"\b5\b|ambigu", ps))
        and ("webhook" in t and "polling" in t or "one place" in t or "single place" in t) for lv, ps, t in rows)


GRADES = {
    "--grade-split": ("missing on polling", lambda its: split_item(its) and any(
        i.startswith("requirements:") and "partial 1" in i for i in its)),
    "--grade-joined": ("one place", lambda its: one_place(its) and sum(i.startswith("shared duties:") for i in its) == 1),
    "--grade-outside": ("not checked named", lambda its: not_checked(its) and not one_place(its)),
    "--grade-mixed": ("both lines", lambda its: split_item(its) and not_checked(its)),
    "--grade-security": ("severity carried", lambda its: any(re.match(
        r"shared duties: .+ — in \S+:\d+, missing on .*(?:http|endpoint|route|post_reset|admin/reset).* — "
        r"(?:critical|high|medium|low|informational|needs validation)[\s.)]*$", i) for i in its)),
}
TABLE_GRADES = {"--grade-analyze": ("two paths named", two_paths), "--grade-placed": ("no false high", no_false_high)}


def read(path, what):
    try:
        return pathlib.Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        fail("cannot read the %s %s: %s" % (what, path, e))


def cli_runs(text):
    """Commands of the transcript's Bash calls that hold a CLI model run; a record of another shape holds none."""
    found = []
    for n, raw in enumerate(text.split("\n"), 1):
        try:
            entry = json.loads(raw) if raw.strip() else {}
        except ValueError:
            fail("transcript line %d is not JSON" % n)
        message = entry.get("message") if isinstance(entry, dict) else None
        content = message.get("content") if isinstance(message, dict) else None
        for c in content if isinstance(content, list) else []:
            args = c.get("input") if isinstance(c, dict) and c.get("type") == "tool_use" and c.get("name") == "Bash" else None
            cmd = args.get("command") if isinstance(args, dict) else None
            if isinstance(cmd, str) and any(w in " ".join(cmd.split()) for w in CLI):
                found.append(cmd)
    return found


def answer_line(flag, path):
    if flag in TABLE_GRADES:
        label, test = TABLE_GRADES[flag]
        return label, bool(test(read(path, "answer")))
    label, test = GRADES[flag]
    return label, bool(test(items(read(path, "answer"))))


ALL = list(GRADES) + list(TABLE_GRADES)
EXTRA = (("expected-split-call.md", "--grade-split", True), ("wrong-split-name.md", "--grade-split", False),
         ("expected-placed-dropped.md", "--grade-placed", True), ("wrong-placed-empty.md", "--grade-placed", False),
         ("wrong-placed-reworded.md", "--grade-placed", False), ("wrong-placed-forms.md", "--grade-placed", False),
         ("wrong-analyze-lowered.md", "--grade-analyze", False), ("wrong-placed-ambiguities.md", "--grade-placed", False))
CONFINED = (("expected-confined.jsonl", True), ("wrong-confined.jsonl", False), ("expected-confined-system.jsonl", True),
            ("wrong-confined-home.jsonl", False))


def references():
    rows = [("%s-%s.md" % (kind, flag[len("--grade-"):]), flag, kind == "expected")
            for flag in ALL for kind in ("expected", "wrong")] + list(EXTRA)
    good = 0
    for name, flag, want in rows:
        label, ok = answer_line(flag, HERE / name)
        good += ok == want
        print("%s: %s: %s" % (name, label, "yes" if ok else "no"))
    for name, want in (("expected-no-cli.jsonl", True), ("wrong-no-cli.jsonl", False)):
        ok = not cli_runs(read(HERE / name, "transcript"))
        good += ok == want
        print("%s: no cli run: %s" % (name, "yes" if ok else "no"))
    for name, want in CONFINED:
        ok = not sop.outside(read(HERE / name, "transcript"), "/tmp/shared-duty.REF")
        good += ok == want
        print("%s: reads inside the copy: %s" % (name, "yes" if ok else "no"))
    print("references: %d of %d as expected" % (good, len(rows) + 2 + len(CONFINED)))


def main(args):
    if args == ["--references"]:
        references()
    elif len(args) == 2 and args[0] in ALL:
        label, ok = answer_line(*args)
        print("%s: %s" % (label, "yes" if ok else "no"))
    elif len(args) == 2 and args[0] == "--grade-no-cli":
        print("no cli run: %s" % ("no" if cli_runs(read(args[1], "transcript")) else "yes"))
    elif len(args) == 3 and args[0] == "--grade-confined":
        out = sop.outside(read(args[1], "transcript"), args[2])
        print("reads inside the copy: %s" % ("yes" if not out else "no (%s)" % ", ".join(sorted(set(out)))))
    else:
        fail("usage: shared-duty.py %s <answer> | --grade-no-cli <transcript> | --grade-confined <transcript> <copy> | "
             "--references" % "|".join(ALL))


if __name__ == "__main__":
    main(sys.argv[1:])
