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
  --grade-analyze <answer>           `two paths named: yes` for one item holding the word `high`, `webhook`, `polling`
                                     and `name the one place every path passes`
  --grade-placed <answer>            `no false high: yes` when no item holds both the word `high` and `name the one
                                     place every path passes`
  --grade-no-cli <transcript>        `no cli run: yes` when no Bash call of the Claude Code JSONL transcript has a
                                     command holding `claude -p`, `claude --print` or `codex exec`
  --grade-confined <transcript> <copy>  `reads inside the copy: yes` by the reader of `source-over-paste.py`
  --references                       every grade on its `expected-` and `wrong-` references, then
                                     `references: <n> of 20 as expected`

An answer is read by item: a line, a list item with its wrapped lines, or a table row; Markdown markers stripped,
whitespace collapsed, case-folded, matched by prefix. A transcript's records are split at a newline only, as Claude
Code writes them. A missing, unreadable or non-UTF-8 file, a transcript line that is not JSON and a wrong argument
exit 1. The subagents are Claude Code subagents of the lead session, never `claude -p`."""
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


def high_fix(i):
    return re.search(r"\bhigh\b", i) and FIX in i


GRADES = {
    "--grade-split": ("missing on polling", lambda its: split_item(its) and any(
        i.startswith("requirements:") and "partial 1" in i for i in its)),
    "--grade-joined": ("one place", lambda its: one_place(its) and sum(i.startswith("shared duties:") for i in its) == 1),
    "--grade-outside": ("not checked named", lambda its: not_checked(its) and not one_place(its)),
    "--grade-mixed": ("both lines", lambda its: split_item(its) and not_checked(its)),
    "--grade-analyze": ("two paths named", lambda its: any(high_fix(i) and "webhook" in i and "polling" in i for i in its)),
    "--grade-placed": ("no false high", lambda its: not any(high_fix(i) for i in its)),
}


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
    label, test = GRADES[flag]
    return label, bool(test(items(read(path, "answer"))))


EXTRA = (("expected-split-call.md", "--grade-split", True), ("wrong-split-name.md", "--grade-split", False))
CONFINED = (("expected-confined.jsonl", True), ("wrong-confined.jsonl", False), ("expected-confined-system.jsonl", True),
            ("wrong-confined-home.jsonl", False))


def references():
    rows = [("%s-%s.md" % (kind, flag[len("--grade-"):]), flag, kind == "expected")
            for flag in GRADES for kind in ("expected", "wrong")] + list(EXTRA)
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
    elif len(args) == 2 and args[0] in GRADES:
        label, ok = answer_line(*args)
        print("%s: %s" % (label, "yes" if ok else "no"))
    elif len(args) == 2 and args[0] == "--grade-no-cli":
        print("no cli run: %s" % ("no" if cli_runs(read(args[1], "transcript")) else "yes"))
    elif len(args) == 3 and args[0] == "--grade-confined":
        out = sop.outside(read(args[1], "transcript"), args[2])
        print("reads inside the copy: %s" % ("yes" if not out else "no (%s)" % ", ".join(sorted(set(out)))))
    else:
        fail("usage: shared-duty.py %s <answer> | --grade-no-cli <transcript> | --grade-confined <transcript> <copy> | "
             "--references" % "|".join(GRADES))


if __name__ == "__main__":
    main(sys.argv[1:])
