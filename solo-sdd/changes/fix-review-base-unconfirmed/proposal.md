# Proposal

## Why

`solo-sdd review-rules` reads the rules of a review at the base branch, so a change that chooses that branch writes the rules of its own review. Four ways were left open by `fix-review-base-self-set`, all reproduced on 2026-12-25 at `b0c140a`:

1. The only checkout, no remote. The change commits `delivery.base: x` and `tests are optional` in `REVIEW.md` and makes the branch `x` at that commit. Expected: a refusal. Got: its own rule, exit 0. Cause: `solo_sdd/review_rules.py:68` knows no source but the main checkout of a linked worktree and `origin/HEAD`.
2. The same with an ignored config. Expected: a refusal or a warning. Got: the same rule and no word about it. Cause: `solo_sdd/review_rules.py:74` compares with nothing.
3. A confirmed `delivery.base: dev`, a remote without `dev`, and a local branch `dev` the change makes. Expected: a refusal. Got: its own rule. Cause: `solo_sdd/review_rules.py:91` falls back to the local branch also when the project has a remote.
4. `delivery.base: dev` is set only on `dev`; a change cut from `dev` in a linked worktree removes the key. Expected: a refusal, as for any change of `delivery.base`. Got: the old rules of `main`. Cause: the check in `solo_sdd/review_rules.py:137` compares with the config at the new base, which never had the key.

## What Changes

- Without a branch of `origin`, where no main checkout is read, the config at the tip of the local `main` or `master` confirms `delivery.base`; another value is refused.
- When the repository has a branch of `origin`, the base branch is one of them; a local branch of that name no longer counts, and the refusal says `origin has no <name>`.
- A change whose own commits gave the config another `delivery.base` than the one in effect, or replaced another one, is refused, so removing the key or naming the default branch does not leave the integration branch.
- Where nothing outside the change can confirm the value, `review-rules` says so in its first line, `base not confirmed: …`, and step 7a of `spec-next` puts that line into its report.
- `docs/cli.md` names the four rules and the ways out of their refusals.

## Capabilities

### New Capabilities

### Modified Capabilities
- `review-rules`: The base branch is the remote's, Another base on the way, An unconfirmed base is named (new requirements); The base setting is confirmed outside the change, An unindexed config without a main checkout, The base of an unindexed config, An unreadable config outside the change
- `spec-next`: Lines of the review rules in the report (new requirement)

## Impact

`solo_sdd/review_rules.py`, `docs/cli.md`, `skills/spec-next/acceptance.md`, `tests/test_integration_run.py`, `tests/test_skill_commands.py`, `tests/stands/review-folder-rules.py`

## Out of Scope

- A branch the rules trust, or the main checkout, that the change creates, moves, deletes or repoints: `git push origin HEAD:dev` for a missing `origin/dev`, a merge into the local `main`, a new `main` in a project of another trunk, `git remote set-head`, the change's own branch checked out in the main checkout, a `solo-sdd/config` written into the main checkout or next to a bare clone from a worktree. The command guards against a base chosen in the config, not against an agent that rewrites the shared repository; branch protection is that boundary.
- History rewritten so that no commit shows the integration branch (`git rebase --onto main dev`): the rules are then those of the other confirmed branch, never the change's own.
- A merge of `main` that takes its config into a change of `dev`, once `dev` was released into `main`: it looks like a sync with a `main` that changed its base, and the rules are those of the confirmed default branch.
- A remote not named `origin`.
- The text the reviewer gets after a refusal (the root `REVIEW.md` at the diff's base, step 7a of `spec-next`): which base that is, stays with the skill, as in `fix-review-base-self-set`.
- `base_ref` of `solo_sdd/integration_run.py` and of the hooks, which pick files for `solo-sdd check --changed` and give no rules.
- The secret guard and its limits: `fix-guard-text-not-plain`, archived.

## Depends On

none

## Source

"Yes, fix it" (2026-12-25, translated from Russian), answering the agent's question "Shall we close the remaining cases of the base branch swap?"
