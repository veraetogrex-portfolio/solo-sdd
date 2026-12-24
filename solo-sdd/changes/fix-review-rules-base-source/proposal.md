# Proposal

## Why

Reproduction, 2026-12-24, audit `docs/audit-2026-12-24.md`: a repository whose `origin/main` has `REVIEW.md` and whose branch `old` has none, with `solo-sdd/config` in `.gitignore`; the change agent writes `delivery.base: old` into its worktree's ignored config; `solo-sdd review-rules` prints `review rules: none` and exits 0, instead of `review rules: delivery.base changed by this change` and exit 1.

Cause: `solo_sdd/review_rules.py:37` reads `delivery.base` from the working copy's settings, and the move check at `:85` fires only when git lists `solo-sdd/config` (`:81` lists untracked files with `--exclude-standard`, which skips ignored ones).

## What Changes

- When `solo-sdd/config` is not tracked at `HEAD`, `review-rules` reads `delivery.base` from the main checkout (the worktree of `--git-common-dir`); a working copy whose value differs from it gives `review rules: delivery.base changed by this change`, exit 1.

## Capabilities

### New Capabilities

### Modified Capabilities
- `review-rules`: Rules the change writes

## Impact

`solo_sdd/review_rules.py`, `tests/test_integration_run.py`

## Out of Scope

- A config written into `.git/info/exclude` by the agent counts as ignored and is covered by the same check.

## Depends On

none

## Source

"Decide everything; you may raise the number of parallel changes in work to 4" (2026-12-24, translated from Russian), answering the audit report of `docs/audit-2026-12-24.md` (P1 7, P2 22, P3 18), after "Fix the P1 first" (2026-12-24, translated from Russian)
