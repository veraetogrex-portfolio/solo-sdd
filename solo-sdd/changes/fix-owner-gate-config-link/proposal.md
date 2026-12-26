# Proposal

## Why

Reproduced on 38d53aac (2026-12-27, real `land-local` in a temporary repository). In the main folder `solo-sdd/config` is a tracked link to `../docs/settings`. A change adds `worktree.prepare: sh x.sh` to `docs/settings`. Expected: code 8, waits for the owner, as for an edit of `solo-sdd/config`. Got: code 0, merged, and `worktree.prepare` of the main folder is `sh x.sh`, a command every later worktree setup runs.

The cause: `global/sdd_pr.py:1003` (`settings_hits`) names the settings file only by its own path; the way of a link is followed only for `AGENTS.md` (`agents_chain`, `global/sdd_pr.py:1074`).

## What Changes

- The owner check of `merge`, `land` and `land-local`, and the one right before the transfer, take every path the main folder's `solo-sdd/config` is read through for the settings file itself: any edit of it waits for the owner.

## Capabilities

### New Capabilities

### Modified Capabilities
- `pr-tool`: ADDED Settings file reached through a link.

## Impact

`global/sdd_pr.py`, `tests/test_sdd_pr.py`, `tests/stands/owner-gate-config-link.py`, `tests/affected.json`

## Out of Scope

- A link in place of `solo-sdd/config` the change itself brings: it edits `solo-sdd/config`, which already waits.
- Any change under a linked folder `solo-sdd` with a WORKTREE waits for the owner today (`carried_config`): it stays so, the safe side.
- `solo-sdd/project.md`: its old lines give only the mode and the language, no path and no command.
- The text merge of a carried `AGENTS.md`: fix-transfer-merged-settings.
- The other leftovers of this plan: fix-land-pull-and-title, fix-init-late-refusals, fix-ignore-class-names, fix-archive-gate-launched-review, fix-heredoc-marker-time, fix-planner-closed-on-remote, fix-step-file-references.

## Depends On

none

## Source

The user on 2026-12-27, asked whether to release 0.4.2, chose the button "leftovers first" (translated from Russian). The leftover as the report listed it (translated): "if solo-sdd/config in main is a link, an edit of the file it leads to goes past the owner check"
