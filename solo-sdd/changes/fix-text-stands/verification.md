## Live Scenario

1. `/usr/bin/python3 tests/stands/run-decisions.py` and each other kept stand exit 0 on the branch and in a fresh clone made with `git clone --no-local --single-branch --branch change/fix-text-stands <worktree> <folder>`; a table of the five with the summary line before and after goes into Result. Each kept stand also exits 0 with `PATH=/usr/bin:/bin`.
2. For each repaired stand, in a copy of the tree without one of the texts it looks for, the stand fails and names the check; Result records the removed text and the failed check per stand.
3. For each deleted stand, a table of its checks and the tests that hold them, or why a check has no subject any more, goes into Result, and `git grep -l stands/<name>.py -- . ':!solo-sdd/changes'` prints nothing.

## Needs

none

## Fallback

none needed.

## Result

2026-12-26. Two stands are repaired, three deleted.

| Stand | Before (addb1f71) | After |
|---|---|---|
| `run-decisions.py` | `run-decisions: 7 of 11 checks passed`, exit 1 | `run-decisions: 11 of 11 checks passed`, exit 0 |
| `skills-own-cli.py` | step 1 failed, then a traceback on `spec-plan/SKILL.md` | `summary: all steps passed`, exit 0 |
| `review-rounds-five.py` | `2 of 3 checks passed` | deleted |
| `worktree-native.py` | `total: there are mismatches` | deleted |
| `owner-traces.py` | `total: 4 of 6` | deleted |

Step 1. Both kept stands exit 0 on the branch and in a single-branch clone of it, each with the usual `PATH` and with `PATH=/usr/bin:/bin`.

Step 2, in a copy of the clone each:

| Stand | Removed text | Failed check |
|---|---|---|
| `run-decisions.py` | `marker kept — no key` in `skills/spec-dispatch/questions.md` | `answers: written before the recalculation, with the key, under the run's heading`, 10 of 11, exit 1 |
| `skills-own-cli.py` | `Specs: none` in `skills/spec-plan/SKILL.md` | `2 rules in deployed spec-plan` and `1 test_skill_commands`, exit 1 |

Step 3. `git grep -l stands/<name>.py -- . ':!solo-sdd/changes'` prints nothing for the three deleted names.

| Stand, check | Held by, or why its subject is gone |
|---|---|
| `review-rounds-five.py`: `sync.py push` into an empty home exits 0 | `test_cli` `test_clean_home_without_openspec` (this tree, every target exists), `test_sync.SyncTest.test_push_creates_then_updates_outdated` |
| `review-rounds-five.py`: the laid-out `spec-next` and `ALGORITHM.md` are the tree's texts | The copy equals its source: `test_sync.SyncTest.test_push_creates_then_updates_outdated` |
| `review-rounds-five.py`: default 5 and the extra round in both texts | `test_skill_commands.SkillCommandsTest.test_review_rounds_and_extra_round_for_fix_findings` |
| `worktree-native.py`: the seven `guard` cases | `test_work_hooks.Boundaries.test_worktree_commands`, all seven |
| `worktree-native.py`: `project-init` has one shell command for `.gitignore` | Gone: `solo-sdd ignore --write` took its place, `test_skill_commands.ProjectInitIgnore.test_built_in_worktree_folder_ignored` |
| `worktree-native.py`: the line is added after a last line without a line ending, once on a repeat, not next to a `.claude/` rule, and into a new file | `test_cli.IgnoreCommandProperty.test_ignore_command_property` (last line ending on and off), `test_init.WorktreeFolderIgnored` (`test_no_line_then_a_repeat`, `test_the_rule_already_exists_as_another_line`), `test_cli.ProcessPathsStayTrackedProperty` (no file before) |
| `owner-traces.py` 1: the texts before its change name personal skills | Gone: the tree before a finished change. The rule: `test_public_tree` `test_unknown_plugin`, `test_bullet_outside_list_not_optional` |
| `owner-traces.py` 2: every skill the deployed texts name exists; no personal skill deployed | `test_public_tree.TestRealTree` `test_referenced_skills_exist`, `test_only_installable_code` |
| `owner-traces.py` 3: `copy-check` on other languages | No test held it: new `test_skill_commands.SkillCommandsTest.test_copy_check_other_languages` |
| `owner-traces.py` 4: `debug-profile` has its own steps, no plugin skill | The steps: new `test_skill_commands.SkillCommandsTest.test_own_diagnosis_steps`; no plugin skill: `test_debugging_and_planning_by_own_skills` |
| `owner-traces.py` 5: no `the owner` in the texts | Gone: no main spec forbids the words, see Decisions Without Owner |
| `owner-traces.py` 5: no `Desktop` in the hooks | `test_public_tree.TestRealTree.test_tree_clean`: the owner's clone path in `global/`, as `public-tree` "Owner clone path traces" words it; no requirement forbids the bare word `Desktop` |

## Not Verified

nothing

## Decisions Without Owner

- analyze: no task named the reader of the skill texts -> 1.1 and 1.2 name the requirement and `tests/skill_text.py`: a new hard-coded place would pass otherwise.
- analyze: "decided from the main specs" named no spec -> 1.2 names the requirements of `skill-commands` and `public-tree` that decide: no main spec forbids the words `the owner` themselves.
- analyze: the clone's branch and the text removed per stand were not named -> steps 1 and 2 of the Live Scenario say them.
- analyze: `owner-traces.py` step 1 has no base in a single-branch clone -> 1.2 drops step 1.
- analyze (repeat): the cause of `skills-own-cli.py` was misnamed -> Why names the detection of Claude Code by `PATH` or `~/.claude`; kept stands make `.claude`, and step 1 runs them with a short `PATH` too.
- analyze (repeat): a check without a subject had no rule -> the proposal, 1.1, 1.2 and step 3 say it goes with the reason, and a check no test holds moves into a test.
- analyze (repeat, LOW): Out of Scope does not name the six other changes of the plan -> not changed: no path is shared.
- apply: the `the owner` lines are allowed wording, not a defect: `public-tree` "No owner traces" forbids home paths, clone paths, session ids and the local denylist, "Rules name no owner tools" forbids tool names, and main specs of later changes use the words themselves. The check of the words goes.
- apply: the hint line of `skills-own-cli.py` is not a defect: step 1 failed on the number of laid-out texts, not on the line. No stand showed a product defect, so no new change is made.
- apply: `skills-own-cli.py` is kept, not deleted: no test holds a change that goes from `solo-sdd new` through the filled scaffold to `archive`. `run-decisions.py` is kept: no test holds the run decisions texts.
- apply: step 1 of `skills-own-cli.py` now also reads the laid-out step files, 35 texts instead of the `SKILL.md` files alone.
- review round 1, no Important. Nit 1: the wider word `Desktop` of the old stand has no requirement -> said in the table. Nit 2: the new test pinned six steps -> at least three. Nit 3: the floor of 20 texts counted step files too -> it counts `SKILL.md` files, and step 1 requires install code 0.
- review round 1, Pre-existing, left: `test_public_tree.py` reads skill references and citations only in `SKILL.md`, not in the step files; `public-tree` says `SKILL.md` too, so it is separate work. The global rules are opt-in and not laid out in `skills-own-cli.py`; `test_no_openspec_in_texts`, which it runs, reads their source.
