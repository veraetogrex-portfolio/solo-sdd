# Proposal

## Why

Reproduction, 2026-12-24, audit `docs/audit-2026-12-24.md`: `/review-principles parallel` in this repository takes for each archived change the latest commit whose subject names its id: the `<id>: archived (#n)` commit or the plan commit `change: <id> (#n)`, whose diff outside `solo-sdd/` is empty or holds only `LESSONS.md`; both `Review:` variants get an empty diff and every owner remark reads `missed`.

Cause: `skills/review-principles/SKILL.md:41` takes the latest commit naming the id and lists only the subject forms `<id>: …` and `change: <id> …`, not the squash form `<id> (#n)`; the spec Golden answers held out says the same; the stand fixture has one commit per change (`tests/stands/review-principles.py:48`).

## What Changes

- A change's diff is the diffs, oldest first, of every commit whose subject names its id (`<id> (#n)`, `<id>: …`, `change: <id> …`, a list of ids), without `solo-sdd/`, without the root `AGENTS.md`, `LESSONS.md` and `REVIEW.md`, and without commit messages; the skill gives the commands that print it, for squash and merge commits.
- Its PRs are the `(#<n>)` of those commits with a diff left; the held-out `REVIEW.md` leaves out the remarks on the PR of every one of the change's commits, plan and archive PRs included.
- A change with owner remarks but no diff left or no golden answer is skipped and named, the next one takes its place; the `parallel` report gets a line of the skipped changes and of the remarks not scored.
- The stand `tests/stands/review-principles.py` gets `selftest`, which runs those commands of the skill text on its fixture.

## Capabilities

### New Capabilities

### Modified Capabilities
- `review-principles`: Golden answers held out, Reviewer match measured; the new requirements Commits of a measured change and Diff of a measured change

## Impact

`skills/review-principles/SKILL.md`, `tests/stands/review-principles.py`, `tests/test_review_principles_stand.py`, `tests/affected.json`

## Out of Scope

- The measured quality of the reviewer: a run of the skill, not this change.
- What the `Review:` reviewer of `spec-next` gets: `fix-review-rules-base-source`.
- The skill usage table of `docs/rules-audit.md`: `fix-process-docs-drift`.
- A plan commit whose subject names no id (`change: 17 audit fixes (#161)`): it belongs to no change, so remarks on its PR are not held out.
- Other open changes touch neither the skill nor its spec.

## Depends On

none

## Source

"Decide everything; you may raise the number of parallel changes in work to 4" (2026-12-24, translated from Russian), answering the audit report of `docs/audit-2026-12-24.md` (P1 7, P2 22, P3 18), after "Fix the P1 first" (2026-12-24, translated from Russian)
