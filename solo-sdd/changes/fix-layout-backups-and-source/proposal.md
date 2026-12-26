# Proposal

## Why

The layout copies private files open to every user of the computer, can run a foreign package, and forgets a copy it could not read.

Found by reading on main 9240856 (2026-12-26), to be reproduced by task 1.1:

- `backup` of `solo_sdd/layout.py` and `_bak` of `solo_sdd/hooks.py` create the copy with the default mode (0644 under the usual umask), also of a `settings.json` or an agent file with mode 0600.
- `sync.py` puts the folder two levels above the repository on `sys.path` next to its own, a remainder of an older place of the file: a `solo_sdd` or a `json.py` there is importable. The repository's folder is first, but both stand before the standard library, so a `json.py` above is imported.
- `remove_copies` of `solo_sdd/layout.py` skips a target for which `os.path.exists` is False, and that is also the answer for a copy in a folder it may not enter: the record is dropped, the copy stays and nothing names it.

The cause: `solo_sdd/layout.py:396`, `solo_sdd/hooks.py:227`, `sync.py:5` and `solo_sdd/layout.py:609-610`: each place takes the default (mode, path, `exists`) instead of the fact it needs.

## What Changes

- A backup gets the mode of its original at creation, never a wider one.
- `sync.py` imports only from its own folder.
- `remove_copies` and `retire` take a copy as gone only when the system says it does not exist; any other answer keeps the record and names the path.

## Capabilities

### New Capabilities

### Modified Capabilities
- `sync-layout`: ADDED Backup keeps the mode of its original, The wrapper imports only its own package, An unreachable copy is not a deleted one.
- `cli`: MODIFIED Uninstall restores.

## Impact

- `solo_sdd/layout.py`
- `solo_sdd/hooks.py`
- `sync.py`
- `tests/test_sync.py`

## Out of Scope

- The modes of backups made before this change.
- The mode of the deployed copies themselves.

## Depends On

none

## Source

The owner, 2026-12-26 (translated from Russian): "Yes, take it", about the batch of the P2 and P3 findings of the audit of 2026-12-25 and the findings of the runs of 2026-12-25 and 2026-12-26. The finding: P2 "backups 0644 (security low)", "sync.py:5 grandparent folder first"; the run of 2026-12-25: `remove_copies` takes a copy in a closed folder for a deleted one.
