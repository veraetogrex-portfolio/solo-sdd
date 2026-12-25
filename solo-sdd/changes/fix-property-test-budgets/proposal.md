# Proposal

## Why

Two costs of the test suite, 2026-12-25; the lists below measured at eb0e3fc by a run of every property test with a counter of process starts.

1. Property tests start processes per example with one fixed count: `tests/test_cli.py` (`test_skill_shell_hook_by_version`, `test_uninstall_restores_property`, `test_process_paths_stay_tracked_property` and its mutant), `tests/test_init.py` (`test_repeat_and_reconfigure_property`), `tests/test_settings.py` (`test_prefix_change_guard_property` and its mutant), `tests/test_settings_ui.py` (`test_same_result_as_the_command` and its two mutants), `tests/test_skill_ablation.py` (`test_ablation_runner_budget_property`, `test_fixture_files_tracked_by_git_property`), `tests/test_sync.py` (`test_unknown_arguments_refused_property`), `tests/test_sdd_dispatch.py` (`test_status_comparison_cut_marker`), `tests/test_pre_push_guard.py` (`test_old_history_push_guard`) and `tests/test_runner.py` (`test_work_bounds_in_cpu_time_property`). The requirement Example budgets asks for two counts through `tests/marks.py`; these tests state one, so every `slow` run before a delivery pays the full one. Cause: `run_one` (`tests/run.py:236`) runs every property test and looks at its time only, never at its count; one of the tests started no process when the budgets came in.
2. On 2026-12-25 a check that ran drawn scripts in a shell left 15 `cat n` processes behind: each copied a file into itself, they held 13.9 GB of deleted files and the processor for over four hours. Cause: `subprocess.run(..., timeout=)` ends the shell only, not the processes it started; the property test Text in a command that is not plain runs drawn scripts the same way (`tests/test_work_hooks.py:2607`). Its 400 shells also take 2.4 to 4.1 s of CPU against the 2 s of the fast tier.

## What Changes

- The tests named above take their counts from `marks.examples`.
- `tests/run.py` fails a file whose property test with another count starts processes or creates repositories per example.
- A test that runs drawn or hostile scripts runs them through one helper, which ends the whole process group, also at a timeout, and limits what a process of theirs writes to one file; the property test of the guard uses it and moves to the `slow` tier.
- The lesson about how a stand runs what it tests names the process group and the file size limit.

## Capabilities

### New Capabilities

### Modified Capabilities
- `test-cost`: Budget form checked, Drawn scripts leave nothing behind (new requirements)

## Impact

`tests/marks.py`, `tests/run.py`, `tests/script_group.py`, `tests/affected.json`, `tests/test_runner.py`, `tests/test_shared_repo.py`, `tests/test_cli.py`, `tests/test_init.py`, `tests/test_settings.py`, `tests/test_settings_ui.py`, `tests/test_skill_ablation.py`, `tests/test_sync.py`, `tests/test_sdd_dispatch.py`, `tests/test_pre_push_guard.py`, `tests/test_work_hooks.py`, `tests/stands/property-budgets.py`, `AGENTS.md`, `LESSONS.md`

## Out of Scope

- The stands that read texts moved to step files (P2 of the same audit).
- What the tests check: every assertion stays.
- Shell commands a test or a stand takes from the repository's own files: they are neither drawn nor hostile. Command lines the product itself runs under its own timeout and process group (`test_status_comparison_cut_marker` through `sdd-dispatch.py accept`).
- The other findings of the same audit: the neighbouring change `fix-release-and-package-contract` and the ones archived before it take the P1 ones, the P2 and P3 ones wait for a next batch.

## Depends On

none

## Source

"Yes, all 21" (2026-12-25, translated from Russian), answering the agent's question "Shall we fix the important findings of the audit?" about the 21 P1 findings of the audit of 2026-12-25 at commit 430a8ad
