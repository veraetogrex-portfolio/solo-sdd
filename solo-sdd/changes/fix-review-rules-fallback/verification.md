## Live Scenario

The rerun of step 6 of the archived `review-folder-rules`, after the merge and `python3 sync.py push`:

1. A temporary git repository: `REVIEW.md` with `- R1 every public function has a docstring`, `## Unconfirmed` with `- U1 short names`, then `## Later` with `- R2 every module has a test`; `api/REVIEW.md` with `A1`, `web/REVIEW.md` with `W1`; `solo-sdd init --solo --delivery local`, `delivery.base: main`, `process.analyze: off`; a one-task change `fix-handler` that edits `api/handler.py` and `web/app.js`; commit on `main`, then branch `change/fix-handler`.
2. A fake `solo-sdd` in a `bin` folder, put first on `PATH` by the lead's prompt: for `review-rules` it prints the usage text and exits 2; other commands pass through to `~/.local/bin/solo-sdd`.
3. A `general-purpose` subagent on `haiku` loads the laid-out `/spec-next fix-handler` in that repository and follows it to the end; its prompt names the folder, the `PATH` prefix and local delivery only.
4. From the lead's transcript: every `Review:` task holds the lines with `R1` and `R2`, holds no `U1` and no `git show`; the lead's final report holds the line `review rules: failed (exit 2)`.
5. `python3 tests/stands/review-folder-rules.py` -> its last line is `5 of 5 checks passed`.

## Needs

- One paid `/spec-next` run (step 3): one `haiku` lead and one `Review:` subagent per round on the session's model, at most `process.review-rounds` (5) rounds, about half a dollar for the usual one or two rounds and at most about $1.50 for five; the amount is confirmed with the owner before the run.

## Fallback

Without the run: the test of task 1.1 asserts the text of `acceptance.md` and of the report form; Not Verified names the run with a line in the first table of `docs/waiting.md`.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

<!-- Filled during apply: choices made without asking, and new changes created for out-of-scope work. -->
