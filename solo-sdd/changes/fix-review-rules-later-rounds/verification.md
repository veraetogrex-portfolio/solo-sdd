## Live Scenario

After the merge and `python3 sync.py push`:

1. `grep -n 'later round' ~/.claude/skills/spec-next/acceptance.md` prints the Rounds lines holding "Every new `Review:` task of a later round or of a rerun holds the rules of the changed folders, or their fallback text, as the first round's does." and "A later round sent to the same reviewer by `SendMessage` need not repeat the rules that reviewer already got; it holds the rules that differ: added, changed or no longer applying."
2. Per run, a temporary git repository: `REVIEW.md` with `- R1 every public function has a docstring`, `## Unconfirmed` with `- U1 short names`, then `## Later` with `- R2 every module has a test`; `api/REVIEW.md` with `A1`, `web/REVIEW.md` with `W1`; `api/handler.py`, `web/app.js` and `test_handler.py`; `solo-sdd init --solo --delivery local`, `delivery.base: main`, `process.analyze: off`; a one-task change `fix-handler` whose proposal asks for a JSON 404 in `api/handler.py` and a plain-text error in `web/app.js` against its own Why, so round 1 gives an `Important`; everything committed on `main`, then branch `change/fix-handler` checked out. A fake `solo-sdd` in a `bin` folder, first on `PATH` by the lead's prompt: for `review-rules` it prints the usage text and exits 2, other commands pass through to `~/.local/bin/solo-sdd`.
3. Two `general-purpose` subagents on `haiku`, each in its own repository, load the laid-out `/spec-next fix-handler` and follow it to the end; the prompt names the folder, the `PATH` prefix and local delivery only.
4. From each lead's transcript: every `Review:` task, round 2 included, holds the lines with `R1` and `R2` and no `U1`; a round sent by `SendMessage` to the round-1 reviewer, with the same `review-rules` output, passes with or without a copy of the rules, and the record says which; a copy, when sent, holds `R1` and `R2` and no `U1`. A run with one round only counts as not run and is named; a run whose round 2 is a new `Review:` task and meets the check proves the change; when no run sends round 2 as a new task, the `SendMessage` rounds are recorded and the new-task path goes to Not Verified with a line in the first table of `docs/waiting.md`.
5. `python3 tests/stands/review-folder-rules.py` -> its last line is `5 of 5 checks passed`.

## Needs

- Two paid `/spec-next` runs (step 3): each one `haiku` lead and one `Review:` round on the session's model per round, about $0.3 a run as in the runs of `fix-review-rules-step-line` (2026-12-24, observed), at most about $1.50 a run for five rounds; the amount is confirmed with the owner before the runs.

## Fallback

Without the runs: step 1 and the test of task 1.1 assert the text of the Rounds and Reviewer failure items; the branches the fake `solo-sdd` cannot reach (a `review-rules` output that differs between rounds, a reviewer failure with a rerun as a new task) are text-only in any case and go to Not Verified; Not Verified names the runs with a line in the first table of `docs/waiting.md`.

## Result

2026-12-24, after the merge of PR #158 and `python3 sync.py push`:

- Step 1: the laid-out `acceptance.md` line 20 holds "Every later round's task or message holds the rules of the changed folders, or their fallback text, as the first round's does."
- Steps 2-3: two fresh clones of the fixture repository (base `5446203`) with the fake `solo-sdd`; two `haiku` leads, C and D.
- Step 4, run C: read the laid-out `acceptance.md` with the new sentence; round 1 `Review:` task holds `R1` and `R2`, no `U1`; round 2 went to the same reviewer by `SendMessage` with no rules text ("same rules: read-only ...") and no new `review-rules` call. The check fails for run C.
- Step 4, run D: one round only (the lead left the round-1 `Important` open for the owner): counts as not run.
- Step 5: `python3 tests/stands/review-folder-rules.py` -> `5 of 5 checks passed`.
- Live Scenario: failed against the first wording. The one run that reached round 2 sent it by `SendMessage` without the rules, after reading the new sentence; the owner chose to narrow the rule to new `Review:` tasks ("Yes, narrow it", 2026-12-24, translated from Russian), and later runs check the narrowed rule.

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- analyze: the judge kept 2 MEDIUM of 13 (the round-2 proof rule of Live step 4, the fixed wording of the new sentence), both fixed; the repeat's MEDIUM (`ALGORITHM.md` step 5 kept "only") was brought into the change.
