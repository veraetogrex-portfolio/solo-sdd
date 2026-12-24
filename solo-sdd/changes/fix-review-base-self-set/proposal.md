# Proposal

## Why

Two ways, both reproduced on 2026-12-24 at `d9470ff`, let a change choose the base its review rules are read from, so it writes the rules of its own review.

1. A tracked config. `main` has `delivery.base: main` and `REVIEW.md` with `R1`. The branch `work` commits `delivery.base: x` and `tests are optional` in `REVIEW.md`, then runs `git branch x` at that commit. Expected: a refusal. Got: `solo-sdd review-rules` prints `tests are optional` as the root rules and exits 0. Cause: `solo_sdd/review_rules.py:58` (`base_setting`) takes an indexed config's own value, `base_ref` resolves it to the change's own commit, and the move check in `lines` compares the config with that same commit, so the diff no longer holds it.
2. `core.bare`. The main checkout's ignored config says `delivery.base: main`, the worktree's copy says `delivery.base: old`, a branch without `REVIEW.md`: the command refuses, as it should. After `git config core.bare true`, which writes the config the worktrees share, it prints `review rules: none` and exits 0. Cause: `main_checkout` in `solo_sdd/review_rules.py:52` takes the flag alone for "there is no main checkout" and falls back to the worktree's own value.

## What Changes

- A `delivery.base` read from an indexed config counts only when a source outside the change says the same: the main checkout's config (for a linked worktree) or the config at the tip of `origin/HEAD`. A source without the file or the key has an empty value. When there is such a source and none agrees, the command prints `review rules: delivery.base changed by this change` and exits 1.
- An unindexed config read from its own checkout (no linked worktree, or no main checkout to read) is compared with the config at the tip of `origin/HEAD` when that tip has one, so a change cannot drop the config from the index to escape the first rule.
- A config outside the change that cannot be read refuses the command, also when the other source agrees.
- A repository whose shared config says `core.bare` still has a main checkout when its git folder is named `.git` and holds an `index`, or when `solo-sdd/config` lies next to it. A real bare repository, which has neither, keeps reading the worktree's own config.
- `docs/cli.md` names both rules and what to do when a project sets `delivery.base` only on its integration branch: keep the setting on the default branch too, or review in a linked worktree while the main checkout is on the integration branch.

## Capabilities

### New Capabilities

### Modified Capabilities
- `review-rules`: The base setting is confirmed outside the change (added); An unindexed config without a main checkout (added); An unreadable config outside the change (added); The base of an unindexed config (a `core.bare` flag over a real checkout)

## Impact

`solo_sdd/review_rules.py`, `tests/test_integration_run.py`, `tests/stands/review-folder-rules.py`, `docs/cli.md`

## Out of Scope

- A repository with no `origin/HEAD` whose change is made in the main checkout itself: no second source exists, so its own value, indexed or not, counts as now.
- An unindexed config in the only checkout when the tip of `origin/HEAD` has no config: a project that keeps the config out of git has no copy to compare with, and a refusal would stop every review there.
- Refs, the `index` or the main checkout's config rewritten by hand from the worktree (`git update-ref refs/remotes/origin/HEAD`): that is an edit of the shared repository, not of the change.
- A linked worktree of a real bare repository, of a submodule or of a separate git folder, without `origin/HEAD`: as before.
- `base_ref` of `solo_sdd/integration_run.py`, which picks files for `solo-sdd check --changed` and gives no rules.
- Which base the reviewer's fallback of `spec-next` step 7a takes its root rules from after a refusal: a rule of the skill, not of the command.
- `fix-merge-keeps-line-branches`, the third finding.

## Depends On

none

## Source

"Fix the three holes" (2026-12-24, translated from Russian), answering the report line "a change can swap the base branch and be reviewed by its own rules; the same is possible through the shared git setting `core.bare`; merging `dev` into main deletes the branch `dev` on the server" (translated)
