# Proposal

## Why

`sync.py push` says it succeeded when a file of an older version stays on the disk. Reproduced in the code of main 866ff28 (2026-12-26) and seen by the review of `fix-layout-backups-and-source`: a retired copy (`RETIRED` in `solo_sdd/layout.py`) that can be read but not deleted, for example in a folder without the write right, gives a `kept` line and exit 0, while `uninstall` gives exit 1 for the same copy.

The cause: `retire` (`solo_sdd/layout.py:489`) counts only a copy it could not read: `same is None` leaves out a failed `os.remove`. The line also says `not readable`, which is wrong: it was read.

## What Changes

- `sync.py push` and `solo-sdd install`, which runs the same layout, exit 1 when they cannot delete a retired copy, and the line says it is not deleted, with the reason.

## Capabilities

### New Capabilities

### Modified Capabilities
- `sync-layout`: ADDED A retired copy that cannot be deleted

## Impact

- `solo_sdd/layout.py`
- `tests/test_sync.py`
- `tests/stands/retired-delete.py`

## Out of Scope

- `remove_copies`, which already exits 1.
- A retired copy that was edited or that solo-sdd did not lay out: kept and named with exit 0, as now.

## Depends On

none

## Source

The owner, 2026-12-26 (translated from Russian): "First the leftovers", choosing the list of leftovers of the report of 2026-12-26 over the release of 0.4.2. The item: `sync.py push` reports success even when it could not delete an outdated copy.
