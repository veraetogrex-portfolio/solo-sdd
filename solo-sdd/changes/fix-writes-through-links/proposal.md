# Proposal

## Why

Read in the code on 2026-12-25 at 430a8ad; the write itself was shown on a temporary folder.

A cloned repository or a merged pull request can hold symlinks, and three commands write through them outside the project. `solo-sdd archive` opens the fixed name `<spec>.tmp` for writing (`solo_sdd/process_cli.py:302`), so a committed `solo-sdd/specs/<cap>/spec.md.tmp` that links elsewhere has its target cut and filled with the spec text. `solo-sdd init` writes `AGENTS.md` and `solo-sdd/rules-block` with a plain `open` (`solo_sdd/init.py:124`), and `solo-sdd ignore --write` writes `.gitignore` so (`solo_sdd/cli.py:207`). Expected: no file outside the project changes. `solo-sdd/config` has such a refusal already (`solo_sdd/settings.py:552`). Security, medium: the author of the repository picks the file, the person who runs the command loses it.

## What Changes

- `archive` writes through a new file of its own and refuses a spec that is a link or lies under one.
- `init`, `new`, `config set` and `unset`, the settings screen, `integrations enable` and `disable`, `ignore --write`, `migrate-agents --write` and the result line of `check` refuse a file whose real place is outside the project or in its `.git` folder; a link inside the project, such as `CLAUDE.md` to `AGENTS.md`, and a project reached through a link keep working; `docs/cli.md` says so.

## Capabilities

### New Capabilities

### Modified Capabilities
- `process-cli`: Archive writes through no link (new requirement)
- `project-setup`: Project files stay in the project (new requirement)

## Impact

`solo_sdd/process_cli.py`, `solo_sdd/init.py`, `solo_sdd/cli.py`, `solo_sdd/settings.py`, `solo_sdd/integration_run.py`, `docs/cli.md`, `tests/test_process_cli.py`, `tests/test_init.py`, `tests/test_cli.py`, `tests/test_integration_points.py`, `tests/test_settings_ui.py`, `tests/stands/writes-through-links.py`

## Out of Scope

- Links the transfer into the main folder meets: `fix-owner-gate-blind-spots`.
- Links of the home folder the layout of skills writes to.
- The other findings of the same audit: the neighbouring changes of this plan take the P1 ones, the P2 and P3 ones wait for a next batch.

## Depends On

none

## Source

"Yes, all 21" (2026-12-25, translated from Russian), answering the agent's question "Shall we fix the important findings of the audit?" about the 21 P1 findings of the audit of 2026-12-25 at commit 430a8ad
