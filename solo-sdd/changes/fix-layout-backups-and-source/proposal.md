# Proposal

## Why

The layout copies private files open to every user of the computer, can run a foreign package, and forgets a copy it could not read.

Reproduced on main 3fa7030 (2026-12-26) with a temporary home, umask 022:

- `backup` of `solo_sdd/layout.py` and `_bak` of `solo_sdd/hooks.py` create the copy with the default mode (0644 under the usual umask), also of a file with mode 0600: after `install --hooks` over a 0600 `settings.json` its `settings.json.bak-<time>` is `-rw-r--r--`; after `sync.py push --force` over a 0600 `SKILL.md` its backup is too.
- `sync.py` puts the folder two levels above the repository on `sys.path` next to its own, needed only by the copy a wheel holds (`solo_sdd/data/sync.py`), whose package lies there: next to a clone a `solo_sdd` or a `json.py` there is importable. The repository's folder is first, but both stand before the standard library, so a `json.py` above is imported: `sync.py status` ran the planted one and wrote its marker file.
- `remove_copies` of `solo_sdd/layout.py` skips a target for which `os.path.exists` is False, and that is also the answer for a copy in a folder it may not enter: the record is dropped, the copy stays and nothing names it: with `~/.claude/skills/ship` at mode 000 `uninstall` printed only `copies removed: 151`, exit 0. `retire` makes the same mistake with `os.path.lexists`, and `uninstall` drops the record of a retired copy without looking at it.

The cause: `solo_sdd/layout.py:396`, `solo_sdd/hooks.py:227`, `sync.py:5`, `solo_sdd/layout.py:458` and `solo_sdd/layout.py:609-610`: each place takes the default (mode, path, `exists`) instead of the fact it needs.

## What Changes

- A backup gets the mode of its original at creation, never a wider one, from one function of `solo_sdd/layout.py` both places call.
- `sync.py` of a clone imports only from its own folder; the copy inside a wheel imports the package it lies in, as before.
- `remove_copies` and `retire` take a copy as gone only when the system says it does not exist; any other answer keeps the record and names the path, exit 1. One function answers for both, and `uninstall` also goes through the recorded retired copies.
- `uninstall --purge` with such a copy keeps the data folder and the schema and prints `fail purge:` with the path.

## Capabilities

### New Capabilities

### Modified Capabilities
- `sync-layout`: ADDED Backup keeps the mode of its original, The wrapper imports only its own package, An unreachable copy is not a deleted one.
- `cli`: MODIFIED Uninstall restores, Purge keeps what solo-sdd did not write.

## Impact

- `solo_sdd/layout.py`
- `solo_sdd/hooks.py`
- `sync.py`
- `tests/test_sync.py`
- `tests/stands/layout-modes.py`
- `docs/cli.md`
- `AGENTS.md`
- `LESSONS.md`

## Out of Scope

- The modes of backups made before this change.
- The mode of the deployed copies themselves.
- The mode of the backup folders: other users can list file names there, not read a private file.
- A copy that is read but cannot be deleted: named with exit 1 as before.

## Depends On

none

## Source

The owner, 2026-12-26 (translated from Russian): "Yes, take it", about the batch of the P2 and P3 findings of the audit of 2026-12-25 and the findings of the runs of 2026-12-25 and 2026-12-26. The finding: P2 "backups 0644 (security low)", "sync.py:5 grandparent folder first"; the run of 2026-12-25: `remove_copies` takes a copy in a closed folder for a deleted one.
