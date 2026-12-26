# Proposal

## Why

Three states of a project folder stop `init` halfway or break `new`. Reproduced on main 866ff28 (2026-12-26) in temporary repositories:

- `docs -> f`, where `f` is a file: `init` creates four paths of `solo-sdd/`, then prints `cannot create docs/waiting.md: File exists` and exits 1. A refusal must come before the first write.
- `AGENTS.md -> newfile`, where `newfile` does not exist: `init` prints `cannot read AGENTS.md: No such file or directory`, writes the rest and exits 1, though the requirement "A link to a new file or folder is written through" lets it write.
- `solo-sdd/changes -> nowhere` inside the project: `solo-sdd new add-x` ends in a traceback `FileExistsError`; the same requirement lets it write.

The causes: `run` in `solo_sdd/init.py:303-312` checks the planned paths for links that lead out, not for a parent that is a file; `rules_state` (`solo_sdd/init.py:150`) reads `AGENTS.md` when `lexists` says it is there, also for a link without a target; `new` (`solo_sdd/process_cli.py:288`) calls `mkdir(parents=True)`, which fails on a link without a target.

## What Changes

- `init` names a planned path whose folder is a file and creates nothing.
- `init` writes the rules block through an `AGENTS.md` link to a new file of the project, and refuses a link to a missing path it lays out itself.
- `new` creates the change through a `solo-sdd/changes` link to a new folder of the project, and refuses a path blocked by a file with one line.

## Capabilities

### New Capabilities

### Modified Capabilities
- `project-setup`: ADDED A path blocked by a file; ADDED Rules through a link to a new file; ADDED A link to a path init lays out
- `process-cli`: ADDED New change through a linked folder

## Impact

- `solo_sdd/init.py`
- `solo_sdd/settings.py`
- `solo_sdd/process_cli.py`
- `tests/test_init.py`
- `tests/test_process_cli.py`
- `tests/stands/blocked-paths.py`

## Out of Scope

- The leftovers of the same plan that touch neighbouring code: `fix-config-broken-values` and `fix-push-retired-delete`.
- The link rules of `settings.link_out` themselves: they stay as they are.
- `archive`, which writes through no link.

## Depends On

none

## Source

The owner, 2026-12-26 (translated from Russian): "First the leftovers", choosing the list of leftovers of the report of 2026-12-26 over the release of 0.4.2. The item: links: `init` stops when `docs` leads to a file or `AGENTS.md` to a file that does not exist; `new` fails when `solo-sdd/changes` is a dangling link.
