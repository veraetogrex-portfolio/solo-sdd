# Proposal

## Why

`solo_sdd/settings.py` `write_file` reports a write that the named file never gets.

Reproduced on main 9240856 (2026-12-26): in a project with the links `a -> nowhere` and `c -> a/../b`, `write_file(project, "c", "new\n")` returns without an error, `b` is created, and `c` stays unreadable. Expected: a refusal, nothing written. It stays inside the project. The property test `test_project_files_stay_in_the_project_property` of `tests/test_init.py` meets it at random, so CI can turn red on any change.

The cause is `link_out` (`solo_sdd/settings.py:606-611`): `os.path.realpath` drops `a/..` as text when `a` does not exist, while the system refuses to walk through it; only the error `ELOOP` of `os.stat` is a refusal.

## What Changes

- `link_out` refuses a link whose target passes through a missing part or through a file, also when dropping `..` as text gives a path that could be written: the answer names the link and its text, nothing is written.
- Any other link to a file or a folder that does not exist yet, its own folder existing, is written through as before.

## Capabilities

### New Capabilities

### Modified Capabilities
- `project-setup`: ADDED A link through a missing folder is refused; ADDED A link to a new file or folder is written through.

## Impact

- `solo_sdd/settings.py`
- `tests/test_init.py`
- `tests/stands/link-through-missing.py`

## Out of Scope

- The links `archive` meets: it refuses every link of its paths by its own check (Archive writes through no link).
- `init --yes` with `AGENTS.md` a link to a new file stops with `cannot read AGENTS.md`, as before.
- `new` with `solo-sdd/changes` a link to a missing folder: its `mkdir` fails as before.
- The open neighbours `fix-owner-gate-agents-settings` (other lines of `solo_sdd/settings.py`) and `fix-layout-backups-and-source`.
- The race between the check and the write.
- Links in the source tree of `import openspec` (fixed by `fix-import-links-and-context`).

## Depends On

none

## Source

The owner, 2026-12-26 (translated from Russian): "Yes, take it", about the batch of the P2 and P3 findings of the audit of 2026-12-25 and the findings of the runs of 2026-12-25 and 2026-12-26. The finding: an example the suite run of `fix-owner-gate-path-forms` found; the same input fails on the code before that change.
