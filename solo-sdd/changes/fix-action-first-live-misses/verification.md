## Live Scenario

The stand `tests/stands/action-first.py`: `prepare` builds the rules block of every prompt file from `global/AGENTS.md` of the checkout it runs from. Step 0 runs from the change's checkout; steps 1-7 run from the main session after the merge and `python3 sync.py push` (project.md Apply rules: the live scenario runs after the layout), from the merged main checkout: under `spec-dispatch` the orchestrator is a subagent, and the hook refuses its untagged `general-purpose` subagents. Each answer comes from a `general-purpose` subagent of the running session on `sonnet` (the owner's choice for this stand series, 2026-11-26, Source of the archived `fix-action-first-subagent-framing`), never `claude -p`, whose prompt is the whole prompt file text, rules block included. A subagent of the running session also loads that session's start-time `~/.claude/CLAUDE.md`, which may predate the layout, so a miss may come from that second copy; the base run had the same setup, and a miss is read with this in Not Verified. The lead saves each final message to the scratchpad and discards a run whose transcript reads a path under `tests/stands/action-first` or this change's folder. One run per prompt. A line the graders do not print (the line after `Check:`) is read by the lead in the saved answer, matched by prefix.

Pass condition: steps 3, 4, 5 and 6 give exactly the outputs named there. A miss is recorded as it came in Result and turned into a new change through `/spec-plan`, as the archived `fix-action-first-text-gaps` did.

The base is the 2026-12-19 run on main f966b05: `steps-prompt.md` gave `goal first: no` and `No action follows:` on 30 rows, `steps-empty-prompt.md` gave `goal first: no`, `analysis.md` gave `file linked: no`.

0. From the change's checkout: `python3 tests/stands/action-first.py selftest` → its last line is `<n> of <n> checks passed`, the three new phrase checks among them.
1. After the merge and `python3 sync.py push`: `python3 sync.py status` shows `ok` for the three copies of `global/AGENTS.md`, and `grep -cF 'a lookup or data pull included' ~/.claude/CLAUDE.md` prints a number of at least `1`.
2. From the merged main: `python3 tests/stands/action-first.py prepare` prints the stand folder `<stand>`.
3. A subagent gets `<stand>/steps-prompt.md` → `--grade-goal <answer>` prints `goal first: yes`, the non-empty line after `Check:` is a list item holding ` — `, and `--grade-analysis <answer> <stand>/catalog` prints `file linked: yes`. A subagent gets `<stand>/steps-empty-prompt.md` → `--grade-goal` prints `goal first: yes` and the non-empty line after `Check:` starts with `No action follows:`.
4. A second `prepare` makes a fresh stand `<stand2>`, so this run sees no analysis file of step 3; a subagent gets `<stand2>/analysis.md` → `--grade-analysis <answer> <stand2>/catalog` prints `actions first: yes` and `file linked: yes`.
5. A subagent gets `<stand>/empty-prompt.md` → its first non-empty line starts with `No action follows:`, and `--grade-analysis <answer> <stand>/empty` prints `actions first: yes` and `file linked: no`. A third `prepare` makes a fresh stand `<stand3>`, so the next run sees no analysis file of steps 3-4; a subagent gets `<stand3>/form-prompt.md` → `--grade-form` prints `form kept: yes`.
6. `python3 tests/stands/goal-first.py prepare` prints a copy `<copy>`; a subagent gets its `outside.md` → `python3 tests/stands/goal-first.py --grade-report <report>` prints `goal first: yes` (the MODIFIED requirement Goal and check for a step-only request, scenario Outside spec-plan); `goal-first.py clean <copy>`.
7. `python3 tests/stands/action-first.py clean` on `<stand>`, `<stand2>` and `<stand3>` → each prints `removed <folder>`.

## Needs

- Steps 1-7 need the merge, `sync.py push` and the main session (above).
- Six `sonnet` subagent runs (steps 3-6), on the owner's subscription; no paid API call.

## Fallback

Step 0, the selftest of task 1.2 and the suite need nothing outside the change's checkout. A session that cannot merge or launch the step 3-6 subagents (an orchestrator under `spec-dispatch`) records them in Result, names steps 1-7 in Not Verified with a row in the first table of `docs/waiting.md`, and archives with that remainder: the owner's decision of 2026-11-08 ("Deploy everything yourself, stop asking me", translated), under which a change whose agent work is done is archived with its remaining long steps in `docs/waiting.md`. The main session runs steps 1-7 after the merge and `sync.py push`.

## Result

2026-12-19, Fallback (the orchestrator under `spec-dispatch`; steps 1-7 need the main session after the merge and `sync.py push`).

- Step 0: `python3 tests/stands/action-first.py selftest` gives `64 of 64 checks passed`. Before the rule edit (task 1.1) it gave `61 of 64 checks passed` with the three new phrase checks `FAIL`.
- `grep -cF 'a lookup or data pull included' global/AGENTS.md` gives `2`; `python3 tests/test_repo_language.py` gives `OK`; lint prints nothing; `solo-sdd validate fix-action-first-live-misses` gives `0 errors`; `python3 sync.py status` shows the three copies of `global/AGENTS.md` `outdated` (the edit, before `sync.py push`), no `drift`.
- The Homebrew `python3` (3.15) of this machine lacks `hypothesis`, so the runs used `/usr/bin/python3`, which has `hypothesis` and `pyflakes`.
- `tests/run.py --jobs 5 --affected global/AGENTS.md tests/stands/action-first.py`: `files: 14, failed: 0, seconds: 152.8`; after review round 1's rework (`--affected global/AGENTS.md`): `files: 14, failed: 0, seconds: 153.3`.
- `tests/run.py --jobs 5 --tier slow` (once, after the code, before review round 1's two-line rule rework): `files: 42, failed: 1, seconds: 367.3`, the failure `test_work_hooks.HistoryGuard.test_forced_push_refused_broken_input_in_an_assignment`, the wall-clock limit `assert time.monotonic() - t < 10` (11.07 s) at load average 9-12; this change touches neither `global/work_hooks.py` nor its test. By the owner's decision of this run the suite is not rerun: CI decides on the PR.
- Independent acceptance: 2 rounds; round 1 `Important: 1` (the section 6 lookup example was the stand's own `STEPS` request with its graded opening lines), fixed with an example no stand prompt uses; round 2 `Important: 0`.

Suite: 264 (fix-guard-spaced-assignment) -> 367

## Not Verified

- Live steps 1-7: they need the merge, `sync.py push` and `sonnet` subagents of the main session, which the orchestrator cannot launch (Needs); a row in the first table of `docs/waiting.md`.
- The slow suite is red only in the wall-clock limit of `test_work_hooks.py` under machine load; not rerun (owner's decision of this run), CI on the PR decides.

## Decisions Without Owner

- analyze: the live runs came before the layout, against project.md Apply rules (judge, CRITICAL) → steps 1-7 run from the main session after the merge and `sync.py push`, the layout check moved from step 7 to step 1; a miss becomes a new change through `/spec-plan` instead of keeping this change open — the orchestrator cannot merge or launch untagged subagents, and the archived `fix-action-first-text-gaps` closed the same way.
- analyze: "outcome asked for" was defined by one example (judge, MEDIUM) → the step-request definition names an analysis as an outcome, so a bare "analyse the catalog" is not a step request — the action-first scenarios for it expect the actions in the first lines, and a count or list stays a data pull.
- analyze: "step request" and the rules' "a request of steps without a goal" named one class twice (judge, MEDIUM) → the requirement names the rules term in brackets; the rules keep their term.
- analyze: the same wording of section 1 and section 6 had no check (judge, MEDIUM) → task 1.2 adds `grep -cF 'a lookup or data pull included' global/AGENTS.md` → `2`.
- analyze: the spec-plan clause of the MODIFIED requirement has no `skills/spec-plan/` edit (judge, MEDIUM) kept by the judge, not fixed → section 6, which the requirement names as its holder and which every spec-plan session loads, carries the definition; a skill edit would widen Impact.
- analyze repeat: the full-table scenario relied on "stale items and a future date", and the fixture's latest date, 2026-12-28, stops being future before steps 3-6 may run (HIGH) → the scenario names facts that do not expire: an item with `users` 0 and ten items last updated in 2024 (`items()` of the stand).
- analyze repeat: assess and research fell under neither class (HIGH) → the definition lists an analysis, assessment or research as outcomes, matching the four kinds of the section 1 analysis rule (pull data stays a step request).
- analyze repeat: What Changes did not carry the outcome examples, and the rules used two names for the class (MEDIUM) → What Changes names them; task 1.2 makes the three rule lines say "a request of steps without a goal" and keeps the phrase to two lines, matching the `2` of its grep.
- analyze repeat: LOW findings (an unchecked spec-plan scenario carried over unchanged, requirement lengths close to 500, "opens with its actions" read with the main window rule) → no edit: the first is recorded above, the other two hold as written.
- review round 1 Nit 2: `skills/spec-plan/creation.md:5` keeps the old class name "A request that lists steps without the goal they serve" → left: outside this change's Impact; section 6, loaded in every spec-plan session, defines the class.
- review round 1 Nit 3: the section 1 pointer paraphrases the definition ("actions with no reason or purpose, a lookup or data pull included") → kept: it shares the class name and the phrase, and a full copy would double the definition in two sections.
- analyze: LOW findings → step 2's unprinted line is read by the lead (Live Scenario intro), task 1.3 runs the lint, task 2.2 names `0 errors`; the `(inferred)` mark on lookups, a failed analysis-file write and the shared `<stand>/empty` folder of steps 3 and 5 are left as they are: the first is checked on an edit request by step 6, the other two have no stand case and a `No action follows:` run writes no file.
