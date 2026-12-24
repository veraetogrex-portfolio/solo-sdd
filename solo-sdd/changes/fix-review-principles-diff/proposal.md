# Proposal

## Why

Reproduction, 2026-12-24, audit `docs/audit-2026-12-24.md`: `/review-principles parallel` in this repository takes for each archived change the latest commit whose subject names its id: the `<id>: archived (#n)` commit or the plan commit `change: <id> (#n)`, whose diff outside `solo-sdd/` is empty or holds only `LESSONS.md`; both `Review:` variants get an empty diff and every owner remark reads `missed`.

Cause: `skills/review-principles/SKILL.md:41` takes the latest commit naming the id and lists only the subject forms `<id>: …` and `change: <id> …`, not the squash form `<id> (#n)`; the spec Golden answers held out says the same; the stand fixture has one commit per change (`tests/stands/review-principles.py:48`).

## What Changes

- A change's diff is the combined diff, outside `solo-sdd/`, of every commit whose subject names its id (`<id> (#n)`, `<id>: …`, `change: <id> …`), its PR the `(#<n>)` of the commit with code outside `solo-sdd/`.

## Capabilities

### New Capabilities

### Modified Capabilities
- `review-principles`: Golden answers held out

## Impact

`skills/review-principles/SKILL.md`, `tests/stands/review-principles.py`

## Out of Scope

- The measured quality of the reviewer: a run of the skill, not this change.

## Depends On

none

## Source

"Decide everything; you may raise the number of parallel changes in work to 4" (2026-12-24, translated from Russian), answering the audit report of `docs/audit-2026-12-24.md` (P1 7, P2 22, P3 18), after "Fix the P1 first" (2026-12-24, translated from Russian)
