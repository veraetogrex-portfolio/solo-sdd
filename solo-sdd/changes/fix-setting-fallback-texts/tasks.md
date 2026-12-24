## 1. Implementation

- [x] 1.1 In `tests/test_skill_commands.py`: a test for Requirement Default only without the command or the tree and a row for the refused write of Working copy values in the settings; the assertions of `test_interface_settings_in_skills` and `test_working_copy_settings_in_skills` that hold "no `solo-sdd/` tree, no command or a failed call" flip to the new rule by these requirements; the mode of Project rules in config; a broken settings file in `test_a_light_prefix_with_pattern_characters` for Requirement Light count after a failed call, and an assertion on what each of the three skills does with the error; an assertion that the `setting-sources` section of `LESSONS.md` does not send a failed call to the default. They fail on the current text: `/usr/bin/python3 tests/test_skill_commands.py`
- [x] 1.2 Edit the six places, the three count commands with their outcome after a failure (the older `git log --grep` form only for a prefix read as `light:`) and `skills/spec-plan/SKILL.md` step 1 (the mode from `solo-sdd config get project.stage`; `SKILL.md` files within their budget), and the `setting-sources` full text of `LESSONS.md`; `/usr/bin/python3 tests/test_skill_commands.py` and `/usr/bin/python3 tests/test_readme.py` pass

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-setting-fallback-texts` and archive the change with `solo-sdd archive fix-setting-fallback-texts --yes`
