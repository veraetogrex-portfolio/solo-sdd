# Proposal

## Why

Two texts agents read that are wrong, 2026-12-25 at 430a8ad.

1. Step 7a of `project-init` decides with `git check-ignore -v` whether `.gitignore` hides the specs. In a repository with `*.md` and `!AGENTS.md` the command prints the `!` rule and exits 0, so the step takes visible files for hidden, commits nothing and reports a hiding that is not there; without `-v` git prints nothing and exits 1. Cause: `skills/project-init/SKILL.md:55` reads an empty output as "not hidden", and `-v` prints un-ignoring rules too.
2. `docs/stop-conditions.md` SHALL list every stop condition with the file that enforces it. It has no line for a `gate` integration that fails before a commit (`skills/ship/SKILL.md:21`), for an `openspec/` tree without `solo-sdd/` (`skills/spec-next/SKILL.md:14`) and for the two passes of the outside fact check (`global/AGENTS.md:50`), and three rows name `SKILL.md` files whose text moved to `skills/spec-next/acceptance.md` and `skills/spec-dispatch/merge.md`. Cause: the test checks only that the named files exist.

## What Changes

- `project-init` takes a path for hidden only when git ignores it, and names the rule that hides it.
- `docs/stop-conditions.md` lists the three stops, and every row names the file that holds its text; a test reads the text, not only the file name.

## Capabilities

### New Capabilities

### Modified Capabilities
- `project-init`: Hidden process artifacts
- `readme-content`: Stop conditions in the README

## Impact

`skills/project-init/SKILL.md`, `docs/stop-conditions.md`, `tests/test_readme.py`, `tests/test_skill_commands.py`

## Out of Scope

- Files under a visible `solo-sdd/` that a rule such as `*.md` hides: `git add` leaves them out; a row of the next batch.
- The other findings of the same audit: the neighbouring changes of this plan take the P1 ones, the P2 and P3 ones wait for a next batch.

## Depends On

none

## Source

"Yes, all 21" (2026-12-25, translated from Russian), answering the agent's question "Shall we fix the important findings of the audit?" about the 21 P1 findings of the audit of 2026-12-25 at commit 430a8ad
