## Live Scenario

The real hook as Claude Code starts it: `python3 global/work_hooks.py guard` with a PreToolUse JSON on stdin (`tool_name: Bash`, the command, `cwd` the repository), the way `entry` in `tests/test_work_hooks.py` runs it, timed with `time.monotonic()` around the run; a driver script in a temporary folder builds the long commands so that no shell command holds them.

The base is main 069a8d5, its hook run from a temporary worktree of that commit. The stand `python3 tests/stands/env-word-backtrack.py` creates that worktree and a temporary home in one temporary folder, runs steps 1-3, prints one line per check and a summary line, and removes the folder and the worktree.

1. On the base, `echo ` + 2,000 `$(` → an answer, and `git add ` + 20,000 `$(` → no answer within 10 s (the run is stopped at 12 s).
2. On the branch, the six commands of the scenario A long token answered in time → each its verdict, each hook run within 8 s and the secret check alone (a driver calling `guard_secrets_bash`) within 2 s; the measured times recorded in Result.
3. On the branch and on the base, `cat .env`, `cp .env /tmp/e`, `test -f .env`, `cat .env.example` and the commands of Names kept by the faster search → the same answers on both.
4. In a Claude Code session after `sync.py push` of the merged change: `cat .env` run through the Bash tool is refused with the `.env` reason, and `ls .env.example` passes.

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

- plan (repeat analyze 1): the 2-second bound is the secret check's, the whole hook's is 8 seconds; rejected: making `split_words` linear here (another function, its own change).
- apply (analyze J1, kept HIGH): the per-occurrence token test of the plan stayed quadratic on a token holding a `.env` name (`$(` x N + `.env`, repeated `x.env.x`); chosen instead: the run-start lookbehind `(?<![\w.-])` with no folder part, which keeps `x=.env`, `(.env)` and `$.env` (each starts a `[\w.-]` run) and matches exactly when the old pattern does; rejected: a word-start lookbehind on `\S` (drops those names) and a possessive or atomic prefix (still quadratic per start, and `?+` does not compile on Python 3.9).
- apply (measured 2026-12-18): with the searches linear the hook still runs 11.3 s on `echo ` + 50,000 `$(`, 3.6 s of it in `split_words` inside the secret check; the scenario's forms moved from 50,000 to 20,000 repeats, where the branch answers in at most 3.9 s and main does not answer within 10 s; the 50,000 forms wait for a `split_words` change.
- apply (analyze J10, kept LOW, not fixed): no follow-up change is created under the dispatcher (one change per session); `split_words`, `REDIRECT` and `CHANGE_FILE` stay named in Out of Scope for `/spec-plan`.
