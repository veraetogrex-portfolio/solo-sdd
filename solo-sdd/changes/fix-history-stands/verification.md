## Live Scenario

1. For each deleted stand, a table in Result: its check, and the test that holds it or why it was only about the finished change; `git grep -l stands/<name>.py -- . ':!solo-sdd/changes'` prints nothing for its name.
2. Each kept stand exits 0 on the branch and in a fresh clone of this branch made with `git clone --no-local --single-branch`, within 60 s; Result records the seconds and the load average. No stand kept: the tests the table names pass in that clone, the counter by `/usr/bin/python3 tests/test_shared_repo.py NoCheckLost`.
3. `/usr/bin/python3 tests/run.py --jobs 3 --tier slow` exits 0, the lint of AGENTS.md prints nothing, `/usr/bin/python3 -m solo_sdd validate --all` prints `0 errors`, and `git log --oneline -1 <commit>` succeeds in that clone for every commit a kept stand of the five names.

## Needs

none

## Fallback

none needed.

## Result

2026-12-26. All five stands are deleted, none is kept. `git grep -l stands/<name>.py -- . ':!solo-sdd/changes'` prints nothing for each of the five names.

| Stand, check | Held by, or why its subject is gone |
|---|---|
| `own-debugging.py` 1-3: no tracked file names a plugin and its skill taken from commit 4c47e683, the public tree check names the README of that commit | Gone: words and a README of the tree before that change. The rule: `test_public_tree.TestScan`, `TestRealTree.test_tree_clean`, `TestSkillRefs.test_unknown_plugin`, `TestRealTree.test_referenced_skills_exist` |
| `own-debugging.py` 4: the code bug path in order, the description | `test_skill_commands.SkillCommandsTest.test_code_bug_path` |
| `own-debugging.py` 5: relay and the rules name `/debug-profile`, no plugin skill | `test_skill_commands.SkillCommandsTest.test_debugging_and_planning_by_own_skills` |
| `owner-traces-in-rules.py` 1-3: names taken from commit 51600a0e, that commit's texts are caught | Gone: names and texts of the tree before that change. The rule: `test_public_tree.TestOwnerTools.test_notes_app_in_skill_named`, `TestRealTree.test_tree_clean` |
| `owner-traces-in-rules.py` 4: `context-resume` names its sources by kind | No test held it: new `test_public_tree.TestOwnerTools.test_a_source_by_kind`; the denylisted words: `TestRealTree.test_tree_clean` |
| `slow-tests-cost.py` 1: test methods and assertions counted | `test_shared_repo.NoCheckLost`, the counter moved there; the comparison with commit 58e8dae3 is gone with that change |
| `slow-tests-cost.py` 2: touched classes at least 10% faster than on 58e8dae3 | Gone: the cost of one finished change; its helper `touched` and `test_touched_classes` went with it |
| `repo-own-format.py` 1: no `openspec/`, `validate --all` | `validate --all`: the CI step "Validate the process tree"; `openspec/` of this repository: gone with the finished import |
| `repo-own-format.py` 2: `drop-openspec` is open, the old archive is kept | Gone: that change is archived, the archive is outside git (`test_public_tree.TestRealTree.test_archive_not_tracked`) |
| `repo-own-format.py` 3: the five specs that named `openspec` that day | Gone: a list of one day; later specs name it with reason. The texts of the skills: `test_skill_commands.SkillCommandsTest.test_no_openspec_in_texts` |
| `repo-own-format.py` 4: the session context lists the changes without the import hint | `test_work_hooks.ProcessRoot.test_own_tree` |
| `vendor-to-integrations.py` 1: the same targets before and after the move | Gone: the layout before the move. The copies laid out: `test_vendor_antislop.VendorTest.test_layout_covers_copy`, `test_vendor_security_audit.SecurityAuditCopy.test_deployed_under_spec_audit_not_as_skill` |
| `vendor-to-integrations.py` 2: both bundled and enabled | `test_integrations.ExplicitEnablementBundled`; `security-audit` was missing there, added |
| `vendor-to-integrations.py` 3, 4: material by tag, disable and enable | `test_integrations.MaterialByTag`, `BundledDefaultState.test_bundled_default_state_switched_off_in_one_project` |
| `vendor-to-integrations.py` 5: the packages hold both copies, no `vendor/` | npm: `test_npm_package` (`integrations/` of `npm pack`); wheel: `test_cli.EntryPoint.test_wheel`, `security-audit` added; no `vendor/`: `test_vendor_antislop.VendorTest.test_pinned_antislop_rules_integration_description` |
| `vendor-to-integrations.py` 6: the skills call `check --point … --tag …`, name no copy path; `core.md` and `METHOD.md` | The calls and paths: no test held them, added to `test_integrations.SkillsReadRulesByPointAndTag.test_skills_read_rules_by_point_and_tag_rules_off`; `ui-check/antislop/core.md` added to `test_vendor_antislop.VendorTest.test_copy_check_layout`; `METHOD.md`: `test_vendor_security_audit` as above |

Why `vendor-to-integrations.py` ran over 100 s: its step 5 is a whole release build (`scripts/release_check.py`: sdist, wheel, npm tarball, a new venv and a new npm prefix), 70 of the 72 s of a run here at load 25 to 54; the rest takes 2 s. It also failed step 6, because the `spec-next` call had moved into the step file `acceptance.md`.

Mutations on a copy of the tree, each new check fails and the control passes: each source phrase of `context-resume` removed; the call of each of the four skills changed; each of the four copy paths written into `spec-audit`; `security-audit` with another point; `core.md` of `ui-check` renamed in `targets.json`; only `antislop` packed by `pyproject.toml`; `counts` without `assert` statements; `lost` that names nothing.

In a fresh clone (`git clone --no-local --single-branch --branch change/fix-history-stands`) `tests/test_shared_repo.py NoCheckLost` and the other tests the table names pass, `validate --all` prints `0 errors`. No stand is kept, so no commit of theirs is named.

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- analyze: the scenario of No check lost names a stand this change deletes, and "equal counts" would forbid adding assertions to edited tests -> a MODIFIED requirement for changes that lower test cost, its scenario on the counter in `tests/test_shared_repo.py`; rejected: keeping the stand only for this scenario, it needs a base commit outside main's history.
