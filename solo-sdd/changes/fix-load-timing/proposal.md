# Proposal

## Why

Time bounds in the tests fail when other sessions load the machine, on main too, so every change of a `/spec-dispatch` run on 2026-12-19 came back `not_ready` with only these failures and had to be merged on a green CI by an owner decision.

Reproduction (2026-12-19, this Mac, load average 10-22 from parallel agent sessions, `/usr/bin/python3 tests/run.py --jobs 5 --tier slow` on main f27636e and on every change branch of the run) → expected `failed: 0` → got `failed: 1`, only in `tests/test_work_hooks.py`:

- `HistoryGuard.test_forced_push_refused_broken_input_in_an_assignment`: `assert time.monotonic() - t < 10` took 10.2-17.2 s;
- `HistoryGuard.test_forced_push_refused_broken_input`: the same bound, 12.4-13.7 s;
- `SecretFiles.test_environment_dumps_refused_hostile_input`: `assert time.monotonic() - t < 1` over 1 s;
- `SkillShellGuard.test_unreadable_skill_shell_input_refused_hostile_text`: `self.assertLess(time.monotonic() - t, 8)` took 9.9-11.3 s.

The same wall-clock work bounds stand in `SecretFiles.test_secret_file_reads_in_bash_a_long_token_answered_in_time` (2 s, and 8 s for the hook run as a child), `SecretFiles.test_environment_dumps_refused_a_wrapper_option_with_a_value` (1 s), the two `ArchiveRunners` tests of broken and deep strings (1 s) and `SecretChecksFailClosed.test_unreadable_guard_input_refused_hostile_command_text` (5 s).

The same runs in the `fast` tier named other tests over its 2 s limit (`IntegrationOutputIsData.test_integration_output_is_data_a_broken_record_is_not_taken` 2.2-2.3 s, and 8 files of `test_cli`, `test_settings_ui`, `test_sync`, `test_init` and others under 5 parallel jobs); alone on a quiet machine they take 1.6-1.9 s.

Cause: these bounds guard against super-linear work (a backtracking parse, a quadratic scan), but they read the wall clock (`time.monotonic()` in the tests above, `tests/test_work_hooks.py:347`, `:443`, `:2124`, `:2184`, `:2313`, `:2319`, `:2422`, `:2433`, `:2438`, `:2459`, `:2728`, `:2744`), and the fast-tier check of `tests/run.py:272` compares each test's wall seconds (`FAST_LIMIT = 2.0`, `tests/run.py:29`; the timer `timed` in the `BOOT` text of `tests/run.py` takes `time.monotonic()`). Wall time grows with the load of every other process on the machine, while the work the bound guards does not.

Probe (2026-12-20, this Mac, 10 cores, `/usr/bin/python3`, CPU time as `time.process_time()` plus `resource.getrusage(RUSAGE_CHILDREN)` user and system): one in-process loop took CPU 1.09 s and wall 1.19 s on a quiet machine, and CPU 1.50 s and wall 9.76 s with 20 busy sibling processes; a child spinning 1 s counted CPU 0.97 s, a child sleeping 1 s counted CPU 0.02 s. CPU time is not fully load-free (about 40 % more under twofold oversubscription), so every bound keeps its value, which leaves that margin over the quiet-machine times.

## What Changes

- Every work bound in `tests/test_work_hooks.py` (the tests above) reads CPU time from one shared helper, `tests/cpu_clock.py`: `time.process_time()` plus the user and system seconds of `resource.getrusage(RUSAGE_CHILDREN)`, a delta across the run; the bound values stay.
- The main specs that state these bounds in seconds (history-guard Forced push refused, secret-guard Secret file reads in Bash and Unreadable guard input refused) say the bound is CPU time of the guard's work; the host's own 10-second hook timeout is wall time and outside them.
- The fast-tier check of `tests/run.py` fails an unmarked test over 2 s of CPU time (by the same helper, imported by the runner's timer) or 30 s of wall time (the probe's ×8.2 under twofold load on a 3.6 s test), so a sleeping test is still caught, and names it with both values; a timer row it cannot read fails the run. Fast-tier tests with over 1.2 s of CPU on a quiet run (a 40 % margin under the 2 s) are marked slow.

## Capabilities

### New Capabilities

### Modified Capabilities
- `test-tiers`: requirement Tiers in the runner measures the fast-tier limit in CPU time with a wall-time ceiling, fixes its line, gains the scenarios A sleeping unmarked test, A loaded machine and An unreadable timer row.
- `hooks-tests`: gains the requirement Work bounds in CPU time.
- `history-guard`: requirement Forced push refused states its broken-input bound as CPU time of the guard's work.
- `secret-guard`: requirements Secret file reads in Bash and Unreadable guard input refused state their bounds as CPU time of the guard's work.

## Impact

- `tests/run.py`
- `tests/test_work_hooks.py`
- `tests/cpu_clock.py`
- `tests/test_runner.py`
- `tests/marks.py`

## Out of Scope

- Bounds that test a timeout or a kill in wall time (`tests/test_integration_run.py` `R.GRACE`, the `accept` and `land-local` timeouts): a timeout is wall time by definition; they stay.
- The host's own hook timeout (Claude Code's 10 s): it stays wall time; the tests guard the work, not the host.
- The handback hook refusing `archived` on a red `TESTS`: unchanged; with these bounds fixed the suite is green under load.
- Lowering the load itself (fewer parallel jobs, `dispatch.limit`): another change if needed.
- Bounds on parallelism in wall time (`tests/test_runner.py`, jobs run side by side under 3.6 s): they measure wall time by definition and stay.

## Depends On

none

## Source

The owner, 2026-12-19, answering how to go on after the timing tests failed under load (translated from Russian): "CI decides in a PR ... Plus a separate change so that these tests do not depend on the load"; and 2026-12-20, answering "Make a change so the timing tests do not depend on the load?" (translated from Russian): "Yes, do it".
