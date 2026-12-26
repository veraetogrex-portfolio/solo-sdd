# Proposal

## Why

Reproduced on 38d53aac (2026-12-27, real `land-local`). Git ignores `AGENTS.md`. WORKTREE's copy drops the heading `## Notes`; the main copy meanwhile gets the line "- Prepare: `sh x.sh`" at the end of its `## Notes`, where it is plain text. Expected: code 8, as "Settings of a merged AGENTS.md" does for a tracked file. Got: code 0; the transfer merged the texts, the line now stands under `## Working copy`, and `worktree.prepare` of the main folder is `sh x.sh`, which neither side had.

The cause: `global/sdd_pr.py:1213` (`transfer_hits`) and `:1252` (`owner_paths`) compare WORKTREE's copy with the main one; the text `global/sdd_worktree.py:954` (`merge3` in `plan`) writes is compared by nobody.

## What Changes

- The owner checks compare the text the transfer would write into the main folder, not only WORKTREE's copy.

## Capabilities

### New Capabilities

### Modified Capabilities
- `pr-tool`: ADDED Settings of a merged carried AGENTS.md.

## Impact

`global/sdd_pr.py`, `global/sdd_worktree.py`, `global/sdd_dispatch.py`, `tests/test_sdd_pr.py`, `tests/test_sdd_worktree.py`, `tests/stands/transfer-merged-settings.py`, `tests/affected.json`

## Out of Scope

- The text merge of a tracked `AGENTS.md`: Settings of a merged AGENTS.md holds it.
- `refresh`: it writes into WORKTREE, whose copy the check then reads.
- The path of a linked settings file: fix-owner-gate-config-link.
- The other leftovers of this plan: fix-land-pull-and-title, fix-init-late-refusals, fix-ignore-class-names, fix-archive-gate-launched-review, fix-heredoc-marker-time, fix-planner-closed-on-remote, fix-step-file-references.

## Depends On

none

## Source

The user on 2026-12-27, asked whether to release 0.4.2, chose the button "leftovers first" (translated from Russian). The leftover as the report listed it (translated): "in a local merge, the text merge of an AGENTS.md outside git can give a setting neither version had"
