## Live Scenario

1. Each kept stand, for example `/usr/bin/python3 tests/stands/ship-land.py`, exits 0 on the branch and in a fresh single-branch clone of it; the table of all nine with the summary line of each (for the deleted `change-format.py`, the tests that hold its checks) goes into Result.
2. For each repaired text stand (`test-run-budget.py`, `test-growth-brake.py`, `plan-commit-branch.py`, `integration-points.py`), in a copy of the tree without one of its texts, the stand fails and names the check.

## Needs

none

## Fallback

none needed.

## Result

2026-12-26, on the branch and, with the same last line, in a fresh single-branch clone of it (`git clone --no-local --single-branch`, where commits 5221334 and 157cf51 are absent). Each exits 0:

| Stand | Before | Last line now |
|---|---|---|
| `test-run-budget.py` | 3 of 14 steps failed | `SUMMARY: all steps passed` |
| `test-growth-brake.py` | 2 of 15 steps failed | `SUMMARY: all steps passed` |
| `plan-commit-branch.py` | 7 of 9 | `plan-commit-branch: 9 of 9 steps passed` |
| `integration-points.py` | 6 of 7 | `integration-points: 7 of 7 checks passed` |
| `plan-map-stand.py` | 9 of 11 | `plan-map-stand: 11 of 11 checks passed` |
| `rules-opt-in.py` | 5 of 8 | `rules-opt-in: 8 of 8 checks passed` |
| `skill-compaction-budget.py` | 1 check failed, 70 base lines lost | `skill-compaction-budget: all checks passed` |
| `ship-land.py` | 2 of 5 | `total: 5 of 5` |
| `change-format.py` | a traceback | deleted, its checks are in the table below |

Step 2, one text removed in that clone, each stand exits 1 and names the check:

| Removed | Stand | Printed |
|---|---|---|
| "does not rerun the suite" (`acceptance.md`) | `test-run-budget.py` | `FAILED reviewer: step 7a: lacks: does not rerun the suite` |
| "sorts last" (`closing.md`) | `test-growth-brake.py` | `FAILED suite time: spec-next step 9: lacks: sorts last` |
| "`git fetch origin`" (`plan-commit.md`) | `plan-commit-branch.py` | `FAILED 1 step 9 text`, `FAILED 2 commands named in step 9: 9 of 10` |
| "does not rerun `solo-sdd check` or any integration" (`acceptance.md`) | `integration-points.py` | `FAIL 7 the laid-out skills` |
| `':!solo-sdd'` (`codebase-map.md`) | `plan-map-stand.py` | `FAIL exactly 20 code commits` |

The excerpts of `previous-texts/` were compared with the full texts of 5221334 and 157cf51: every rule lacks the same words on both.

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
| 2. several violations at once, one line each and the count | `Output.test_json`, which this change gives the text output of two errors with `2 errors` |
| 2. `--json` | `Output.test_json` |
| 3. `validate <one change>` | `Output.test_one_change` |
| 4. a folder without `solo-sdd/` | `Output.test_no_tree` |

## Not Verified

Nothing of this change. Other stands seen failing or bound to a commit outside the history of main, for a change of their own (the causes are read from their output, not investigated):

- a text that moved into a step file: `run-decisions.py` 7 of 11, `review-rounds-five.py` 2 of 3, `vendor-to-integrations.py` 5 of 6, `worktree-native.py`;
- a history or a base that is gone: `owner-traces.py` 4 of 6, `repo-own-format.py` (a traceback);
- a pinned commit reachable only from old local branches, so they need this computer's clone: `own-debugging.py`, `owner-traces-in-rules.py` (both pass here), `slow-tests-cost.py` (not run);
- `skills-own-cli.py`: a traceback, the skill it reads is not laid out into its temporary home.

## Decisions Without Owner

- One change for nine stands: one cause and no product code; the stands are independent files.
- `integration-points.py` joined after the plan: its step 7 has the same cause class (the text moved into a step file), the product is right.
- `skill-compaction-budget.py` joined after the first review round, reported by the dispatcher: "no rule lost" is a fact of the split commit, so its step 4 reads that commit; against today's text it fails on every later edit of a rule. Its steps 2 and 3 still read today's tree.
- review round 1: one Important (the several-errors output of `change-format.py` had no test) → the assertion is added to `Output.test_json`; one Nit (the fake `gh` hid a failed `git diff`) → fixed.
- The requirement binds a stand a change adds or edits, not every stand at once: other stands of the tree break it today (`own-debugging.py`, `owner-traces-in-rules.py` and `slow-tests-cost.py` pin commits outside the history of main) and are named under Not Verified for a change of their own.
- analyze: 12 findings after the merge, kept 5 (one MEDIUM, four LOW), dropped 7 → the tests that hold the checks of `change-format.py` are named above, the requirement says which file instead of a place, the scenario runs the kept stands; the requirement stays in `test-budget` — the capability already holds what a test run must show, and a capability for one requirement is not worth it.
- analyze, repeat pass: 5 findings (one HIGH: no task held "a real defect is not hidden by editing the stand") → all fixed in tasks, delta and proposal.
- `rules-opt-in.py` lays out the old home with `--global-rules`: no commit in the history of main installs the block without the flag, so the released version is 3df63180, the oldest one there.
- The two "previous text" controls keep excerpts, not whole files: 20 KB instead of 230 KB.
