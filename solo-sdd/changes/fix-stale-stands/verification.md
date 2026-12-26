## Live Scenario

1. Each kept stand, for example `/usr/bin/python3 tests/stands/ship-land.py`, exits 0 on the branch and in a fresh single-branch clone of it; the table of all eight with the summary line of each (for the deleted `change-format.py`, the tests that hold its checks) goes into Result.
2. For each repaired text stand (`test-run-budget.py`, `test-growth-brake.py`, `plan-commit-branch.py`, `integration-points.py`), in a copy of the tree without one of its texts, the stand fails and names the check.

## Needs

none

## Fallback

none needed.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

The checks of the deleted `change-format.py`, all in `tests/test_process_format.py` unless named:

| Check of the stand | Held by |
|---|---|
| 1. this repository's own process passes `validate --all` | the CI step `solo-sdd validate --all` (`.github/workflows/test.yml`) and the Checks section of `AGENTS.md` |
| 1. it runs with `PATH=/usr/bin:/bin`, no `openspec` | `Output.test_without_openspec`, `Output.test_no_external_program` |
| 1. `openspec validate` passes on the old `openspec/` tree | nothing to hold: solo-sdd no longer uses that program or that tree |
| 2. missing file; missing and empty section | `ProcessTree.test_missing_artifact`; `Sections.test_no_source`, `Sections.test_template_comment_only` |
| 2. more than 10 tasks; no Acceptance group | `Tasks.test_eleven_tasks`; `Tasks.test_no_acceptance_group` |
| 2. requirement too long; no THEN; unknown delta section; `###Requirement` | `RequirementFormat.test_long_requirement`, `test_scenario_without_then`, `test_unknown_delta_section`, `test_header_without_space` |
| 2. new capability without Purpose; change without deltas | `test_new_capability_without_purpose`; `test_change_without_deltas` |
| 2. several violations at once, one line each and the count | `RequirementFormat.test_same_verdict_as_removed_tests`, `Output.test_error_line` |
| 2. `--json` | `Output.test_json` |
| 3. `validate <one change>` | `Output.test_one_change` |
| 4. a folder without `solo-sdd/` | `Output.test_no_tree` |

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

<!-- Filled during apply: choices made without asking, and new changes created for out-of-scope work. -->
- One change for eight stands: one cause and no product code; the stands are independent files.
- `integration-points.py` joined after the plan: its step 7 has the same cause class (the text moved into a step file), the product is right.
- The requirement binds a stand a change adds or edits, not every stand at once: other stands of the tree break it today (`own-debugging.py`, `owner-traces-in-rules.py` and `slow-tests-cost.py` pin commits outside the history of main) and are named under Not Verified for a change of their own.
- analyze: 12 findings after the merge, kept 5 (one MEDIUM, four LOW), dropped 7 → the tests that hold the checks of `change-format.py` are named above, the requirement says which file instead of a place, the scenario runs the kept stands; the requirement stays in `test-budget` — the capability already holds what a test run must show, and a capability for one requirement is not worth it.
- analyze, repeat pass: 5 findings (one HIGH: no task held "a real defect is not hidden by editing the stand") → all fixed in tasks, delta and proposal.
