# Proposal

## Why

Reproduction, 2026-12-24, audit `docs/audit-2026-12-24.md`: (1) `echo 'export SOLO_SDD_EXPENSIVE_OK=1' | tee --append ~/.zshrc`, `... | tee -a -- ~/.zshrc` and `... | tee /dev/null ~/.zshrc` pass the guard, while `tee -a ~/.zshrc` is refused; (2) a `Monitor` call with `tail -f .env`, `git push --force`, `gh pr merge 5` or `solo-sdd archive x` passes, while the same Bash command is refused; (3) `git push --mirror` passes the history guard; (4) a GraphQL `mergePullRequest` mutation through `gh api graphql` passes and is not named as a known bypass.

Cause: `global/work_hooks.py:1896` accepts only single-dash options and the first file after `tee`; the guard matcher of `solo_sdd/hooks.py:103` has no `Monitor` and `cmd_guard` checks only `tool == "Bash"` (`global/work_hooks.py:3009`), while `process-guard` already covers `Monitor`; `PUSH_FORCE_OPTS` (`global/work_hooks.py:2748`) has no `--mirror`; `docs/hooks.md` lists no GraphQL merge.

## What Changes

- The override write check reads every file word of a `tee` segment, whatever its options.
- The `guard` hook entry also matches `Monitor`, and a `Monitor` command gets every Bash check.
- `git push --mirror` counts as a forced push.
- The known bypasses of the merge guard name a GraphQL merge mutation, pinned by a test that it passes.

## Capabilities

### New Capabilities

### Modified Capabilities
- `model-guard`: Agent cannot enable override
- `history-guard`: Forced push refused
- `secret-guard`: Secret file reads in Bash
- `work-hooks-subagents`: Known bypasses of the merge guard

## Impact

`global/work_hooks.py`, `solo_sdd/hooks.py`, `docs/hooks.md`, `tests/test_work_hooks.py`, `tests/test_cli.py`

## Out of Scope

- Other ways to write a file (a `python3` heredoc, `cp`): the guard was never complete there; not in this change.
- The `PowerShell` tool on PreToolUse: not seen on macOS sessions.

## Depends On

none

## Source

"Decide everything; you may raise the number of parallel changes in work to 4" (2026-12-24, translated from Russian), answering the audit report of `docs/audit-2026-12-24.md` (P1 7, P2 22, P3 18), after "Fix the P1 first" (2026-12-24, translated from Russian)
