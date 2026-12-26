# Proposal

## Why

`solo-sdd check --point <point>` prints a recorded result although what it depends on has changed.

Found by reading on main 9240856 (2026-12-26), to be reproduced by the tests of task 1.1:

- The key of a record is the tree, the file list and `digest(entry)` (`solo_sdd/integration_run.py`), and the digest holds only the fields of the description. An integration of the owner lies outside the project, so an edit of its script changes neither: the old PASS is printed as `reused`.
- `requires` with `missing: fail` gives `FAIL <name>: <tool> not found`, and that FAIL is recorded and reused after the tool is installed, while a SKIP for the same reason is not.

The cause: `solo_sdd/integration_run.py:348` (the digest of the fields), `:464` (the key) and `:472` (every FAIL is reused): the record is keyed by the description, not by the files that run, and a result about the machine is stored as one about the tree.

## What Changes

- The digest of an integration covers the content and the mode of the files of its folder.
- A folder over the limits, or holding what cannot be hashed or a link that leads out of it, gives no reuse.
- Whether the `requires` program is found is part of the key, so its removal is noticed as its installation is.
- A result given without running the command (a missing tool, a broken or a missing description) is not reused.

## Capabilities

### New Capabilities

### Modified Capabilities
- `integration-run`: ADDED Record keyed by the files that run, Folder that gives no reuse; MODIFIED Result recorded by tree, Record reuse.
- `integration-points`: MODIFIED Ship point (it names the Record reuse rule).

## Impact

- `solo_sdd/integration_run.py`
- `tests/test_integration_run.py`
- `tests/stands/integration-reuse.py`
- `docs/integrations.md`
- `skills/ship/SKILL.md`

## Out of Scope

- Files outside the integration's folder that its command reads by a path of its own (a link in the folder that leads out gives no reuse).
- The rules of enabling an integration (`fix-integration-list-checks`).

## Depends On

none

## Source

The owner, 2026-12-26 (translated from Russian): "Yes, take it", about the batch of the P2 and P3 findings of the audit of 2026-12-25 and the findings of the runs of 2026-12-25 and 2026-12-26. The finding: P2 "edited owner script not rerun", "`missing: fail` kept after install", "no tests for the above".
