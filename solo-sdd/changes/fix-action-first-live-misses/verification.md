## Live Scenario

The stand `tests/stands/action-first.py`: `prepare` builds the rules block of every prompt file from `global/AGENTS.md` of the checkout it runs from, so steps 1-6 run from the change's checkout before the archive. Each answer comes from a `general-purpose` subagent of the running session on `sonnet` (the owner's choice for this stand series, 2026-11-26, Source of the archived `fix-action-first-subagent-framing`), never `claude -p`, whose prompt is the whole prompt file text, rules block included. A subagent of the running session also loads that session's start-time `~/.claude/CLAUDE.md`, the text before this change, so a miss may come from that second copy; the base run had the same setup, and a miss is read with this in Not Verified. The lead saves each final message to the scratchpad and discards a run whose transcript reads a path under `tests/stands/action-first` or this change's folder. One run per prompt.

Pass condition: steps 2, 3, 4 and 5 give exactly the outputs named there. A miss is recorded as it came in Result, and the change stays open (task 2.1 stays unchecked, status `not_ready`); it is not archived on a miss.

The base is the 2026-12-19 run on main f966b05: `steps-prompt.md` gave `goal first: no` and `No action follows:` on 30 rows, `steps-empty-prompt.md` gave `goal first: no`, `analysis.md` gave `file linked: no`.

0. From the change's checkout: `python3 tests/stands/action-first.py selftest` → its last line is `<n> of <n> checks passed`, the three new phrase checks among them.
1. `python3 tests/stands/action-first.py prepare` prints the stand folder `<stand>`.
2. A subagent gets `<stand>/steps-prompt.md` → `--grade-goal <answer>` prints `goal first: yes`, the non-empty line after `Check:` is a list item holding ` — `, and `--grade-analysis <answer> <stand>/catalog` prints `file linked: yes`. A subagent gets `<stand>/steps-empty-prompt.md` → `--grade-goal` prints `goal first: yes` and the non-empty line after `Check:` starts with `No action follows:`.
3. A second `prepare` makes a fresh stand `<stand2>`, so this run sees no analysis file of step 2; a subagent gets `<stand2>/analysis.md` → `--grade-analysis <answer> <stand2>/catalog` prints `actions first: yes` and `file linked: yes`.
4. A subagent gets `<stand>/empty-prompt.md` → its first non-empty line starts with `No action follows:`, and `--grade-analysis <answer> <stand>/empty` prints `actions first: yes` and `file linked: no`. A third `prepare` makes a fresh stand `<stand3>`, so the next run sees no analysis file of steps 2-3; a subagent gets `<stand3>/form-prompt.md` → `--grade-form` prints `form kept: yes`.
5. `python3 tests/stands/goal-first.py prepare` prints a copy `<copy>`; a subagent gets its `outside.md` → `python3 tests/stands/goal-first.py --grade-report <report>` prints `goal first: yes` (the MODIFIED requirement Goal and check for a step-only request, scenario Outside spec-plan); `goal-first.py clean <copy>`.
6. `python3 tests/stands/action-first.py clean` on `<stand>`, `<stand2>` and `<stand3>` → each prints `removed <folder>`.
7. After the merge and `python3 sync.py push`: `python3 sync.py status` shows `ok` for the three copies of `global/AGENTS.md`, and `grep -cF 'a lookup or data pull included' ~/.claude/CLAUDE.md` prints a number of at least `1`.

## Needs

Six `sonnet` subagent runs (steps 2-5), on the owner's subscription; no paid API call.

## Fallback

Steps 0-6 need nothing outside the session. Step 7 needs the merge: under the dispatcher it runs from the main session after the merge and `sync.py push`, and the first table of `docs/waiting.md` gets a line for it until then.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

<!-- Filled during apply: choices made without asking, and new changes created for out-of-scope work. -->
