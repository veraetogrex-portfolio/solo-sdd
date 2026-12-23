# Proposal

## Why

On 2026-12-23 `sdd-pr.py merge` refused three PRs in a row (#60, #61, #62) of the private repository `veraetogrex-portfolio/kreator-soberis-bot` (GitHub Free, no CI workflows, `delivery.require-ci: off`), and the owner merged each by hand.

Reproduction, 2026-12-23, read-only: `gh api repos/veraetogrex-portfolio/kreator-soberis-bot/rules/branches/main` exits 1 with `gh: Upgrade to GitHub Pro or make this repository public to enable this feature. (HTTP 403)`; `gh api repos/veraetogrex-portfolio/kreator-soberis-bot/branches/main` answers `protection.enabled: false` with empty `required_status_checks`. `sdd-pr.py wait https://github.com/veraetogrex-portfolio/kreator-soberis-bot/pull/62` from the bot project folder prints `warning: branch rules not read, required checks not checked`, `CI: infra`, `no checks`, code 4, after 180 s.

Cause: `required_checks` in `global/sdd_pr.py` treats every failure of the rules request as "rules not read" (`None`). With rules unread, `wait` never gives `none` and `merge` refuses a PR without checks even under `require-ci: off`. Rulesets are not available for private repositories on GitHub Free, so for such a repository the answer is not a read failure but "no rulesets".

## What Changes

- `required_checks`: a rules request refused with HTTP 403 and the message "Upgrade to GitHub Pro or make this repository public" counts as no rulesets (an empty list); the classic protection of `branches/<branch>` is still read, and its required checks still count. Any other failure keeps `None`.
- Under `require-ci: off`, a PR without checks on such a repository gets `wait` `CI: none` (code 0) and `merge` merges it.

## Capabilities

### New Capabilities

### Modified Capabilities
- `pr-tool`: ADDED requirement Rulesets not in the plan (scenarios Rulesets not in the plan and Another 403 of the rules request).

## Impact

- `global/sdd_pr.py`
- `tests/test_sdd_pr.py`
- `AGENTS.md`, `LESSONS.md` (the refined lesson formats-read-like-their-program)

## Out of Scope

- The code scanning 403 (`SCAN_OFF`): it already counts as scanning off.
- Paging of the rules (more than 100 rules per branch).

## Depends On

none

## Source

The owner merged PRs #60, #61 and #62 of `veraetogrex-portfolio/kreator-soberis-bot` by hand on 2026-12-23 after `sdd-pr.py merge` refused them; the fix was asked from the owner's bot project session the same day: "a 403 whose message says rulesets need GitHub Pro/public repo is treated as no rulesets (empty set), while every other failure still returns None".
