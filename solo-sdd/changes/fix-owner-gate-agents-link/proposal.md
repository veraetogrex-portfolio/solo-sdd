# Proposal

## Why

A change can still give the project a setting from `AGENTS.md` (a `Prepare:` command, copied paths, the merge method) without the owner in three ways. Found by the review of `fix-owner-gate-agents-settings` and read in the code of main 866ff28 (2026-12-26):

- The main `AGENTS.md` is a link to `docs/rules.md`, and the change edits `docs/rules.md`: the diff names no `AGENTS.md`, so `owner_paths` (`global/sdd_pr.py:1172`) never compares the settings, though every reader follows the link.
- The main `AGENTS.md` gives no setting, and the change adds `agents.md` with `Prepare:`: `agents_twins` (`global/sdd_pr.py:1038`) gives no hit without a setting in the main file; on a disk that ignores case the added file is the one the readers open.
- `land-local` merges a branch cut before main moved: the text merge can give an `AGENTS.md` that neither side has, such as an item of one side under a heading of the other. The gate compares only the two sides (`global/sdd_dispatch.py:375`), and the check after the merge reads the merged file as the main one. A PR has no such gap: `merge` refuses a head behind the base branch, so the head is the merge result.

## What Changes

- The owner check compares the settings of the file the main `AGENTS.md` leads to when the change names that file.
- `agents.md` with an item that gives a setting waits for the owner, also when the main file gives none.
- `land-local` compares the merged `AGENTS.md` with the one before the merge, and takes the merge back when a setting differs.

## Capabilities

### New Capabilities

### Modified Capabilities
- `pr-tool`: MODIFIED Owner check of other path spellings; ADDED Settings under another name of AGENTS.md; ADDED Settings of a merged AGENTS.md

## Impact

- `global/sdd_pr.py`
- `global/sdd_dispatch.py`
- `tests/test_sdd_pr.py`
- `tests/test_sdd_dispatch.py`
- `tests/stands/owner-gate-agents-link.py`
- `docs/settings.md`

## Out of Scope

- The settings block of `global/sdd_pr.py`: `fix-config-broken-values`.
- The rebase and squash methods of `land-local` beyond the same comparison of the result.
- Links of `CLAUDE.md`: no setting is read from it.

## Depends On

none

## Source

The owner, 2026-12-26 (translated from Russian): "First the leftovers", choosing the list of leftovers of the report of 2026-12-26 over the release of 0.4.2. The item: who merges edits of `AGENTS.md`: the main file is a link and a change edits its target; a text merge gives a setting no side had; `agents.md` is added where the main file gives no setting.
