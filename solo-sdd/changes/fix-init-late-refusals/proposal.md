# Proposal

## Why

Reproduced on 38d53aac (2026-12-27, `solo-sdd init --yes` in temporary repositories). When `AGENTS.md` is a folder or not UTF-8, `solo-sdd/rules-block` a link to a missing file, `solo-sdd/config` a link to `rules-block`, or `.gitignore` a folder or not UTF-8, `init` creates `solo-sdd/` and `docs/`, writes the settings, then prints the reason and exits 1: the project is laid out by half, and for `.gitignore` the last line says "nothing written" after seven files. With `solo-sdd/config` a link to `../.gitignore` it exits 0 and one file holds both. Expected: the refusal before the first write, as "A path blocked by a file" does.

The cause: `solo_sdd/init.py:347` plans the writes with `rules_state`, whose "unreadable" answer is not read there, and `:382` (`cli.ignore`) reads `.gitignore` only after the tree is written; `layout_clash` (`:150`) looks only at links whose target is missing.

## What Changes

- `init` reads every file it will change before it writes the first one, and names the first it cannot read.
- `init` refuses two of its own files that are one file through a link, save `AGENTS.md` and `CLAUDE.md`.

## Capabilities

### New Capabilities

### Modified Capabilities
- `project-setup`: ADDED Unreadable files refused before the first write, Two files of init in one; MODIFIED A link to a new file or folder is written through.
- `project-init`: MODIFIED Built-in worktree folder ignored.
- `settings`: MODIFIED Settings file writes.

## Impact

`solo_sdd/init.py`, `solo_sdd/cli.py`, `tests/test_init.py`, `tests/stands/init-refusals.py`, `docs/cli.md`

## Out of Scope

- `integrations enable` and `disable`: they write no tree.
- A folder in place of `docs/waiting.md` or another file `init` only creates: it is there, so `init` leaves it.
- The class names of `git.ignore`: fix-ignore-class-names.
- The other leftovers of this plan: fix-owner-gate-config-link, fix-transfer-merged-settings, fix-land-pull-and-title, fix-archive-gate-launched-review, fix-heredoc-marker-time, fix-planner-closed-on-remote, fix-step-file-references.

## Depends On

none

## Source

The user on 2026-12-27, asked whether to release 0.4.2, chose the button "leftovers first" (translated from Russian). The leftover as the report listed it (translated): "init notices some problems only after it created the folders: AGENTS.md is a folder or not UTF-8, config is a link"
