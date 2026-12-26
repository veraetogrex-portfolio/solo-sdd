# Proposal

## Why

An unclosed code fence hides the rest of a spec from the check, and the import counts a change that has no text.

Read on main 9240856 (2026-12-26): `fence_mask` of `solo_sdd/process_format.py` marks every line after an opening fence without a closing one as code, so a following `## MODIFIED Requirements` with its requirements is no section. A run of `solo-sdd validate` on a delta with the fence before its scenario printed `no scenario: A` and nothing about the fence or the hidden section; with the fence after the scenario nothing is left to refuse, and `archive` exits 0: the fence and the whole hidden section go into the main spec as text of the first requirement, the modification is not applied.

Reproduced: `solo-sdd import openspec` on a change folder that holds only `.openspec.yaml` prints `0 specs, 1 open changes`.

The cause: `solo_sdd/process_format.py:113-127` (line 123 masks every later line) and `solo_sdd/import_openspec.py:247` (every folder but `archive` is counted): a text the reader could not take apart is passed on as if it were read.

## What Changes

- `validate` and `archive` refuse a main spec, a delta or another artifact with an unclosed code fence and name the file and the line of the fence.
- `import openspec` neither copies nor counts an open or archived change folder without a Markdown file, and names it as left out; its `CLAIM` or `WAITING` stays in `openspec/`.

## Capabilities

### New Capabilities

### Modified Capabilities
- `process-format`: ADDED An unclosed code fence is refused.
- `foreign-import`: MODIFIED Import plan and write.

## Impact

- `solo_sdd/process_format.py`
- `global/sdd_dispatch.py`
- `solo_sdd/import_openspec.py`
- `tests/test_process_format.py`
- `tests/test_import_openspec.py`
- `tests/test_cli.py`
- `tests/test_process_cli.py`
- `tests/stands/open-fence.py`

## Out of Scope

- Other CommonMark rules (a fence inside a list or a quote; a line that starts with a one-line span of three backticks, or an indented code line of them, opens a fence as today).
- The other findings of the batch: the neighbouring `fix-*` changes, such as `fix-link-through-dangling-link` (links).
- The speed of the comment pattern: measured linear on 4,000 backticks.

## Depends On

none

## Source

The owner, 2026-12-26 (translated from Russian): "Yes, take it", about the batch of the P2 and P3 findings of the audit of 2026-12-25 and the findings of the runs of 2026-12-25 and 2026-12-26. The finding: P3 "import counts a .openspec.yaml-only change"; the run of 2026-12-25: an unclosed fence in a delta hides a following `##` section.
