# Proposal

## Why

Reproduced on 2026-12-25 at 430a8ad. A change whose only delta holds its requirement inside an HTML comment and has no `Specs: none`: `solo-sdd validate c1` prints `0 errors`, `solo-sdd archive c1 --yes` archives it, and the main spec has no such requirement. Expected: `validate` refuses it, as it refuses an empty delta. Cause: `has_delta` in `solo_sdd/process_format.py:287` and `check_spec` in `solo_sdd/process_format.py:210` read the lines with comments, while `archive` reads the delta with its comments blanked (`solo_sdd/process_cli.py:32`): the two readers see different documents.

## What Changes

- `validate` reads a delta and a main spec as `archive` does: a commented requirement, scenario or step is none.

## Capabilities

### New Capabilities

### Modified Capabilities
- `process-format`: New capability purpose, Comments in a spec (new requirement)

## Impact

`solo_sdd/process_format.py`, `tests/test_process_format.py`

## Out of Scope

- Comments in `proposal.md`, `tasks.md` and `verification.md`: they are blanked already.
- The other findings of the same audit: the neighbouring changes of this plan take the P1 ones, the P2 and P3 ones wait for a next batch.

## Depends On

none

## Source

"Yes, all 21" (2026-12-25, translated from Russian), answering the agent's question "Shall we fix the important findings of the audit?" about the 21 P1 findings of the audit of 2026-12-25 at commit 430a8ad
