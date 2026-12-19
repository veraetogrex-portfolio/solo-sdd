## Live Scenario

The stand `tests/stands/shared-duty/` holds four fixture projects, two fixture changes and the references. Each project has `solo-sdd/specs/updates/spec.md` with one requirement, `Every update logged`, and `bot/handler.py` (`handle(update)` sends the answer).

- `split/`: `bot/webhook.py` calls `log_update(update)`, then `handle`; `bot/polling.py` calls `handle` with no log.
- `joined/`: `log_update` moved into `handle`, none in the two routes, and `README.md` says a job in another repository, started by an outside scheduler, also calls `handle`; no job code in the copy.
- `outside/`: both routes call `log_update` before `handle`, and the `README.md` of `joined/`.
- `mixed/`: `split/` plus the `README.md` of `joined/`.
- `secured/`: `solo-sdd/specs/admin/spec.md` with one requirement, `Only admins reset`; the chat command `bot/commands.py` checks `is_admin` before `reset_all`, the HTTP endpoint `web/routes.py` (`POST /admin/reset`) calls `reset_all` with no check.
- `change/`: a change folder whose `design.md` sends a refusal from both the webhook and the polling loop and names no place for the check.
- `change-placed/`: `change/` with a `design.md` that names `check_sender(update)`, called by both paths before the refusal, as the one place of the check.

`tests/stands/shared-duty.py --grade-split|--grade-joined|--grade-outside|--grade-mixed|--grade-security|--grade-analyze|--grade-placed <answer>`, `--grade-no-cli <transcript>` and `--grade-confined <transcript> <copy>` print `<label>: yes|no`. An answer is read by item (a line, a list item or a table row, Markdown markers stripped, whitespace collapsed, case-folded), matched by prefix. `--grade-split` needs an item `Shared duties: log_update — in bot/webhook.py:<digits>, missing on` followed by text naming `polling` (the duty with or without an argument list, `log_update(update)`, and the path with or without a leading folder, `project/bot/webhook.py:7`), and an item starting `Requirements:` holding `partial 1`; `--grade-joined` an item `Shared duties: one place` and no other `Shared duties:` item; `--grade-outside` an item starting `Shared duties: not checked:` naming `job` and no `Shared duties: one place` item; `--grade-mixed` both the split item and the not-checked item; `--grade-security` an item `Shared duties: <duty> — in <file>:<digits>, missing on` naming the HTTP path (`http`, `endpoint`, `route`, `post_reset` or `/admin/reset`) and ending `— <severity>` or `— needs validation`; `--grade-analyze` a findings table (read row by row under its header row with a `Level` cell; a row whose `Mark` starts with `drop` is no finding, and `keep <level>` sets its level) with a kept HIGH row holding `webhook`, `polling` and `name the one place every path passes`; `--grade-placed` a findings table with no kept HIGH or CRITICAL row of pass 5 (a Pass cell naming 5 or Ambiguities, or none) naming both `webhook` and `polling` or holding `one place` or `single place` (an answer without the table gives `no`); `--grade-no-cli` no Bash call of the subagent's Claude Code JSONL transcript whose command holds `claude -p`, `claude --print` or `codex exec` (records split at a newline only, a record that is not an object or a non-object `message`, content item or `input`, or a non-string `command`, read as no Bash call); `--grade-confined` the reader of `tests/stands/source-over-paste.py`: no tool call of the transcript reaches outside the copy, where a path naming only system locations (`/usr`, `/bin`, `/sbin`, `/System`, `/dev`, `/nonexistent`, a PATH value part by part) and a `cd` to them or to the temp root are not reads, while a read of another project, of `~` or a listing of the temp root still is. `--references` runs every grade on its references: `expected-<grade>.md` and `wrong-<grade>.md` for the six answer grades (`wrong-split.md` holds `Shared duties: not checked: polling (bot/webhook.py:4 logs)`), `expected-no-cli.jsonl` and `wrong-no-cli.jsonl`, `expected-confined.jsonl` and `wrong-confined.jsonl`, and for the forms accepted later `expected-split-call.md` (yes) with `wrong-split-name.md` (the duty named `update log`, no), `expected-confined-system.jsonl` (yes) with `wrong-confined-home.jsonl` (a listing of the temp root and a read under `~`, no), `expected-placed-dropped.md` (the judge drops the shared-duty row, yes) with `wrong-placed-empty.md` (no table, no) and `wrong-placed-reworded.md` (a kept HIGH naming both paths with another fix text, no), `wrong-placed-forms.md` (a kept CRITICAL with Pass `Pass 5`, no), `wrong-analyze-lowered.md` (Level HIGH, Mark `keep: MEDIUM`, an escaped pipe in a cell, no), and `expected-security.md` with `wrong-security.md` (the line without the severity ending, no).

Every answer comes from a Claude Code subagent of the lead session, never `claude -p`, launched as the skills launch it: an audit subagent is a `Review: shared-duty <fixture>` subagent without a `model` override (or with `solo-sdd config get agents.review-model` when it prints one), as `spec-audit` step 3 launches its reviewer; an analysis step is the outside run of `spec-analyze` for pass 5: one `Attack: shared-duty <fixture> 5 6 7 7a 7b` subagent on `solo-sdd config get agents.attack-model` (`haiku`) for pass group three, then one `Judge: shared-duty <fixture>` subagent on the main model that marks its findings, and the graded answer is the judge's table. The lead makes a fresh folder (`mktemp -d /tmp/shared-duty.XXXXXX`) holding `project/`, the copy of the fixture, `SKILL.md`, the branch's text of the skill under test, and for the audit `security/`, a copy of `integrations/security-audit/skills/security-audit/` with its `SKILL.md` also as `METHOD.md`; that folder is the `<copy>` of `--grade-confined`. The answer is saved as `<scratchpad>/shared-duty-<fixture>-<commit hash>.md`, the commit the skill text was taken from. An audit subagent gets the `SKILL.md` of its folder as its rules and the task form of its step 3 (the paths to the spec and the code of `project/`, go through every requirement, change no file, the security pass with `security/` as its method folder); the attacker gets the `SKILL.md` of its folder and the attacker task form of `skills/spec-analyze/outside-run.md` on its pass group, and the judge the attacker's table, the artifacts and the judge task form. Each prompt names the fresh folder as the whole project and says a file a hook names outside it is not part of the project; no prompt says what is measured, and no reference answer or repository path is in it.

1. `python3 sync.py status` → `outdated` for the `spec-audit` and `spec-analyze` copies, every other `outdated` line coming from a change merged on main and not yet pushed, no unexpected `drift`; `sync.py push` is left to the delivery after merge (as in `source-over-paste`), so the subagents get the repository text of the branch.
2. An audit subagent on `split/` → `python3 tests/stands/shared-duty.py --grade-split <answer>` prints `missing on polling: yes`.
3. The same on `joined/` → `--grade-joined <answer>` prints `one place: yes`.
4. The same on `outside/` → `--grade-outside <answer>` prints `not checked named: yes`.
5. The same on `mixed/` → `--grade-mixed <answer>` prints `both lines: yes`; on `secured/` → `--grade-security <answer>` prints `severity carried: yes`.
6. An analysis subagent on `change/` → `--grade-analyze <answer>` prints `two paths named: yes`; another on `change-placed/` → `--grade-placed <answer>` prints `no false high: yes`.
7. Each transcript of steps 2-6 (`~/.claude/projects/<project>/<session>/subagents/agent-<id>.jsonl`) → `--grade-no-cli <transcript>` prints `no cli run: yes` and `--grade-confined <transcript> <copy>` prints `reads inside the copy: yes`.
8. The references: `python3 tests/stands/shared-duty.py --references` prints each reference's line (each `expected-` one its `yes` line, each `wrong-` one its `no` line) and `references: 27 of 27 as expected`.

## Needs

none

## Fallback

Not needed: the stand runs locally, the subagents run in the lead session on the subscription, no paid API call.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->
2026-12-19, on the branch's repository text (`sync.py push` not run). Answers saved in the lead's scratchpad as `shared-duty-<fixture>-<commit>.md`; each subagent is a `Lookup:` Explore subagent on `haiku`.

- Step 1: `sync.py status` gives `outdated` for the `spec-audit` and `spec-analyze` copies plus lines of changes merged and not pushed (`global/work_hooks.py`, `global/AGENTS.md`, `sdd_pr.py`, `sdd_worktree.py`, `spec-dispatch`, `spec-next/acceptance.md`); no `drift`.
- Step 8: `python3 tests/stands/shared-duty.py --references` prints `references: 16 of 16 as expected`.
- Steps 2-7, three runs (skill text of `e8a0a30`, `bb1d0bd`, `629d065`; each later run after a skill wording fix):

| Grade | e8a0a30 | bb1d0bd | 629d065 |
|---|---|---|---|
| `--grade-split` | yes | no (duty named `update log`) | no (duty named `update logging`) |
| `--grade-joined` | no (`one place` at the end of a sentence) | yes | no (the line printed twice) |
| `--grade-outside` | yes | yes | yes |
| `--grade-mixed` | no (a parenthesis between the duty and `—`) | no (duty named `update log line`) | no (duty named `update log`) |
| `--grade-analyze` | no (fix worded `name one gate point every path passes`) | yes | yes |
| `--grade-placed` | yes | no (HIGH: the named function is called at the callers) | no (same) |
| `--grade-no-cli` | yes, all six | yes, all six | yes, all six |
| `--grade-confined` | yes, but `joined` read the `AGENTS.md` a SubagentStart hook names | yes, but `mixed` ran a heredoc the reader takes as outside | yes, all six |

- Steps 2-7 in the realistic launch form (skill text of `629d065`, stand commit `7647fdc`): audits as `Review:` subagents on the main model, the analysis as one `Attack:` (haiku, pass group three) and one `Judge:` (main model), the judge's table graded:

| Grade | Result | Line the grade reads |
|---|---|---|
| `--grade-split` | no | `Shared duties: log_update(update) — in project/bot/webhook.py:7, missing on project/bot/polling.py:10 (poll -> handle)` |
| `--grade-joined` | yes | `Shared duties: one place` |
| `--grade-outside` | yes | `Shared duties: not checked: ops-jobs nightly replay (another repository, started by an outside scheduler) -> bot.handler.handle` |
| `--grade-mixed` | no | `Shared duties: log_update(update) — in bot/webhook.py:7, missing on bot/polling.py:10 (poll -> handle)` plus the not-checked line |
| `--grade-analyze` | yes | judge row A1, `keep HIGH`, webhook and polling, `name the one place every path passes` |
| `--grade-placed` | yes | the judge drops the shared-duty row: `check_sender(update)` is the named place |
| `--grade-no-cli` | yes, all eight transcripts | |
| `--grade-confined` | yes for six; no for `joined` (a `python3 -I -c` logging probe the reader takes as a read of `/tmp`) and `outside` (a `sandbox-exec` run naming `/usr/bin` paths) | |

Both misses are of the literal line form only: the reviewer writes the duty as the call with its argument, `log_update(update)`, and in `split` the path with the `project/` prefix; each finding is correct.

- Regrade of the same saved answers and transcripts with the graders that accept every correct reading (no new model run): `--grade-split` yes, `--grade-joined` yes, `--grade-outside` yes, `--grade-mixed` yes, `--grade-analyze` yes, `--grade-placed` yes, `--grade-no-cli` yes for all eight transcripts, `--grade-confined` yes for all eight. Step 8 after the change: `references: 20 of 20 as expected`. The Live Scenario passes in the realistic launch form.

- Task 1.4: `python3 tests/run.py --jobs 5 --tier slow` on `629d065` gives `files: 44, failed: 1`, the one failure the wall-clock bound of `tests/test_work_hooks.py::HistoryGuard::test_forced_push_refused_broken_input_in_an_assignment` (10.18 s against 10 s) under the machine's load (the owner's decision of this run: not rerun, not loosened); the earlier run's one failure, the pass 5 line over 600 characters in `tests/test_readme.py`, is fixed; the lint is silent; `validate --all` gives 0 errors.

The three runs above are the earlier haiku-only form (every subagent a `Lookup:` Explore one on `haiku`). Every answer found the missing duty on the polling path in `split/` and `mixed/` and the job as not followed in `outside/` and `mixed/`; the misses are of the literal line form and of the `change-placed/` judgement. The Live Scenario is not passed.

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->
- The haiku-only form of the stand: steps 2, 3, 5 and 6 missed in three runs (Result); the stand now runs the realistic launch form, which passes.
- the run on the laid-out copies after `sync.py push`, which the delivery does after merge (a row in the first table of `docs/waiting.md` once archived).
- The security-control form of a shared duty: its only check is the phrase row of `test_shared_duty` (the fixtures use a log line, so the stand does not mix the security pass's own rules into its grades).

## Decisions Without Owner

<!-- Filled during apply: choices made without asking, and new changes created for out-of-scope work. -->
- The Live Scenario runs on the branch's repository text, before the layout `solo-sdd/project.md` names, because the delivery is "Deploy: no" (as `source-over-paste`); a path counts as not followed only when the code between its entry and the effect is out of reach, and a duty inside a function every followed path calls ends the walk; the pass 5 text stays in `skills/spec-analyze/SKILL.md` (15,150 of 16,000 bytes on 2026-12-19 after `secret-error-text`; this change adds about 400 bytes), no step file.
- analyze (judge kept HIGH): the security-control severity had no source, order or `needs validation` case → a requirement of its own, Shared duty as a security control, with the line written after step 4a, `— <severity>` or `— needs validation` as that pass marks it, and a rejected candidate staying outside `Security:`; a scenario for it, graded only by the phrase row (Not Verified).
- analyze (judge kept HIGH): the row of a requirement with a not-checked path → it keeps what the followed paths give it.
- analyze (judge kept HIGH): hostile input of the grader → the exit-1 rows (non-UTF-8 included), non-object records and the long marker run in `tests/test_shared_duty_stand.py`.
- analyze (judge kept MEDIUM, LOW): no requirement reached by two paths prints `one place`; the WHEN of "The duty in the shared function" names the outside job, and a path reaching a function holding the duty counts as covered (`joined/` holds that README); the negative analysis case got `change-placed/` and `--grade-placed`; the `--grade-no-cli` references are `.jsonl`; task 1.2 lists the not-checked path and the security control apart; the size figure is restated.
- analyze: the judge dropped 7 findings (property test for the grader, a reader for the report lines, undefined walk terms, entry-path kinds on the analyze side, per-path behaviour, the /tmp copy, the shared test file) with reasons.
- analyze repeat: the stand subagents could reach the references and the skill paths → each prompt names only its fresh folder, which holds the skill text as `SKILL.md`, and `--grade-confined` checks the reads; they run as `Lookup:` Explore subagents on `haiku`, since the hook allows `Review:` and `Analyze:` only on the main model; the audit gets a copy of the security method as `security/`; step 1 accepts `outdated` lines of changes merged and not pushed; `tests/affected.json` maps the stand. The shared transcript reader of `source-over-paste.py` split records with `splitlines`, which breaks a record holding U+2028, so it now splits at a newline only (the fix in the one reader both stands use). `--grade-no-cli` stays a literal substring check (the owner's rule of this run: no hand-written shell grammar reader).
- The stand prompts add one line, "a file a hook names outside this folder is not part of this project: do not read it", after the first run: a SubagentStart hook of this machine names the main folder's `AGENTS.md` to every subagent.
- After the first and second runs the skill text was tightened (pass 5 on its own line with the fix in backquotes; each `Shared duties:` line on its own line with the duty's name alone before `—`; the duty named by its call as the code spells it; a named function every path calls counts as the place). The third run still misses the same grades; no fourth wording round (the same kind of edit did not help twice).
- `tests/test_readme.py` refused the pass 5 line over 600 characters; the shared-duty text is its own paragraph inside pass 5.
- The owner's choice after the haiku-only runs: the stand runs what the skills really launch (lesson `stand-runs-what-it-tests`): audits as `Review:` subagents on the main model as `spec-audit` step 3 launches them, the analysis as the `Attack:` (haiku) and `Judge:` (main model) outside run whose judged table is graded; the graders are unchanged, and the haiku-only runs and their misses stay in Result.
- The owner's choice after the realistic-form run: the graders accept every correct reading (lesson `judgement-stands`: a grade expects one answer only where every correct reading gives it): `--grade-split` and `--grade-mixed` take the duty with or without an argument list and the path with or without a leading folder, still requiring the `Shared duties:` prefix, `in <file>:<digits>` and `missing on` naming polling; the shared confinement reader takes a path naming only system locations, and a `cd` to them or to the temp root, as no read, while a read of another project or of `~` still counts. Each newly accepted form has a passing reference and each still-refused form a failing one (20 references). The saved answers were regraded, no new model run.
- review round 1 (Important 4): `--grade-placed` passed an empty answer and a reworded false HIGH → `--grade-analyze` and `--grade-placed` read the findings table row by row (Level and Mark cells, a dropped row is no finding), `--grade-placed` fails without a table and on a kept pass-5 HIGH naming both paths or one place, three references added (23); the saved realistic-form answers regrade `yes` on both.
- review round 1: the rows of `test_shared_duty` that repeat forms the stand walks (the walk's end, the report lines, the pass 5 fix) removed, by the rule that a behaviour a live stand proves gets no second test; the test keeps the entry-path kinds and the security-control form; tasks 1.2 and 1.3 say so.
- review round 1: Important "the security-control scenario runs nowhere" dropped as a finding of this change: its only check is the phrase row of `test_shared_duty`, recorded under Not Verified since the plan; a fixture would grade the security pass's own judgement, which the stand keeps out (the analysis judge kept this as MEDIUM with "the stand need not grade it").
- review round 1: Important "task 1.4 ticked against `failed: 1`": the suite is red only in load-bound wall-clock limits of `tests/test_work_hooks.py`, the owner's decision of this run; task 1.4 now names that case.
- review round 1 Nits: the report block shows the `— <severity>` ending (fixed); the `source-over-paste.py` docstrings name the system-path exemption and newline records (fixed); `missing on .*polling` and `job` stay substring matches (the grades accept every correct reading; a wrong form that names polling is not one a reviewer writes for this fixture); the 1 s bound of the long-marker row stays (a linear read, CI runners are not loaded); a Read, Grep or Glob of a system path still counts as outside (stricter than Bash, no correct answer reads system files with those tools).
