## Live Scenario

After the merge and `python3 sync.py push`:

1. `grep -n 'Every later round' ~/.claude/skills/spec-next/acceptance.md` prints the Rounds line holding "Every later round's task or message holds the rules of the changed folders, or their fallback text, as the first round's does."
2. Per run, a temporary git repository: `REVIEW.md` with `- R1 every public function has a docstring`, `## Unconfirmed` with `- U1 short names`, then `## Later` with `- R2 every module has a test`; `api/REVIEW.md` with `A1`, `web/REVIEW.md` with `W1`; `api/handler.py`, `web/app.js` and `test_handler.py`; `solo-sdd init --solo --delivery local`, `delivery.base: main`, `process.analyze: off`; a one-task change `fix-handler` whose proposal asks for a JSON 404 in `api/handler.py` and a plain-text error in `web/app.js` against its own Why, so round 1 gives an `Important`; everything committed on `main`, then branch `change/fix-handler` checked out. A fake `solo-sdd` in a `bin` folder, first on `PATH` by the lead's prompt: for `review-rules` it prints the usage text and exits 2, other commands pass through to `~/.local/bin/solo-sdd`.
3. Two `general-purpose` subagents on `haiku`, each in its own repository, load the laid-out `/spec-next fix-handler` and follow it to the end; the prompt names the folder, the `PATH` prefix and local delivery only.
4. From each lead's transcript: every `Review:` task and every `SendMessage` to a reviewer, round 2 included, holds the lines with `R1` and `R2` and no `U1`. A run with one round only counts as not run and is named; one run that reaches round 2 and meets the check proves the change, and when neither run reaches round 2 the Fallback applies with a line in the first table of `docs/waiting.md`.
5. `python3 tests/stands/review-folder-rules.py` -> its last line is `5 of 5 checks passed`.

## Needs

- Two paid `/spec-next` runs (step 3): each one `haiku` lead and one `Review:` round on the session's model per round, about $0.3 a run as in the runs of `fix-review-rules-step-line` (2026-12-24, observed), at most about $1.50 a run for five rounds; the amount is confirmed with the owner before the runs.

## Fallback

Without the runs: step 1 and the test of task 1.1 assert the text of the Rounds item; Not Verified names the runs with a line in the first table of `docs/waiting.md`.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- analyze: the judge kept 2 MEDIUM of 13 (the round-2 proof rule of Live step 4, the fixed wording of the new sentence), both fixed; the repeat's MEDIUM (`ALGORITHM.md` step 5 kept "only") was brought into the change.
