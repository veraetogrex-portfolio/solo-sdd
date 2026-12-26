# Proposal

## Why

A replay copy still lets the executor reach the finished work it is measured against.

Read on main 9240856 (2026-12-26): `build_copy` of `global/sdd_eval.py` clones the project with `-b <main>` and then moves the branch to the base commit with `checkout -B`. The reflog of the copy keeps the commit the clone started from, so `git log -g <main>` or `<main>@{1}` prints the later history with the oracle commit, and its objects are in the copy. The remote and the tags are already removed for this reason.

The cause: `global/sdd_eval.py:327` (the clone of main) and `:339` (`checkout -B` to the base): the copy is cut from the full history after it was cloned, and git's own record of the move stays.

## What Changes

- The copy has no object that is not reachable from the base commit, and no ref or reflog entry of a commit other than the base and its ancestors.
- A stand shows it on a temporary project.

## Capabilities

### New Capabilities

### Modified Capabilities
- `dispatch-eval`: ADDED Replay copy without the later history; MODIFIED Replay copy per change.

## Impact

- `global/sdd_eval.py`
- `tests/test_sdd_eval.py`
- `tests/stands/eval-copy-history.py`

## Out of Scope

- A real paid replay.
- What the executor can read outside the copy: the sandbox of the run.
- Copies an earlier `setup` made: `run` and `compare` take them as before; a new `setup` into a new folder gives clean ones.
- A partial clone that lacks blobs of the base history and whose remote is unreachable: `setup` prints git's error and ends with code 3.

## Depends On

none

## Source

The owner, 2026-12-26 (translated from Russian): "Yes, take it", about the batch of the P2 and P3 findings of the audit of 2026-12-25 and the findings of the runs of 2026-12-25 and 2026-12-26. The finding: the run of 2026-12-25 (`fix-eval-copy-archive`): the reflog of a replay copy reaches the oracle commit.
