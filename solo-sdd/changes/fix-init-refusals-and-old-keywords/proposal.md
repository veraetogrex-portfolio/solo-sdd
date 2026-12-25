# Proposal

## Why

Reproduced on 2026-12-25 at 430a8ad.

1. With a branch `change/a` and an open change `a`, `solo-sdd config set delivery.branch-prefix feat/` exits 1, while `solo-sdd init --yes --set delivery.branch-prefix=feat/` writes it, exit 0, and the dispatcher no longer finds the branch. `init --yes --set git.ignore=notes/` writes the value and only then says that it hides a spec folder and "nothing written". Expected: the refusals of `config set`, before any file. Cause: `solo_sdd/settings.py:709` asks `prefix_refusal` and `tree_refusal`, `solo_sdd/init.py:85`, `solo_sdd/init.py:103` and `solo_sdd/init.py:294` ask neither.
2. A project with pre-English items in `AGENTS.md` (mode `pr`, limit 4): `solo-sdd config get delivery.mode` prints `local`, `source: default`, and nothing names the migration, so `ship` and `spec-dispatch` work by the defaults. Expected: the line with `solo-sdd migrate-agents`, as the plan, the worktree script, the merge script and `doctor` print it. Cause: the readers of `AGENTS.md` in `solo_sdd/settings.py:364` and `solo_sdd/settings.py:395` do not look for old keywords.

## What Changes

- `init` and `init --reconfigure` refuse the values `config set` refuses, before any file is written.
- `solo-sdd config get` and `config list` name old keywords of `AGENTS.md` and the migration command on stderr.

## Capabilities

### New Capabilities

### Modified Capabilities
- `project-setup`: Questions and flags
- `repo-language`: Old keywords are named, not ignored silently

## Impact

`solo_sdd/init.py`, `solo_sdd/settings.py`, `tests/test_init.py`, `tests/test_settings.py`, `docs/cli.md`

## Out of Scope

- The prompt text of `init --reconfigure` for keys without a fixed list.
- A very long number in `config set`.
- The other findings of the same audit: the neighbouring changes of this plan take the P1 ones, the P2 and P3 ones wait for a next batch.

## Depends On

fix-writes-through-links

## Source

"Yes, all 21" (2026-12-25, translated from Russian), answering the agent's question "Shall we fix the important findings of the audit?" about the 21 P1 findings of the audit of 2026-12-25 at commit 430a8ad
