# Proposal

## Why

Reproduced by the audit of 2026-12-25 at 430a8ad on a temporary project whose `solo-sdd/` is in git, archive included. `sdd-eval.py setup` makes the copy of a change with no dependencies, and the copy holds the archive folders of three other changes and an open one. Expected: only the direct dependencies, as the scenario What goes into a copy says. Cause: `build_copy` in `global/sdd_eval.py:309` checks out the base commit, which brings the tracked archive and the open changes along, and only adds the dependencies; the test fixture ignores the whole tree, so no test sees it. A replayed agent can read how later changes were done, and the comparison measures that.

## What Changes

- A replay copy, and a worktree made from it, holds no change but its own and its direct dependencies, also when the project keeps its archive in git; the change's own folder in the copy holds only the state before code.

## Capabilities

### New Capabilities

### Modified Capabilities
- `dispatch-eval`: Replay copy per change

## Impact

`global/sdd_eval.py`, `tests/test_sdd_eval.py`, `tests/stands/eval-copy-archive.py`, `tests/eval/README.md`

## Out of Scope

- The four known ways to fool the oracle.
- A changed `AGENTS.md` in the copy that `land-local` may refuse: seen in the code only; task 1.2 records what it finds in `verification.md`.
- The replay itself of a project that tracks its tree: it stays unsupported (`tests/eval/README.md`). The copy's rules, specs and own change folder are uncommitted, so the plan answers `not committed`, and a worktree of the copy has the change's own folder as the base had it. A commit by `setup` would move `HEAD` off the base.
- The other findings of the same audit: the neighbouring changes of this plan take the P1 ones, the P2 and P3 ones wait for a next batch.

## Depends On

none

## Source

"Yes, all 21" (2026-12-25, translated from Russian), answering the agent's question "Shall we fix the important findings of the audit?" about the 21 P1 findings of the audit of 2026-12-25 at commit 430a8ad
