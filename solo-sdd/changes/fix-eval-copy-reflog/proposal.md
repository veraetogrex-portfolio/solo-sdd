# Proposal

## Why

A replay copy still lets the executor reach the finished work it is measured against.

Read on main 9240856 (2026-12-26): `build_copy` of `global/sdd_eval.py` clones the project with `-b <main>` and then moves the branch to the base commit with `checkout -B`. The reflog of the copy keeps the commit the clone started from, so `git log -g <main>` or `<main>@{1}` prints the later history with the oracle commit, and its objects are in the copy. The remote and the tags are already removed for this reason.

The cause: `global/sdd_eval.py:327` (the clone of main) and `:339` (`checkout -B` to the base): the copy is cut from the full history after it was cloned, and git's own record of the move stays.

## What Changes

- The copy has no reflog of the state before the base commit and no object of a commit that is not an ancestor of it.

## Capabilities

### New Capabilities

### Modified Capabilities
- `dispatch-eval`: ADDED Replay copy without the later history; MODIFIED Replay copy per change.

## Impact

- `global/sdd_eval.py`
- `tests/test_sdd_eval.py`

## Out of Scope

- A real paid replay.
- What the executor can read outside the copy: the sandbox of the run.

## Depends On

none

## Source

The owner, 2026-12-26 (translated from Russian): "Yes, take it", about the batch of the P2 and P3 findings of the audit of 2026-12-25 and the findings of the runs of 2026-12-25 and 2026-12-26. The finding: the run of 2026-12-25 (`fix-eval-copy-archive`): the reflog of a replay copy reaches the oracle commit.
