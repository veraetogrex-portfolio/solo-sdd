# Proposal

## Why

`solo_sdd/settings.py` `write_file` reports a write that the named file never gets.

Reproduced on main 9240856 (2026-12-26): in a project with the links `a -> nowhere` and `c -> a/../b`, `write_file(project, "c", "new\n")` returns without an error, `b` is created, and `c` stays unreadable. Expected: a refusal, nothing written. It stays inside the project. The property test `test_project_files_stay_in_the_project_property` of `tests/test_init.py` meets it at random, so CI can turn red on any change.

The cause is `link_out` (`solo_sdd/settings.py:579-583`): `os.path.realpath` drops `a/..` as text when `a` does not exist, while the system refuses to walk through it; only the error `ELOOP` of `os.stat` is a refusal.

## What Changes

- `link_out` refuses a link whose target the system cannot walk to although its resolved path names a file or an existing folder's entry: the answer names the link, nothing is written.
- A link to a file that does not exist yet in an existing folder is written through as before.

## Capabilities

### New Capabilities

### Modified Capabilities
- `settings`: ADDED A link through a missing folder is refused.

## Impact

- `solo_sdd/settings.py`
- `tests/test_init.py`

## Out of Scope

- The race between the check and the write.
- Links in the source tree of `import openspec` (fixed by `fix-import-links-and-context`).

## Depends On

none

## Source

The owner, 2026-12-26 (translated from Russian): "Yes, take it", about the batch of the P2 and P3 findings of the audit of 2026-12-25 and the findings of the runs of 2026-12-25 and 2026-12-26. The finding: an example the suite run of `fix-owner-gate-path-forms` found; the same input fails on the code before that change.
