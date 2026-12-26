# Proposal

## Why

Five stands fail on main although what they check seems to work, so a real failure in them goes unseen. Run on main 866ff28 (2026-12-26) as `/usr/bin/python3 tests/stands/<name>.py`:

- `run-decisions.py` 7 of 11 and `review-rounds-five.py` 2 of 3: they look in `skills/spec-dispatch/SKILL.md` and the laid-out `spec-next/SKILL.md` for texts that moved into step files.
- `worktree-native.py`: `project-init has exactly one .gitignore command (found 0)`.
- `owner-traces.py` 4 of 6: `the owner` lines in `copy-check`, `next-up` and `plan-input`, and a step 1 that searches the text before the change and finds nothing in 866ff28.
- `skills-own-cli.py`: step 1 finds a line with the import hint, then a traceback on `spec-plan/SKILL.md` missing in the temporary home: its short `PATH` has no `claude` and its home no `.claude`, so `install` lays out no Claude skills. The other stands that lay out skills pass only where `claude` is in `PATH`.

The cause, as in `fix-stale-stands`: a stand reads the tree by places and wordings that later changes moved, and nothing runs it afterwards. The requirement "Stands pass on the tree that keeps them" already covers it.

## What Changes

- Each of the five passes on the tree that keeps it, reading the skills through `tests/skill_text.py`, or is deleted when each of its checks is held by a test or has no subject any more, with the reason. A check without a subject goes from a kept stand the same way; a check of a deleted stand that no test holds moves into a test.
- A kept stand that lays out skills makes `.claude` in its temporary home, so it does not depend on `PATH`.
- A real defect a stand shows is reported, not hidden.

## Capabilities

### New Capabilities

### Modified Capabilities
Specs: none

## Impact

- `tests/stands/run-decisions.py`
- `tests/stands/review-rounds-five.py`
- `tests/stands/worktree-native.py`
- `tests/stands/owner-traces.py`
- `tests/stands/skills-own-cli.py`
- `tests/test_skill_commands.py`

## Out of Scope

- `fix-history-stands`: the five stands that read a history or a layout this repository no longer has.
- The texts of the skills.
- Running stands in CI.

## Depends On

none

## Source

The owner, 2026-12-26 (translated from Russian): "First the leftovers", choosing the list of leftovers of the report of 2026-12-26 over the release of 0.4.2. The item: seven old stands fail and three point at commits outside main's history (this change takes the five that look for moved texts).
