# Proposal

## Why

Reproduced on 38d53aac (2026-12-27): `solo-sdd config set git.ignore '[[:upper:]]GENTS.md'` exits 0, and with that line in `.gitignore` git hides `AGENTS.md`. Expected: the refusal of "Process paths stay tracked". The same for `[[:alpha:]]GENTS.md`, `[![:digit:]]GENTS.md`, `[a-c[:upper:]]GENTS.md`, `AGENTS.m[[:alpha:]]` and `solo[[:punct:]]sdd`.

The cause: `solo_sdd/settings.py:160` (its copy: `global/sdd_pr.py:264`) ends a `[...]` class at the first `]`, which in `[[:upper:]]` closes the name `[:upper:]`, so the second `]` counts as a letter of the file name; and `ignore_hides` splits the item at every `/`, one inside a class too, so `solo[/-]sdd` and `[[:upper:]/]GENTS.md` pass, which git takes for one name.

## What Changes

- A `[...]` of a `git.ignore` item ends where git ends it, with the names `[:…:]` inside, and a `/` inside it does not split the item.
- A `[` that no `]` closes matches nothing, so `*[` is accepted.

## Capabilities

### New Capabilities

### Modified Capabilities
- `settings`: ADDED Named classes in the ignore list.

## Impact

`solo_sdd/settings.py`, `global/sdd_pr.py`, `global/sdd_worktree.py`, `global/sdd_dispatch_plan.py`, `global/work_hooks.py`, `tests/test_settings.py`, `tests/stands/settings-gitignore.py`, `docs/settings.md`

## Out of Scope

- Which characters a class holds: any one character, a superset of git's match, stays.
- `solo-sdd ignore`: it asks git itself.
- The other leftovers of this plan: fix-owner-gate-config-link, fix-transfer-merged-settings, fix-land-pull-and-title, fix-init-late-refusals, fix-archive-gate-launched-review, fix-heredoc-marker-time, fix-planner-closed-on-remote, fix-step-file-references.

## Depends On

none

## Source

The user on 2026-12-27, asked whether to release 0.4.2, chose the button "leftovers first" (translated from Russian). The leftover as the report listed it (translated): "a pattern such as [[:upper:]] in git.ignore can hide AGENTS.md unnoticed"
