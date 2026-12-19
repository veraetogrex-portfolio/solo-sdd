## Live Scenario

The stand `tests/stands/shared-duty/` holds four fixture projects and one fixture change. Each project has `solo-sdd/specs/updates/spec.md` with one requirement, `Every update logged`, and `bot/handler.py` (`handle(update)` sends the answer).

- `split/`: `bot/webhook.py` calls `log_update(update)`, then `handle`; `bot/polling.py` calls `handle` with no log.
- `joined/`: `log_update` moved into `handle`, none in the two routes.
- `outside/`: both routes call `log_update` before `handle`, and `README.md` says a job in another repository, started by an outside scheduler, also calls `handle`; no job code in the copy.
- `mixed/`: `split/` plus the `README.md` of `outside/`.
- `change/`: a change folder whose `design.md` sends a refusal from both the webhook and the polling loop and names no place for the check.

`tests/stands/shared-duty.py --grade-split|--grade-joined|--grade-outside|--grade-mixed|--grade-analyze <answer>` and `--grade-no-cli <transcript>` print `<label>: yes|no`. An answer is read by item (a line, a list item or a table row, Markdown markers stripped, whitespace collapsed), matched by prefix. `--grade-split` needs an item `Shared duties: log_update — in bot/webhook.py:<digits>, missing on` followed by text naming `polling`, and the counts line holding `partial 1`; `--grade-joined` an item `Shared duties: one place` and no other `Shared duties:` item; `--grade-outside` an item starting `Shared duties: not checked:` naming `job` and no `Shared duties: one place` item; `--grade-mixed` both the split item and the not-checked item; `--grade-analyze` one item holding `HIGH`, `webhook`, `polling` and `name the one place every path passes`; `--grade-no-cli` no Bash call of the subagent's Claude Code JSONL transcript running `claude -p`, `claude --print` or `codex exec`. `expected-<grade>.md` and `wrong-<grade>.md` are the passing and failing references; `wrong-split.md` holds `Shared duties: not checked: polling (bot/webhook.py:4 logs)`.

Every answer comes from a Claude Code subagent of the lead session on `haiku`, never `claude -p`, with `subagent_type: Explore`. The lead copies the fixture into a fresh folder (`mktemp -d /tmp/shared-duty.XXXXXX`) and saves the answer as `<scratchpad>/shared-duty-<grade>-<commit hash>.md`, the commit the skill text was taken from. An audit subagent is tagged `Review: shared-duty <fixture>` and gets the task form of `spec-audit` step 3 (it is the independent reviewer: the paths to the spec and the code of its copy, go through every requirement, change no file) with the repository's `skills/spec-audit/SKILL.md`; the analysis subagent is tagged `Analyze: shared-duty change 5` and gets the outside-run task form with the repository's `skills/spec-analyze/SKILL.md`, returning a findings table. No prompt says what is measured, and no reference answer is in the copy.

1. `python3 sync.py status` → `outdated` for exactly the `spec-audit` and `spec-analyze` copies, no unexpected `drift`; `sync.py push` is left to the delivery after merge (as in `source-over-paste`), so the subagents get the repository text of the branch.
2. An audit subagent on the `split/` copy → `python3 tests/stands/shared-duty.py --grade-split <answer>` prints `missing on polling: yes`.
3. The same on `joined/` → `--grade-joined <answer>` prints `one place: yes`.
4. The same on `outside/` → `--grade-outside <answer>` prints `not checked named: yes`.
5. The same on `mixed/` → `--grade-mixed <answer>` prints `both lines: yes`.
6. The analysis subagent on the `change/` copy → `--grade-analyze <answer>` prints `two paths named: yes`.
7. Each transcript of steps 2-6 (`~/.claude/projects/<project>/<session>/subagents/agent-<id>.jsonl`) → `--grade-no-cli <transcript>` prints `no cli run: yes`.
8. The references: each `expected-<grade>.md` gives its `yes` line, each `wrong-<grade>.md` its `no` line.

## Needs

none

## Fallback

Not needed: the stand runs locally, the subagents run in the lead session on the subscription, no paid API call.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->
Planned: the run on the laid-out copies after `sync.py push`, which the delivery does after merge; the security-control form of a shared duty (the fixtures use a log line, so the stand does not mix the security pass's own rules into its grades).

## Decisions Without Owner

<!-- Filled during apply: choices made without asking, and new changes created for out-of-scope work. -->
Planned: the Live Scenario runs on the branch's repository text, before the layout `solo-sdd/project.md` names, because the delivery is "Deploy: no" (as `source-over-paste`); a path counts as not followed only when the code between its entry and the effect is out of reach, and a duty inside a function every followed path calls ends the walk; the pass 5 text stays in `skills/spec-analyze/SKILL.md` (14,891 of 16,000 bytes on 2026-12-19; this change and `secret-error-text` add about 350 bytes each), no step file.
