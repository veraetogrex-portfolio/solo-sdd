# Proposal

## Why

Five stands of finished changes cannot pass, because they read a history or a layout this repository no longer has. Run on main 866ff28 (2026-12-26) as `/usr/bin/python3 tests/stands/<name>.py`:

- `own-debugging.py`, `owner-traces-in-rules.py` and `slow-tests-cost.py` pin the commits 4c47e683, 51600a0e and 58e8dae3, none an ancestor of main: a fresh clone has none of them. The first two did not end in 100 s here, the third compares test counts with that base and reports every later test as a difference.
- `repo-own-format.py`: a traceback on `solo-sdd/changes/archive`, which has been outside git since the publication.
- `vendor-to-integrations.py` did not end in 100 s and rebuilds the layout from before the move of `vendor/`.

The cause: each compares the tree with the commit before one finished change, and that comparison has nothing left to say. The requirement "Stands pass on the tree that keeps them" already covers it.

## What Changes

- Each of the five is deleted when tests hold the checks that still mean something, or keeps only those checks and passes without a commit outside main's history.
- A check no test holds goes into an existing test before its stand is deleted.
- The requirement No check lost of `test-cost` names the counter in the tests instead of the deleted stand and speaks of a change that lowers test cost, not of one finished change.

## Capabilities

### New Capabilities

### Modified Capabilities
- `test-cost`: No check lost

## Impact

- `tests/stands/own-debugging.py`
- `tests/stands/owner-traces-in-rules.py`
- `tests/stands/slow-tests-cost.py`
- `tests/stands/repo-own-format.py`
- `tests/stands/vendor-to-integrations.py`
- `tests/test_public_tree.py`
- `tests/test_integrations.py`
- `tests/test_shared_repo.py`
- `tests/affected.json`
- `tests/test_skill_commands.py`
- `tests/test_vendor_antislop.py`
- `tests/test_cli.py`
- `solo-sdd/specs/test-cost/spec.md`

## Out of Scope

- `fix-text-stands`: the five stands that look for moved texts.
- Stands that pass.
- Running stands in CI.

## Depends On

none

## Source

The owner, 2026-12-26 (translated from Russian): "First the leftovers", choosing the list of leftovers of the report of 2026-12-26 over the release of 0.4.2. The item: seven old stands fail and three point at commits outside main's history (this change takes the five tied to an old history or layout).
