## Live Scenario

1. `/usr/bin/python3 tests/test_skill_commands.py` passes with the new rows.
2. `/usr/bin/python3 tests/stands/rule-copies.py` prints, for each of the five places (the handback line and the report form of `spec-next`, the PR title of `ship`, the pass table of `ALGORITHM.md`, the G2 texts, the Purpose of `publication`), the text of the rule and of its copy found, the skills and `ALGORITHM.md` read from a layout of this tree by `sync.py push` into a temporary `HOME`, and `5 of 5 places agree`; in a copy of the tree with one place changed back it names that place.

## Needs

none

## Fallback

none needed.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- analyze: G2 has two more short copies, the `spec-analyze` row of `docs/stop-conditions.md` and the Levels of `skills/spec-analyze/SKILL.md` → both are edited here as part of the G2 place, so the count stays five — left alone, they would contradict the gate they cite.
- analyze: the G2 exception is written as an added sentence → the pinned words of G2 in `tests/test_readme.py` stay as they are — no existing assertion changes.
- analyze: the project rule runs the live scenario after the layout → the stand lays this tree out into a temporary `HOME` and reads the copies there — `sync.py push` into the owner's folders is not this run's step.
- analyze: "a kept finding with a reason is closed" would cover an unarchived dependency → the requirement and every copy say it never does.
- analyze: the reader list of Branch and commit prefixes (capability `settings`) does not name `ship` → left: it does not say "only", and Title of a light path pull request states it; the row of `docs/settings.md` is edited.
- analyze: the text to move out of `skills/spec-next/SKILL.md` was not named → nothing moves: the words dropped there already stand in `acceptance.md`.
