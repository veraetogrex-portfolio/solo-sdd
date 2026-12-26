# Proposal

## Why

Some tests fail when the computer is busy, so a green change needs a second suite run of 10 to 40 minutes. Recorded on 2026-12-26:

- `test_files_run_in_parallel_up_to_jobs` of `tests/test_runner.py`: 3.94 s against its bound of 3.6 s at a load average of about 65 (`verification.md` of `fix-release-tool-pins`), green alone. The place: `tests/test_runner.py:93`. It takes two sleeps of 2 s side by side as proven only when the whole run stays under 3.6 s, so the start of Python processes under load counts against it.
- `tests/test_work_hooks.py`: two errors, both the 60 s timeout of one subprocess call, at a load of 30 to 60 (`verification.md` of `fix-eval-copy-reflog`). The place: `tests/test_work_hooks.py:2667` and `tests/test_work_hooks.py:2681`. The calls with `timeout=60` are in `test_text_in_a_command_that_is_not_plain_long_text_answered_in_time` and `test_secret_file_reads_in_bash_a_long_token_answered_in_time`; next to them a CPU bound already catches slow work, so the timeout only guards against a hang.

The requirement "Work bounds of the other tests in CPU time" says a kept wall bound that fails under load becomes a new change: this one.

## What Changes

- The parallel test proves the overlap of the two files from the start and end the two files of the test write into its temporary folder, not from the length of the run.
- The timeout of a hook call whose work a CPU bound measures is long enough for a loaded computer and still ends a hang.
- The stand `tests/stands/load-bounds.py` runs these tests and the hanging checks of `tests/test_sdd_dispatch.py` under four busy processes per core; the parallel test of 866ff28 runs there for comparison.

## Capabilities

### New Capabilities

### Modified Capabilities
- `hooks-tests`: MODIFIED Work bounds of the other tests in CPU time; ADDED Parallel runs proven by overlap; ADDED A hang guard beside a CPU bound

## Impact

- `tests/test_runner.py`
- `tests/test_work_hooks.py`
- `tests/stands/load-bounds.py`

## Out of Scope

- `fix-handback-exit-words`, which edits other tests of `tests/test_work_hooks.py`.
- The CPU bounds: they stay.
- `tests/run.py` itself.
- The hanging checks of `tests/test_sdd_dispatch.py`: one red run under load is recorded without its numbers; the stand of this change runs them under load and prints their results outside its count and its exit code; a failure there is reported as a new change.

## Depends On

none

## Source

The owner, 2026-12-26 (translated from Russian): "First the leftovers", choosing the list of leftovers of the report of 2026-12-26 over the release of 0.4.2. The item: some tests turn red under a heavy load.
