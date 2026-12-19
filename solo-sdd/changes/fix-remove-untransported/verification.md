## Live Scenario

The real scripts on a temporary repository, the way the dispatcher runs them; nothing is pushed. The base is main 069a8d5: its `global/sdd_worktree.py` from a temporary worktree of that commit (`git worktree add --detach "${TMPDIR:-/tmp}/wt-base-069a8d5" 069a8d5`, removed after).

1. A temporary repository `R` with `.gitignore` holding `.env`, one commit, `R/.env` = `A=1`; `git worktree add "$D/wt-a" -b change/a` (`D` from `mktemp -d "${TMPDIR:-/tmp}/sdd-XXXXXX"`), `python3 <script> setup R "$D/wt-a"`, then `printf 'C=3\n' > "$D/wt-a/.env"`.
2. On the base: `transport` prints `not transported: .env`, `remove` prints `worktree removed`, code 0; `find R/.git -path '*sdd-kept*'` is empty, the `C=3` text exists nowhere.
3. On the branch, the same steps 1-2 with `chmod 600 "$D/wt-a/.env"`: `remove` prints `kept: <absolute R>/.git/sdd-kept/wt-a-<12 hex>: .env` and `worktree removed`, code 0; `cat R/.git/sdd-kept/wt-a-*/.env` prints `C=3` and `stat` shows mode 600, `cat R/.env` prints `A=1`.
4. On the branch, step 1 again with `R/.git/sdd-kept` made a file: `remove` ends with code 1, `"$D/wt-a"`, `"$D/wt-a.base"` and `"$D/wt-a.start"` are in place.
5. On the branch, step 4 again, then `rm R/.git/sdd-kept`, `printf 'D=4\n' > "$D/wt-a/.env"` and `remove`: code 0, the kept `.env` prints `D=4`.
6. On the branch, `python3 global/sdd_dispatch.py land-local` on the repository of step 1 (a fresh `change/b` with one commit and a differing `.env`) prints the `kept:` line, code 0.

## Needs

none

## Fallback

none needed: every step runs locally.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

<!-- Filled during apply: choices made without asking, and new changes created for out-of-scope work. -->
- The copies go to `<git-common-dir>/sdd-kept/`, not next to the worktree: the dispatcher's worktrees live in `$TMPDIR`, which the system cleans; `.git` is outside the working tree and never tracked.
- Ignored files that exist only in `WORKTREE` are still deleted without being named (Lesson cleanup-scope weighed): `transport` has no `MAIN` copy to compare them with, and most of them are build output inside wholly ignored folders; naming them is a change of its own if a loss is seen.
- The Source is the owner's standing instruction of the weekly review, not a message about this bug: the bug was found by this review.
- Copy, not refuse: a refusal would stop the cleanup of every change in projects whose build writes differing ignored files.
