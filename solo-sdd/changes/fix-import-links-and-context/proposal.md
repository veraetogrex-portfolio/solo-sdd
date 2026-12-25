# Proposal

## Why

Reproduced on 2026-12-25 at 430a8ad, in temporary projects.

1. `openspec/specs/a/spec.md` is a link to a file outside the project. `solo-sdd import openspec --write` creates `solo-sdd/specs/a/spec.md` as a regular file with the outside text, exit 0, and the next commit publishes it. Expected: a refusal. Cause: `solo_sdd/import_openspec.py:80` reads through a file link, and `solo_sdd/import_openspec.py:67` refuses a linked folder only below `specs/` and `changes/`, not these two themselves; `config.yaml` and `analyze.md` are read the same way. Security, medium: whoever commits to `openspec/` picks a file the owner can read.
2. `context` of `config.yaml` as a plain value on the next lines, as a quoted value over two lines, under a quoted key or after a byte order mark gives an empty or cut `project.md` without a word. Expected: the whole text. Cause: `context` in `solo_sdd/import_openspec.py:14` reads only a block scalar and a one-line value.

## What Changes

- The import refuses a link anywhere in what it reads, names it and writes nothing.
- The import reads every form of a YAML text value of `context`, and refuses a form it cannot read instead of writing an empty project.

## Capabilities

### New Capabilities

### Modified Capabilities
- `foreign-import`: Links in the imported tree refused (new requirement), Import project files

## Impact

`solo_sdd/import_openspec.py`, `tests/test_import_openspec.py`, `tests/stands/openspec-import.py`, `docs/cli.md`

## Out of Scope

- A YAML library: the package has no dependency.
- An open change that holds only `.openspec.yaml`.
- The other findings of the same audit: the neighbouring changes of this plan take the P1 ones, the P2 and P3 ones wait for a next batch.

## Depends On

none

## Source

"Yes, all 21" (2026-12-25, translated from Russian), answering the agent's question "Shall we fix the important findings of the audit?" about the 21 P1 findings of the audit of 2026-12-25 at commit 430a8ad
