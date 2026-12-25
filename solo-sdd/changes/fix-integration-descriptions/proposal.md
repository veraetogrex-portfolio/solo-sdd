# Proposal

## Why

Reproduced on 2026-12-25 at 430a8ad in temporary projects.

1. An enabled integration with a `rules.md` gets a broken description. `solo-sdd init --yes` and `integrations enable <other>` exit 0, its section is gone from `AGENTS.md`, and nothing names it. Expected: a refusal that names the file. Cause: `rules_sections` in `solo_sdd/integrations.py:259` drops an entry with an error.
2. `timeout: ` with 5,001 digits: `integrations list` and `check` end in a traceback, `ValueError` on Python 3.11 and newer, `OverflowError` before, and the rows of the other integrations are lost. Expected: a refusal naming the line. Cause: `solo_sdd/integrations.py:65` has no upper bound.
3. `git mv r.py r.txt` with a check of `applies: *.py`: the check does not run. Expected: it runs, as for a deleted file. Cause: `changed_files` in `solo_sdd/integration_run.py:144` asks `git diff` with rename detection, which names only the new path; the hook has a copy of the block.
4. `integrations: antislop` in `solo-sdd/config`: `integrations list` exits 0, and every session starts with `integration errors: antislop: … no folder`. Expected: no such line. Cause: `global/work_hooks.py:965` looks in the project and the owner's folders only, not at the bundled integrations.

## What Changes

- A broken description of an enabled integration refuses the rewrite of the rules block and is named; the block stays.
- A `timeout` or an `output` above 999,999,999 is refused like any wrong value.
- A renamed file counts by both names, in `check --changed` and in the `stop` hook.
- A bundled integration listed by name gives no error line at the session start.

## Capabilities

### New Capabilities

### Modified Capabilities
- `integrations`: Broken description refused, Field defaults
- `integration-rules`: Rules of a broken integration stay (new requirement), Integration rules in the project block
- `integration-run`: Both names of a renamed file (new requirement)
- `integration-doctor`: Integration errors in the session context

## Impact

`solo_sdd/integrations.py`, `solo_sdd/integration_run.py`, `global/work_hooks.py`, `tests/test_integrations.py`, `tests/test_integration_rules.py`, `tests/test_integration_run.py`, `tests/test_work_hooks.py`, `tests/stands/integration-rules.py`, `tests/stands/integration-run.py`, `tests/stands/integration-doctor.py`, `docs/integrations.md`

## Out of Scope

- The reuse of a record after the owner's script or a missing tool changed, `config set integrations`, the length of an error in the session context (P2 of the same audit).
- The other findings of the same audit: the neighbouring changes of this plan take the P1 ones, the P2 and P3 ones wait for a next batch.

## Depends On

none

## Source

"Yes, all 21" (2026-12-25, translated from Russian), answering the agent's question "Shall we fix the important findings of the audit?" about the 21 P1 findings of the audit of 2026-12-25 at commit 430a8ad
