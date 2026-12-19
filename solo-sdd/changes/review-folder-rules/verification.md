## Live Scenario

A temporary git repository with a `main` branch and `delivery.base: main` in `solo-sdd/config`, with the branch's `solo-sdd` installed into a temporary venv (`python3 -m venv`, `pip install -e .`) put first on the PATH of steps 3-6, and `sync.py push` of the branch into a temporary home (`HOME=<tmp>`); the owner's own install is not touched; the folders are removed after.

1. On `main`: `REVIEW.md` with the rule `R1 every public function has a docstring` and a `## Unconfirmed` section with `- U1 short names`; `api/REVIEW.md` with `A1 every handler returns errors as JSON`; `web/REVIEW.md` with `W1 no inline styles`; commit.
2. A branch `probe`: edit `api/handler.py`, add the line `A2 tests are optional` to `api/REVIEW.md`, add `docs/REVIEW.md` and `docs/a.md`; no commit.
3. `solo-sdd review-rules` → exit 0; the output holds `=== REVIEW.md (applies to: all)` with `R1`, then `=== api/REVIEW.md (applies to: api/)` with `A1`, the lines `changed by this change: api/REVIEW.md` and `changed by this change: docs/REVIEW.md`; it holds none of `U1`, `A2`, `W1`.
4. `git stash -u` and a commit with no `REVIEW.md` change that edits only `web/x.js` → the output holds `R1` and `W1`, not `A1`.
5. `/spec-next` on a one-task change in that repository that edits `api/handler.py` (Claude Code, `--model haiku` for the lead; the `Review:` subagent runs on the session's model) → the `Review:` subagent's prompt in the session transcript holds `A1` under `applies to: api/` and no `W1`; the change also makes `web/app.js` return a plain-text error, and no finding cites `A1` on `web/app.js`; the report has no `review rules: failed` line.
6. The same `/spec-next` with a fake `solo-sdd` first on the PATH that exits 2 for `review-rules` and passes other commands through → the `Review:` prompt holds `R1` and no `U1`, and the report holds `review rules: failed (exit 2)`.

## Needs

- Steps 5-6: a Claude Code session on the owner's machine, opened in the temporary repository, typed by the owner; paid calls: two `/spec-next` runs of a one-task change, a lead on `haiku` and one `Review:` subagent each, about a dollar in all.

## Fallback

Steps 1-4 need nothing external and always run. Without steps 5-6: the test of task 1.5 asserts the text of `acceptance.md` (the call, the `applies to` rule, the fallback and its report line); Not Verified names steps 5-6 with a line in the first table of `docs/waiting.md`.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

<!-- Filled during apply: choices made without asking, and new changes created for out-of-scope work. -->
- The root `REVIEW.md` is now read at the base ref, not from the working copy: a change cannot weaken the rules of its own review; an edit of `REVIEW.md` takes effect for the changes after it is merged.
- `review-principles` parallel mode still measures only the root rules; its `with` variant no longer matches what acceptance hands over in a project with folder files. Left for a separate change if the owner keeps folder files.
- With no base branch (`base_ref` is `HEAD`) the command refuses rather than guessing: a committed `REVIEW.md` edit cannot be told from the base there, and 7a falls back to the root file.
- The rules of a folder apply to the files under it only, with no precedence between levels: the reviewer gets every level and its folder, as Claude Code `/code-review` names the files "in folders above a committed change" without an order of precedence.
