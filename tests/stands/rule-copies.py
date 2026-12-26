#!/usr/bin/env python3
"""Stand of change fix-rule-texts-against-specs: five short copies say what the rule they repeat says.

Lays this tree out by `sync.py push` into a temporary HOME, copies the texts a layout may not hold (the
global rules, docs/, the publication spec) next to it, and prints for each of the five places the rule and its copies. Then, one at a time, puts
back the old words of a copy in that temporary layout and checks that exactly its place is named. The real home is never
touched; the temporary folder is removed at the end. The last line is the summary.
`places` is also what `tests/test_skill_commands.py` reads.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NEXT, ACCEPT, SHIP = "skills/spec-next/SKILL.md", "skills/spec-next/acceptance.md", "skills/ship/SKILL.md"
ANALYZE, OUTSIDE, ALGO = "skills/spec-analyze/SKILL.md", "skills/spec-analyze/outside-run.md", "ALGORITHM.md"
RULES, STOPS, PUBLIC = "global/AGENTS.md", "docs/stop-conditions.md", "solo-sdd/specs/publication/spec.md"
LAID = {ALGO: ".local/share/solo-sdd/ALGORITHM.md"}
G2 = ("kept finding", "`Decisions Without Owner`", "an unarchived dependency never does")


def line(text, *words):
    """The first line that holds every word, '' when there is none."""
    return next((l.strip() for l in text.splitlines() if all(w in l for w in words)), "")


def sentence(text, words):
    """The sentence of a one-line text that holds the words, '' when there is none."""
    return next((s for s in re.split(r"(?<=\.) (?=[A-Z])", line(text, words)) if words in s), "")


def section(text, start, end):
    return text.partition(start)[2].partition(end)[0]


def places(read):
    """[(place, rule, [copy], agree)] by read(<repository path>) -> text; an empty rule or copy never agrees."""
    skill, algo, analyze = read(NEXT), read(ALGO), read(ANALYZE)
    rows = []

    rule = sentence(read(ACCEPT), "`REVIEW` field) names every")
    marks = re.findall(r"`[^`]+:`", rule)
    back = section(line(skill, "- Instead of the report"), "the status block in the format", "\n")
    form = "\n".join(l for l in section(skill, "\n## Report", "\n```\n\n").splitlines() if any(m in l for m in marks))
    rows.append(("spec-next handback and report form", rule, [back, form],
                 len(marks) == 2 and "go into the findings line of the `REVIEW` field" in back and all(m in t for m in marks for t in (back, form))))

    rule = line(read(RULES), "the PR title starts with `light:`", "`solo-sdd config get commit.light-prefix`")
    copy = line(section(read(SHIP), "\n7. **PR.**", "\n8. "), "light path")
    rows.append(("ship PR title", rule, [copy], bool(rule) and all(
        w in copy for w in ("starts with the text of `solo-sdd config get commit.light-prefix`",
                            "`delivery.pr-title` is for a change"))))

    want = re.findall(r"^\*\*(\d+[a-z]?)\. ", section(analyze, "\n## Passes\n", "\n## "), re.M)
    got = re.findall(r"^\| (\d+[a-z]?) \|", section(algo, "\n### 4. ", "\n### 5. "), re.M)
    rows.append(("ALGORITHM.md pass table", " ".join(want), [" ".join(got)], bool(want) and got == want))

    rule = sentence(read(OUTSIDE), "A kept finding it does not fix")
    copies = [line(algo, "**Gate G2:**"), line(algo, "| G2 |"),
              line(read(STOPS), "| Open CRITICAL or HIGH findings of `spec-analyze`"),
              line(section(analyze, "\n## Levels\n", "\n## "), "kept finding")]
    rows.append(("gate G2", rule, copies, bool(rule) and all(w in c for w in G2 for c in copies)))

    rule = line(read(PUBLIC), "`solo-sdd/changes/archive/` SHALL be git-ignored", "`solo-sdd/specs/` and the open changes")
    copy = section(read(PUBLIC), "## Purpose\n", "\n\n")
    rows.append(("publication Purpose", rule, [copy], bool(rule) and "`solo-sdd/` in any commit" not in copy and all(
        w in copy for w in ("`solo-sdd/changes/archive/`", "the specs and open changes are tracked"))))
    return rows


# place -> (file, words of the copy, the words put back in their stead), one row per copy
OLD = (
    ("spec-next handback and report form", NEXT, "every `skipped:` and `base not confirmed:` line of `solo-sdd review-rules` ", ""),
    ("spec-next handback and report form", NEXT, "<any `skipped:` and `base not confirmed:` line, as written>\n", ""),
    ("spec-next handback and report form", NEXT, "go into the findings line of the `REVIEW` field", "go nowhere"),
    ("ship PR title", SHIP, "starts with the text of `solo-sdd config get commit.light-prefix`", "is by `delivery.pr-title`"),
    ("ALGORITHM.md pass table", ALGO, "| 4a | ", "| "),
    ("ALGORITHM.md pass table", ALGO, "| 7b | ", "| "),
    ("gate G2", ALGO, " A kept finding the author does not fix, with its reason in `Decisions Without Owner`, counts as closed", ""),
    ("gate G2", ALGO, "a kept finding with its reason in `Decisions Without Owner` counts as closed", ""),
    ("gate G2", STOPS, "a kept finding with its reason in `Decisions Without Owner` counts as closed", ""),
    ("gate G2", ANALYZE, "A kept finding the author does not fix, with its reason in `Decisions Without Owner`,", "A finding"),
    ("gate G2", ALGO, "closed; an unarchived dependency never does", "closed"),
    ("gate G2", ALGO, "closed, an unarchived dependency never does", "closed"),
    ("gate G2", STOPS, "closed, an unarchived dependency never does", "closed"),
    ("gate G2", ANALYZE, "closed; an unarchived dependency never does", "closed"),
    ("publication Purpose", PUBLIC, "the change archive `solo-sdd/changes/archive/`", "`solo-sdd/` in any commit"),
)


def main():
    tmp = tempfile.mkdtemp(prefix="rule-copies-")
    failed = 0
    try:
        p = subprocess.run([sys.executable, "sync.py", "push"], cwd=ROOT, env=dict(os.environ, HOME=tmp), timeout=120,
                           capture_output=True, text=True, stdin=subprocess.DEVNULL)
        if p.returncode:
            print("FAIL sync.py push into a temporary HOME: exit %d\n%s%s" % (p.returncode, p.stdout, p.stderr))
            return 1

        def path(rel):
            return os.path.join(tmp, LAID.get(rel, ".claude/" + rel if rel.startswith("skills/") else "tree/" + rel))

        def read(rel):
            with open(path(rel), encoding="utf-8") as f:
                return f.read()

        for rel in (RULES, STOPS, PUBLIC):
            os.makedirs(os.path.dirname(path(rel)), exist_ok=True)
            shutil.copyfile(os.path.join(ROOT, rel), path(rel))
        now = places(read)
        for name, rule, copies, ok in now:
            print("%s %s\n  rule: %s" % ("ok  " if ok else "FAIL", name, rule or "not found"))
            for copy in copies:
                print("  copy: %s" % (copy.replace("\n", "\n        ") or "not found"))
        for name, rel, new, old in OLD:
            text = read(rel)
            if new in text:
                with open(path(rel), "w", encoding="utf-8") as f:
                    f.write(text.replace(new, old, 1))
                bad = [r[0] for r in places(read) if not r[3]]
                with open(path(rel), "w", encoding="utf-8") as f:
                    f.write(text)
            else:
                bad = "no words to put back"
            ok = bad == [name]
            failed += not ok
            print("%s changed back in %s: names %s" % ("ok  " if ok else "FAIL", rel, bad))
        agree = sum(r[3] for r in now)
        print("%d of %d changed back are named" % (len(OLD) - failed, len(OLD)))
        print("%d of %d places agree" % (agree, len(now)))
        return int(failed > 0 or agree < len(now))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
