# Proposal

## Why

Reproduction, 2026-12-24, audit `docs/audit-2026-12-24.md`: `sdd-eval.py compare` reads the test command from the replayed copy's `AGENTS.md` after the run and the oracle meta from the copy's `.sdd-eval`; an orchestrator that edits the `Tests` row of the copy makes the oracle tests "pass" without running.

Cause: `oracle_run` (`global/sdd_eval.py:1106`) and `cmd_compare` (`global/sdd_eval.py:1182`) call `test_command(copy)` on the copy after the run; `cmd_compare` (`global/sdd_eval.py:1207`) reads the copy's `.sdd-eval`, whose `project`, `oracle`, `tests`, `main` and `oracle_prepare` `oracle_run` grades by.

## What Changes

- `setup` writes the setup record `<folder>/runs/<id>.setup.json` outside the copy: the fields of `.sdd-eval` it grades by and the test command of the copy's `AGENTS.md`.
- `compare` grades by that record only: an edit of the copy's `Tests` row or `.sdd-eval` changes no verdict. A copy without a record gives code 3 with the copy name.

## Capabilities

### New Capabilities

### Modified Capabilities
- `dispatch-eval`: Replay copy per change, Oracle tests and comparison

## Impact

`global/sdd_eval.py`, `tests/test_sdd_eval.py`, `tests/stands/eval-replay.py`, `tests/stands/eval-process-signals.py`, `tests/eval/README.md`

## Out of Scope

- The metrics of the run itself: no finding; only the main branch name its time is counted by comes from the setup record, as `compare` runs the same code. `run` reads `.sdd-eval` before the launch.
- A run that edits the setup record itself or the project outside its copy: the record is out of the copy's reach by its instructions, not by a sandbox.
- Three more inputs of the oracle run the replayed run still writes: the ignored `prepare` results linked from the copy, runner configuration outside the `tests` patterns (`conftest.py`, `package.json`), and the worktree settings `sdd-worktree.py setup` reads from the copy (`solo-sdd/config`, the "Working copy" section of `AGENTS.md`).
- Four older ways an edit in the copy turns a red oracle green, found at acceptance, for a later change: a tag named as the main branch, a `post-checkout` hook in the copy's `.git/hooks`, a committed link in place of an oracle test file, a test runner or helper script the oracle commit does not change.
- The other open changes of the same audit, none of which touches `dispatch-eval`: `fix-cli-update-and-doctor`, `fix-guard-bypass-forms`, `fix-hook-settings-copy`, `fix-owner-gate-paths`, `fix-plan-input-and-next-up`, `fix-planner-git-reads`, `fix-pr-tool-edges`, `fix-process-docs-drift`, `fix-review-principles-diff`, `fix-review-rules-base-source`, `fix-setting-fallback-texts`, `fix-settings-command-edges`, `fix-worktree-transport-edges`.

## Depends On

none

## Source

"Decide everything; you may raise the number of parallel changes in work to 4" (2026-12-24, translated from Russian), answering the audit report of `docs/audit-2026-12-24.md` (P1 7, P2 22, P3 18), after "Fix the P1 first" (2026-12-24, translated from Russian)
