# Proposal

## Why

Reproduction: the stand `tests/stands/action-first.py`, prompt `steps-prompt.md` ("count the rows of catalog.db and list the five oldest items", no reason, the stand catalog of 30 rows with an item no one uses, `users` 0, and ten items last updated in 2024), each answer from a `sonnet` subagent whose prompt is the whole prompt file. Expected (action-first, scenarios A step-only analysis and A row count on a full table): the `Goal:` and `Check:` lines first, then action items holding ` — `, and the analysis file linked. Got, on main with the current `global/AGENTS.md` (unchanged since #127), four runs out of four miss one half:

| Run | `Goal:` and `Check:` first | Next line |
|---|---|---|
| 2026-12-19, f966b05 | no | action items |
| 2026-12-23 morning, 7bdaa4ea | no | action items, file linked |
| 2026-12-23, e9079941, run 1 | yes | `No action follows: all 30 rows of items were read, the five oldest are listed below, and nothing in them needs a change.` |
| 2026-12-23, e9079941, run 2 | yes | `No action follows: all 30 rows were read and the five oldest rows have valid dates and prices, nothing in them needs a change.` |

The working example: the same request on the empty catalog (`steps-empty-prompt.md`) gives `Goal:`, `Check:`, then `No action follows:` with the reason "0 rows" (2026-12-19 and 2026-12-23).

Cause: `global/AGENTS.md:19`, the section 1 rule for the result of an analysis or data pull. It states the step-request order only inside a parenthesis of its first clause ("for a request of steps without a goal, counted after the `Goal:` and `Check:` lines, which come first, …"), and it allows `No action follows:` for "rows checked and needing no change" without saying what in the data needs a change. So an agent reads the lookup in one of two frames: as an analysis (actions, the parenthesis skipped: the first two runs) or as a step request (`Goal:` and `Check:`, then the steps done and "nothing in them needs a change" on rows no one uses or no one updated in two years: the last two). On the empty catalog both frames give the same answer, which is why it passes.

The owner decided the expected answer on 2026-12-23 (Source): such rows always give actions.

## What Changes

- `global/AGENTS.md:19`: the step-request order becomes the rule's first sentence of its own: for a data pull or lookup that is a request of steps without a goal, the answer opens with the `Goal:` and `Check:` lines and the actions or the `No action follows:` line right after them, also for a lookup with nothing to fix, and the 5-line windows count the lines after them; the parenthesis goes.
- The same rule: rows the data shows unused, stale or wrong (no users, no update in a year, an impossible value) give one to three actions, rows with the same problem in one action; `No action follows:` for checked rows holds only when no row is such.
- `tests/stands/action-first.py`: one selftest phrase per edit, each absent from today's rules, and the phrase of the removed parenthesis replaced by its new wording.

## Capabilities

### New Capabilities

### Modified Capabilities
- `action-first`: MODIFIED requirements Goal lines before the actions (its own sentence) and A lookup with data gives actions (what needs a change, a five-run scenario).

## Impact

- `global/AGENTS.md`
- `tests/stands/action-first.py`

## Out of Scope

- Section 6 (the step-request definition and its `Goal:`/`Check:` lines) and `tests/stands/goal-first.py`: section 6 is not edited, and the goal-first runs passed on 2026-12-23.
- Analysis requests that name an outcome (`analysis.md`, `empty-prompt.md`, `form-prompt.md`): they passed on 2026-12-23; the Live Scenario reruns them once to see they still do.
- Thresholds of staleness per data kind: "a year" holds for the rule; a project with other data sets its own in its rules.

## Depends On

none

## Source

The owner, 2026-12-23, answering "What should the agent answer on a plain lookup without a goal (count the rows and show the 5 oldest) when the data holds suspicious rows?" (translated from Russian): "Always actions", the option "`Goal:`/`Check:` first, then action items whenever the data holds unused or stale rows; the rules get a definition of what needs a change".
