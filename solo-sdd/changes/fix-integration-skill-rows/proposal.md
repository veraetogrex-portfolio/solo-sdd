# Proposal

## Why

Found by the audit of 2026-12-25 at 430a8ad. The owner deletes the folder of an integration that had laid out a skill. `~/.codex/skills/own-skill` stays, `solo-sdd status` has no row for it, and `doctor` says `ok layout`; a copy edited in place, which `update` keeps as `drift`, has no row either. Expected: a row for every laid-out copy. Cause: `status` in `solo_sdd/layout.py:421` and `_layout` in `solo_sdd/doctor.py:38` list only the copies the present sources lay out; the recorded ones are known to `orphans` in `solo_sdd/layout.py:326`, which only `push` and `uninstall` ask.

## What Changes

- `status` shows a recorded integration skill copy whose source is gone or closed, and `doctor` counts it.

## Capabilities

### New Capabilities

### Modified Capabilities
- `integration-skills`: Integration skill status rows

## Impact

`solo_sdd/layout.py`, `solo_sdd/doctor.py`, `tests/test_integration_skills.py`, `tests/stands/integration-skills.py`, `docs/integrations.md`

## Out of Scope

- The removal itself: `push` does it already.
- A copy of an agent dropped from the choice while its source is still there: no row, as for a solo-sdd skill.
- The other findings of the same audit: the neighbouring changes of this plan (`fix-import-links-and-context`, `fix-init-refusals-and-old-keywords`, `fix-integration-descriptions`, `fix-override-write-forms`, `fix-owner-gate-blind-spots`, `fix-property-test-budgets`, `fix-release-and-package-contract`, `fix-stop-list-and-hidden-check`) take the P1 ones, the P2 and P3 ones wait for a next batch.

## Depends On

none

## Source

"Yes, all 21" (2026-12-25, translated from Russian), answering the agent's question "Shall we fix the important findings of the audit?" about the 21 P1 findings of the audit of 2026-12-25 at commit 430a8ad
