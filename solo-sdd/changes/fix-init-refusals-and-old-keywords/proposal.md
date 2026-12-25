# Proposal

## Why

Reproduced on 2026-12-25 at 430a8ad and again at 6fbc3bd, after fix-writes-through-links and fix-import-links-and-context; the places below are those of 6fbc3bd.

1. With a branch `change/a` and an open change `a`, `solo-sdd config set delivery.branch-prefix feat/` exits 1, while `solo-sdd init --yes --set delivery.branch-prefix=feat/` writes it, exit 0, and the dispatcher no longer finds the branch. `init --yes --set git.ignore=notes/` writes the value and only then says that it hides a spec folder and "nothing written". Expected: the refusals of `config set`, before any file. Cause: `solo_sdd/settings.py:770` asks `prefix_refusal` and `tree_refusal`, `solo_sdd/init.py:275` builds the new text and `solo_sdd/init.py:280` asks only `link_refusal` before the first write.
2. A project with pre-English items in `AGENTS.md` (mode `pr`, limit 4): `solo-sdd config get delivery.mode` prints `local`, `source: default`, and nothing names the migration, so `ship` and `spec-dispatch` work by the defaults. Expected: the line with `solo-sdd migrate-agents`, as the plan, the worktree script, the merge script and `doctor` print it. Cause: the readers of `AGENTS.md` in `solo_sdd/settings.py:344` and `solo_sdd/settings.py:377` do not look for old keywords.

## What Changes

- `init` and `init --reconfigure` refuse the values `config set` refuses, before any file is written: `config set`, `config unset`, the settings screen and `init` ask one function of `solo_sdd/settings.py`, next to its `link_refusal`; a `solo-sdd/changes` it cannot list is a refusal, not a traceback.
- `init --reconfigure --set <key>=` writes the empty value, which it dropped without a word: the value judged is the one named.
- `solo-sdd config` names old keywords of `AGENTS.md` and the migration command on stderr, once per run, whichever of its commands runs.
- `docs/stop-conditions.md` gets the row of the refusal, `docs/cli.md` and `docs/settings.md` name both.

## Capabilities

### New Capabilities

### Modified Capabilities
- `project-setup`: Questions and flags
- `repo-language`: Old keywords are named, not ignored silently

## Impact

`solo_sdd/init.py`, `solo_sdd/settings.py`, `solo_sdd/settings_ui.py`, `tests/test_init.py`, `tests/test_settings.py`, `tests/test_settings_ui.py`, `tests/test_readme.py`, `tests/stands/init-refusals.py`, `docs/cli.md`, `docs/settings.md`, `docs/stop-conditions.md`

## Out of Scope

- The prompt text of `init --reconfigure` for keys without a fixed list.
- A very long number in `config set`.
- The other findings of the same audit: the neighbouring changes of this plan, among them fix-writes-through-links, fix-import-links-and-context, fix-integration-descriptions, fix-property-test-budgets and fix-release-and-package-contract, take the P1 ones, the P2 and P3 ones wait for a next batch.

## Depends On

fix-writes-through-links

## Source

"Yes, all 21" (2026-12-25, translated from Russian), answering the agent's question "Shall we fix the important findings of the audit?" about the 21 P1 findings of the audit of 2026-12-25 at commit 430a8ad
