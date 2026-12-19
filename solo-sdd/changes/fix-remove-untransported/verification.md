## Live Scenario

The real scripts on temporary repositories, run as the dispatcher runs them (`python3 <script> <command> <MAIN> <WORKTREE>`); nothing is pushed. The base is main 069a8d5: its `global/sdd_worktree.py` taken by `git show 069a8d5:global/sdd_worktree.py` into the stand's temporary folder. Steps 1-6 run in one call of the stand, which makes and removes its temporary folder (`mktemp`-style under `$TMPDIR`) and prints one line per check and a summary line last: `python3 tests/stands/remove-kept.py`, printing `remove-kept: <n> of <n> checks passed`.

1. A temporary repository `R` with `.gitignore` holding `.env`, one commit, `R/.env` = `A=1`; `git worktree add <D>/wt-a -b change/a`, `setup R <D>/wt-a`, then `<D>/wt-a/.env` = `C=3` with mode 600.
2. On the base script: `transport` prints `not transported: .env`, `remove` prints `worktree removed`, code 0; no `sdd-kept` folder under `R/.git`, the `C=3` text exists nowhere.
3. On the branch script, steps 1-2 again: `remove` prints `kept: <absolute R>/.git/sdd-kept/wt-a-<12 hex>: .env` and `worktree removed`, code 0; the kept `.env` holds `C=3` with mode 600 in a 0700 folder, `R/.env` holds `A=1`.
4. On the branch script, step 1 again with `R/.git/sdd-kept` made a file: `remove` ends with code 1, `<D>/wt-a`, `<D>/wt-a.base` and `<D>/wt-a.start` are in place; then the file removed and `git worktree lock --reason locked <D>/wt-a`: `remove` prints the `kept:` line and ends with code 1, `<D>/wt-a.base` in place.
5. On the branch script, step 4 continued: `git worktree unlock`, `<D>/wt-a/.env` = `D=4`, `remove`: code 0, the same kept folder's `.env` holds `D=4`, `<D>/wt-a.base` and `<D>/wt-a.start` gone.
6. On the branch scripts, `python3 global/sdd_dispatch.py land-local R <D>/wt-b b` on a fresh `change/b` worktree (set up by `setup`, one commit, a differing `.env`) prints the `kept:` line, code 0; and `remove` with `R/solo-sdd/config` broken (`delivery.mode: maybe`) still prints the `kept:` line and names the settings on stderr, code 0.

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
- analyze: broken settings made `remove` refuse (judge J1, HIGH: Lesson cleanup-scope, a setting broken since setup never blocks the cleanup) → the list is built without the settings' paths and with the links of the setup record, the reason on stderr; new requirement Kept list without settings — a superset copy loses nothing, a refusal would leave the worktree.
- analyze: the property test had no repeat after a failure (J2, HIGH) → the generator adds a repeat with the cause gone; task 1.1.
- analyze: a repeat after a failed `git worktree remove` lost the snapshot and the links record (J3) → `.base`, `.undo` and `.links` are deleted only after the worktree is gone; Worktree removal and Kept copy failure say so.
- analyze: plaintext copies of `.env` in `.git` (J4) → the kept folder is created 0700; retention stays with the owner (Out of Scope), the exposure is that of `MAIN/.env` in the same repository.
- analyze: the report line is proven by grep only (J5) → kept: the report line is a skill instruction the dispatcher model follows, its text is what can be observed; a test would assert the same text.
- analyze: the Live Scenario was not runnable as written (J6) → one stand, `tests/stands/remove-kept.py`, with full commands and the lock as the way to fail `git worktree remove`.
- analyze: the failed-land scenario named a stderr form the real script does not print (`git worktree remove: locked`) → the scenario names the real form, `error: git worktree remove: fatal: cannot remove a locked working tree, lock reason: locked`, with the lock as its cause.
- analyze repeat: whose HEAD names the folder (A1) → the HEAD of `WORKTREE`, which a repeated `land` does not move; the common dir is joined to the `MAIN` path as given, so the `kept:` path matches it (A3); the failed-land report scenario names the repeat after code 7 and one `kept:` line per folder (A2); task 1.1 counts six scenarios (A4); Out of Scope names the neighbouring changes (A5).
- analyze: LOW findings J8 (no size limit), J9 (an earlier copy no longer listed stays unnamed), J11 (basename normalization: `main_cli` takes `os.path.abspath`, which drops a trailing slash) and J12 (same name and HEAD overwrite) kept as listed, not fixed: the copies are rare and the owner deletes the folder.
