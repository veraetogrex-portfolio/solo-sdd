# Proposal

## Why

Reproduction, 2026-12-24, audit `docs/audit-2026-12-24.md`: a repository whose `origin/main` has `REVIEW.md` and whose branch `old` has none, with `solo-sdd/config` in `.gitignore`; the change agent writes `delivery.base: old` into its worktree's ignored config; `solo-sdd review-rules` prints `review rules: none` and exits 0, instead of `review rules: delivery.base changed by this change` and exit 1.

Cause: `solo_sdd/review_rules.py:37` reads `delivery.base` from the working copy's settings, and the move check at `:85` fires only when git lists `solo-sdd/config` (`:81` lists untracked files with `--exclude-standard`, which skips ignored ones).

## What Changes

- When `solo-sdd/config` is not in the worktree's git index, `review-rules` reads `delivery.base` from the main checkout (the folder that holds the common `.git`), both to find the base ref and to compare; a missing file or key there counts as empty.
- A worktree's own unindexed config whose `delivery.base` differs from the main checkout's gives `review rules: delivery.base changed by this change`, exit 1; a worktree without the file takes the main checkout's value, and this rule does not refuse it.
- The present refusal of a diff that changes `delivery.base` stays: it compares the base ref's config with the worktree's own, so a tracked config the change deletes is refused as now. A tracked config dropped from the index with the base moved to a branch without a config escaped it; the new rule refuses that.
- A `solo-sdd/config` that is not UTF-8 or cannot be opened gives one `review rules: <reason>` line instead of a traceback.
- `docs/cli.md` says where `delivery.base` is read from.

## Capabilities

### New Capabilities

### Modified Capabilities
- `review-rules`: The base of an unindexed config (added)

## Impact

`solo_sdd/review_rules.py`, `tests/test_integration_run.py`, `tests/stands/review-folder-rules.py`, `docs/cli.md`

## Out of Scope

- An agent that works in the main checkout itself, or edits the main checkout's config from its worktree: there is no second copy to compare with.
- A linked worktree whose common git folder is bare or not named `.git` (a bare repository, a submodule, a separate git folder): git names no main checkout there to compare with, so its own value is read as before and an ignored copy can still move the base.
- A tracked config whose edit is hidden by an index flag (`skip-worktree`, `assume-unchanged`): a sparse checkout looks the same.
- `base_ref` of `solo_sdd/integration_run.py`, which picks files for `solo-sdd check --changed` and gives no rules.
- The neighbouring changes of the audit, such as `fix-owner-gate-paths`, `fix-guard-bypass-forms` and `fix-process-docs-drift`.

## Depends On

none

## Source

"Decide everything; you may raise the number of parallel changes in work to 4" (2026-12-24, translated from Russian), answering the audit report of `docs/audit-2026-12-24.md` (P1 7, P2 22, P3 18), after "Fix the P1 first" (2026-12-24, translated from Russian)
