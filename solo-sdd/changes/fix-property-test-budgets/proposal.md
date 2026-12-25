# Proposal

## Why

Two costs of the test suite, 2026-12-25 at 430a8ad.

1. Eight property tests start processes for every example with one fixed count: `tests/test_cli.py:1504`, `:2278` and `:2821`, `tests/test_init.py:489`, `tests/test_settings.py:883`, `tests/test_settings_ui.py:508`, `tests/test_skill_ablation.py:151` and `tests/test_sync.py:649`. The requirement Example budgets asks for two counts through `tests/marks.py`, so every `slow` run before a delivery pays the full ones. Cause: nothing in the suite looks at the counts; one of the tests started no process when the budgets came in.
2. On 2026-12-25 a check that ran drawn scripts in a shell left 15 `cat n` processes behind: each copied a file into itself, they held 13.9 GB of deleted files and the processor for over four hours. Cause: `subprocess.run(..., timeout=)` ends the shell only, not the processes it started; the property test Text in a command that is not plain in `tests/test_work_hooks.py` runs drawn scripts the same way.

## What Changes

- The eight tests take their counts from `tests/marks.py`, and a test fails when another one with a fixed count starts processes.
- A test that runs drawn or hostile scripts ends the whole process group, also at a timeout, and limits the size of a file they write.

## Capabilities

### New Capabilities

### Modified Capabilities
- `test-cost`: Budget form checked, Drawn scripts leave nothing behind (new requirements)

## Impact

`tests/marks.py`, `tests/test_shared_repo.py`, `tests/test_cli.py`, `tests/test_init.py`, `tests/test_settings.py`, `tests/test_settings_ui.py`, `tests/test_skill_ablation.py`, `tests/test_sync.py`, `tests/test_work_hooks.py`, `AGENTS.md`, `LESSONS.md`

## Out of Scope

- The stands that read texts moved to step files (P2 of the same audit).
- What the tests check: every assertion stays.
- The other findings of the same audit: the neighbouring changes of this plan take the P1 ones, the P2 and P3 ones wait for a next batch.

## Depends On

none

## Source

"Yes, all 21" (2026-12-25, translated from Russian), answering the agent's question "Shall we fix the important findings of the audit?" about the 21 P1 findings of the audit of 2026-12-25 at commit 430a8ad
