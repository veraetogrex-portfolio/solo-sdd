# Proposal

## Why

Reproduced on 2026-12-25 at 430a8ad. A change whose only delta holds its requirement inside an HTML comment and has no `Specs: none`: `solo-sdd validate c1` prints `0 errors`, `solo-sdd archive c1 --yes` archives it, and the main spec has no such requirement. Expected: `validate` refuses it, as it refuses an empty delta. Cause: `has_delta` in `solo_sdd/process_format.py:287` and `check_spec` in `solo_sdd/process_format.py:210` read the lines with comments, while `archive` reads the delta with its comments blanked (`solo_sdd/process_cli.py:32`): the two readers see different documents. The main spec has the same split inside `archive`: `split_main` in `solo_sdd/process_cli.py:55` reads it with comments, so a delta that modifies a requirement standing in a comment of the main spec is applied into the comment and drops its closing sign.

## What Changes

- `validate`, `archive` and `list --specs` read a delta and a main spec with one reader: a commented requirement, scenario or step is none.
- `archive` keeps the comments of a main spec and refuses to write a spec in which a comment or a code block hides or uncovers a requirement; `validate` reports the same refusal.

## Capabilities

### New Capabilities

### Modified Capabilities
- `process-format`: New capability purpose, Comments in a spec (new requirement)
- `process-cli`: Archive keeps main spec comments (new requirement)

## Impact

`solo_sdd/process_format.py`, `solo_sdd/process_cli.py`, `global/sdd_dispatch.py`, `tests/test_process_format.py`, `tests/test_process_cli.py`, `tests/stands/commented-delta.py`

## Out of Scope

- Comments in `proposal.md`, `tasks.md` and `verification.md`: they are blanked already.
- The other findings of the same audit: the neighbouring changes of this plan take the P1 ones (`fix-cwd-modules`, `fix-eval-copy-archive`, `fix-import-links-and-context`, `fix-init-refusals-and-old-keywords`, `fix-integration-descriptions`, `fix-integration-skill-rows`, `fix-override-write-forms`, `fix-owner-gate-blind-spots`, `fix-property-test-budgets`, `fix-release-and-package-contract`, `fix-stop-list-and-hidden-check`, `fix-writes-through-links`), the P2 and P3 ones wait for a next batch.

## Depends On

none

## Source

"Yes, all 21" (2026-12-25, translated from Russian), answering the agent's question "Shall we fix the important findings of the audit?" about the 21 P1 findings of the audit of 2026-12-25 at commit 430a8ad
