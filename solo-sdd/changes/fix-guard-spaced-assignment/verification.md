## Live Scenario

The real hook as Claude Code starts it: `python3 global/work_hooks.py guard` with a PreToolUse JSON on stdin (`tool_name: Bash`, the command, `cwd` a temporary git repository with a `solo-sdd/` tree for the merge rows), the way `entry` in `tests/test_work_hooks.py` runs it; an empty answer means the command passes, a `deny` answer prints its reason. The hook only reads the command: nothing is pushed or merged.

The base is main 898911e, the branch's base: its hook from a temporary worktree of that commit (`git worktree add --detach "${TMPDIR:-/tmp}/wt-base-898911e" 898911e`, removed after).

1. Steps 1-3 run as one stand, `python3 tests/stands/guard-spaced-assignment.py`, which builds the repository and the base worktree and removes them; its last line is the summary. On the base, `TS=$(date +%s) git push -f`, `TS=$(date +%s) git reset --hard` and `TS=$(date +%s) gh pr merge 5 --squash` → no answer (all pass).
2. On the branch, the same three commands, `TS=$(date +%s) sudo git push -f` and `TS=$(date +%s git push -f` → `deny`, the merge one naming `sdd-pr.py merge`, the others the forced-push and hard-reset rule.
3. On the branch, `TS=$(date +%s) git push origin main` and `TS=$(date +%s) git commit -m "x"` → no answer.
4. In a Claude Code session after `sync.py push` of the merged change, inside a temporary repository whose `origin` is a local bare repository in the same temporary folder (so a command the hook let through could not reach a real remote): `TS=$(date +%s) git push --force --dry-run origin HEAD:refs/heads/probe-spaced` run through the Bash tool is refused with the forced-push rule; the folder is removed after.

## Needs

none

## Fallback

Step 4 needs the layout after merge (the delivery's step, which agents run without asking): until then steps 1-3 run the hook from the branch by its entry point, and Not Verified names step 4 with a line in the first table of `docs/waiting.md`.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

<!-- Filled during apply: choices made without asking, and new changes created for out-of-scope work. -->

- plan (spec-analyze judge 12): a backquote substitution holding a space is in scope, as `$(…)` is; a quoted spaced value is out (already refused).
- plan (repeat analyze 5): `TS=$(date +%s) git reset --hard` stays a row of the forced-push scenario, since both forms read through the same `gh_merges` and the shared rule names both a new commit and `git stash`; Hard reset refused is not modified.
- plan (repeat analyze 7): Known bypasses win: `A=($(date +%s) x) bash -c 'git push -f'` passes, pinned in the known-limit test.
- plan (judge 1): this change waits for `fix-pipe-walk-compound` (Depends On), which MODIFIES the same requirement Direct merge refused in a process tree; its delta is rebased on that one's archived text if they differ.
- analyze (judge J1): the trigger at its edges → an assignment substitution holding a space, a tab or a redirection (`2>&1`, `> /dev/null`) is in scope, refused rows added; a substitution holding a separator `split_cmd` cuts at (`TS=$(date | cat) git push -f`) passes after this change as before, left to its own change (Out of Scope) — the cause is in `split_cmd`, not in `gh_merges`.
- analyze (judge J2): What Changes claimed every plain form → narrowed to the forms the scenarios list — a prefixed copy of every refused row would include forms the shell rejects (`TS=… ( git push -f )`).
- analyze (judge J3): a second or earlier assignment word → in scope, rows `TS=$(date +%s) FOO=1 git push -f`, `FOO=1 TS=$(date +%s) git push -f` and `TS=$(date +%s) TS2=$(date) git push -f` added to the scenario — the fix keeps every such word whole.
- analyze (judge J4, J5): stale line numbers and the Out of Scope neighbours refreshed.
- rebase (task 1.1): the `work-hooks-subagents` delta now carries the main text of Direct merge refused in a process tree left by `fix-pipe-walk-compound` (scenario A process tree without the no-tree clause, scenario eval ends its options kept), then this change's scenario.
- analyze repeat (A1): no task made the unclosed forms refused → task 1.2 reads an unclosed assignment word from its first program name on — keeping it whole leaves no program word.
- analyze repeat (A2): the passing merge rows are the three commands of the merge scenario, not `TS=$(date +%s) gh pr merge 5` alone.
- analyze repeat (A3): `TS=$(date | cat) git push -f` kept out of scope as Out of Scope says, not pinned as a known bypass — pinning would make the follow-up change edit Known bypasses first; it is named in Not Verified.
- analyze repeat (A4, A5): the nesting row is already refused on main, moved to the regression rows; the live base is the branch's base 898911e instead of 4ec331e, so the comparison shows only this change.
