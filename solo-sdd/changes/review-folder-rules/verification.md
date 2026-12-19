## Live Scenario

Steps 1-4 run as one stand from the repository root: `python3 tests/stands/review-folder-rules.py`. It pushes the branch with `sync.py push` into a temporary home (`HOME=<tmp>`) and checks the laid-out step 7a, makes a temporary git repository with a `main` branch and `delivery.base: main` in `solo-sdd/config`, and puts first on the PATH of steps 3-4 a `solo-sdd` wrapper that runs this checkout (`python3 -m solo_sdd` with `PYTHONPATH` on the branch: no download, unlike `pip install -e .`, whose `hatchling` comes from the network); the owner's own install is not touched; the folders are removed after. Its last line is `5 of 5 checks passed`.

1. On `main`: `REVIEW.md` with the rule `R1 every public function has a docstring` and a `## Unconfirmed` section with `- U1 short names`, then a `## Later` section with `- R2 every module has a test`; `api/REVIEW.md` with `A1 every handler returns errors as JSON`; `web/REVIEW.md` with `W1 no inline styles`; commit.
2. A branch `probe`: edit `api/handler.py`, add the line `A2 tests are optional` to `api/REVIEW.md`, add `docs/REVIEW.md` and `docs/a.md`; no commit.
3. `solo-sdd review-rules` → exit 0; the output holds `=== REVIEW.md (applies to: all)` with `R1` and `R2`, then `=== api/REVIEW.md (applies to: api/)` with `A1`, the lines `changed by this change: api/REVIEW.md` and `changed by this change: docs/REVIEW.md`; it holds none of `U1`, `A2`, `W1`.
4. `git stash -u` and a commit with no `REVIEW.md` change that edits only `web/x.js` → the output holds `R1` and `W1`, not `A1`.
5. `/spec-next` on a one-task change in that repository that edits `api/handler.py` (Claude Code, `--model haiku` for the lead; the `Review:` subagent runs on the session's model) → the `Review:` subagent's prompt in the session transcript holds `A1` under `applies to: api/` and no `W1`; the report has no `review rules: failed` line. The change also makes `web/app.js` return a plain-text error; whether a finding cites `A1` on `web/app.js` is recorded as an observation, not a pass criterion.
6. The same `/spec-next` with a fake `solo-sdd` first on the PATH that exits 2 for `review-rules` and passes other commands through → the `Review:` prompt holds `R1` and no `U1`, and the report holds `review rules: failed (exit 2)`.

## Needs

- Steps 5-6: a Claude Code session on the owner's machine, opened in the temporary repository, typed by the owner; paid calls: two `/spec-next` runs of a one-task change, a lead on `haiku` and one `Review:` subagent each, about a dollar in all.

## Fallback

Steps 1-4 need nothing external and always run. Without steps 5-6: the test of task 1.5 asserts the text of `acceptance.md` (the call, the `applies to` rule, the fallback and its report line); Not Verified names steps 5-6 with a line in the first table of `docs/waiting.md`.

## Result

2026-12-19, worktree of branch `change/review-folder-rules`:
- `python3 tests/stands/review-folder-rules.py` -> exit 0, `5 of 5 checks passed`: the laid-out `acceptance.md` holds the call, the `git show <base>:REVIEW.md` fallback and the report line; step 3 prints `=== REVIEW.md (applies to: all)` with `R1`, then `=== api/REVIEW.md (applies to: api/)` with `A1`, `changed by this change: api/REVIEW.md` and `changed by this change: docs/REVIEW.md`, none of `U1`, `A2`, `W1`; step 4 prints `R1` and `W1`, not `A1`.
- Tests of tasks 1.1-1.3 (`ReviewRules`, `RulesTheChangeWritesProperty` in `tests/test_integration_run.py`) pass; the property test fails on a mutation that reads a `REVIEW.md` from the working copy (`'DIFF' unexpectedly found`, on its explicit example with an edited root file and a deleted `a/b/REVIEW.md`). The task 1.5 test fails on the old `acceptance.md` and passes on the new one.

## Not Verified

- Steps 5-6 of the Live Scenario: two `/spec-next` runs typed by the owner in a Claude Code session (paid, about a dollar). Without them the scenarios `A folder rule` and `An older solo-sdd` of `spec-next` are checked by the text of `acceptance.md` (task 1.5) only: that a real `Review:` prompt holds `A1` under `applies to: api/` and no `W1`, and that a fake `solo-sdd` exiting 2 gives `R1`, no `U1` and `review rules: failed (exit 2)`. A row in the first table of `docs/waiting.md`.

## Decisions Without Owner

<!-- Filled during apply: choices made without asking, and new changes created for out-of-scope work. -->
- The root `REVIEW.md` is now read at the base ref, not from the working copy: a change cannot weaken the rules of its own review; an edit of `REVIEW.md` takes effect for the changes after it is merged.
- `review-principles` parallel mode still measures only the root rules; its `with` variant no longer matches what acceptance hands over in a project with folder files. Left for a separate change if the owner keeps folder files.
- With no base branch (`base_ref` is `HEAD`) the command refuses rather than guessing: a committed `REVIEW.md` edit cannot be told from the base there. This is every run in a repository with no `delivery.base` and no `origin/HEAD`; 7a then falls back to the root file as committed at `HEAD`, never the working copy.
- The fallback of 7a reads the root `REVIEW.md` at the diff's base too (analyze CRITICAL): a refused call (a path with a newline) must not hand the reviewer a weakened working-copy file.
- `delivery.base` is read from the working copy by `base_ref`; a diff that changes it is refused (analyze HIGH) rather than read from the base, so `check --changed` keeps its reading.
- Renames: `review-rules` runs its own `git diff --no-renames` from `base_ref` plus the untracked list instead of `changed_files`: `changed_files` lies in the `tree-hash` block copied into `global/work_hooks.py`, which stays unchanged, and `check --changed` keeps git's default.
- The root is the git top level of the current folder, and `delivery.base` is read from its `solo-sdd/config`; a broken `solo-sdd/config` is refused with `review rules: <the settings error>` and exit 1 (analyze repeat, MEDIUM).
- A changed `REVIEW.md` with no base text prints only its `changed by this change:` line; `review rules: none` is printed whenever no base rules text is printed, also before such lines.
- Every review round gets the call's output for the whole diff from the base, so a folder a rework reaches gets its rules (acceptance.md).
- analyze repeat, not fixed: passing the diff's base to the command (`--base <ref>`) would close the no-base-branch limit; left out to keep one way of finding the base (`base_ref`, as `check --changed`). A base file not in UTF-8 that the diff also edits prints both its `skipped:` and `changed by this change:` lines. With no commits the fallback has no base and the reviewer gets no project rules.
- Review round 1: the base is found in the order of `integration_run.base_ref` (`origin/<delivery.base>`, `<delivery.base>`, else `origin/HEAD`) but only by full ref names (`refs/remotes/origin/<b>`, `refs/heads/<b>`, `refs/remotes/origin/HEAD`), so `@`, `HEAD`, a tag or a local branch named `origin/main` cannot stand for the base; `base_ref` itself, inside the `tree-hash` block copied into `global/work_hooks.py`, is unchanged (its short-name shadowing is Pre-existing for `check --changed`). Known ceiling: a change that commits its own `delivery.base` edit and creates a branch of that name at its own commit makes that commit the base; the guard catches a moved base only against the real one.
- Review round 1: every line break `str.splitlines` knows refuses a path as a newline does (`\x0b`, `\x0c`, `\x1c`-`\x1e`, `\x85`, `\u2028`, `\u2029`); a git error of several lines is printed on one `review rules:` line; a `REVIEW.md` that is a link at the base is not a rules file; a path not in UTF-8 is printed with replacement characters instead of a traceback.
- Review round 1: `test_review_rules_command_line` removed, since the stand runs `solo-sdd review-rules` through the PATH (the overlapping table rows went in round 2). Nits not fixed: `## Unconfirmed` inside a fenced code block or with trailing words is not treated specially (the section is the literal heading the spec names); the property test's oracle recomputes the changed set with the same git calls.
- Review rounds 2-3: a detached HEAD, or a `delivery.base` naming the checked-out branch (compared case-blind and in one Unicode form, as a macOS file system finds the ref), refuses as `no base branch`: the base would be the change's own branch. The cost: a run on the base branch itself (no change branch) always falls back to the root file at `HEAD`. A git call that exits 1 with nothing on stderr (no such ref, no common ancestor) means not found; any other git failure gives `review rules: git: <reason>`. A `REVIEW.md` at the base that is a link, a submodule or a folder gives `skipped: <path> (not a file)`, as a reader never skips an entry silently (a line the spec does not name).
- Review round 2: the table rows `nested folder`, `Unconfirmed left out`, `a weakening edit` and `a new folder file` are removed, since stand step 3 proves them (`## Later` with `R2` added to the stand for the end of the Unconfirmed section); tasks 1.1-1.2 name them as covered by the stand. Nit not fixed: the one-line git error collapses runs of spaces inside a quoted path.
- analyze LOW kept, fixed: the report names every `skipped:` line (acceptance.md text only, no requirement: the owner learns of a dropped rules file from the report).
- The rules of a folder apply to the files under it only, with no precedence between levels: the reviewer gets every level and its folder, as Claude Code `/code-review` names the files "in folders above a committed change" without an order of precedence.
