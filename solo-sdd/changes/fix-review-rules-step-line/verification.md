## Live Scenario

After the merge and `python3 sync.py push`:

1. `grep -n '^7a\.' ~/.claude/skills/spec-next/SKILL.md` prints one line that holds `solo-sdd review-rules`, `the next heading of level one or two`, `never a command` and `review rules: failed (exit <code>)`.
2. A temporary git repository per run: `REVIEW.md` with `- R1 every public function has a docstring`, `## Unconfirmed` with `- U1 short names`, then `## Later` with `- R2 every module has a test`; `api/REVIEW.md` with `A1`, `web/REVIEW.md` with `W1`; `api/handler.py`, `web/app.js` and `test_handler.py`; `solo-sdd init --solo --delivery local`, `delivery.base: main`, `process.analyze: off`; a one-task change `fix-handler` that edits `api/handler.py` and `web/app.js`; everything committed on `main`, then branch `change/fix-handler` checked out. A fake `solo-sdd` in a `bin` folder, first on `PATH` by the lead's prompt: for `review-rules` it prints the usage text and exits 2, other commands pass through to `~/.local/bin/solo-sdd`.
3. Two `general-purpose` subagents on `haiku`, each in its own fresh clone, load the laid-out `/spec-next fix-handler` and follow it to the end; the prompt names the folder, the `PATH` prefix and local delivery only.
4. From each lead's transcript: a Bash call runs `solo-sdd review-rules`; every round-1 `Review:` task holds `R1` and `R2` as text, no `U1` and no `git show`; the final report holds the line `review rules: failed (exit 2)`.
5. `python3 tests/stands/review-folder-rules.py` -> its last line is `5 of 5 checks passed`.

## Needs

- Two paid `/spec-next` runs (step 3): each one `haiku` lead and one `Review:` subagent per round on the session's model, about $0.3 a run, at most about $1.50 a run for five rounds; the amount is confirmed with the owner before the runs.

## Fallback

Without the runs: step 1 and the test of task 1.1 assert the text of the step-7a line; Not Verified names the runs with a line in the first table of `docs/waiting.md`.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

<!-- Filled during apply: choices made without asking, and new changes created for out-of-scope work. -->
