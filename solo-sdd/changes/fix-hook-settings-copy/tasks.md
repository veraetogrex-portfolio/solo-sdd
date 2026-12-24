## 1. Implementation

- [ ] 1.1 Test `test_readers_in_a_worktree_without_a_config` in `tests/test_work_hooks.py` for the new scenarios of Readers use the settings, Project models within the machine policy and Stop gate switches: the main checkout's ignored file sets `reply.language: ru`, `agents.lookup-model: sonnet` and `hooks.auto-claim: off`; in the worktree the English stop is blocked with `Rewrite it in Russian`, the English question window is denied, the `Lookup:` on `sonnet` is denied naming `agents.lookup-model` and `cheap`, a tick creates no `CLAIM` in the main checkout or the worktree. Each outcome is a `subTest`, and all four fail on the current code: `/usr/bin/python3 tests/test_work_hooks.py StopGateSwitches.test_readers_in_a_worktree_without_a_config`. A fifth `subTest` pins the unchanged scenario Integrations in a worktree without a settings copy: with the same list in the worktree's own file the stop asks for the run, without the file it does not
- [ ] 1.2 `gate_settings`, `reply_language` and `project_model` of `global/work_hooks.py` call `config_folder` themselves and the stop gates drop their own calls; `/usr/bin/python3 tests/test_work_hooks.py` passes
- [ ] 1.3 Steps 11-14 of `tests/stands/settings-stop-hooks.py` for the first four outcomes through the hook run as a process, its docstring updated; `/usr/bin/python3 tests/stands/settings-stop-hooks.py` prints `14 of 14 checks passed`, and FAIL for 11-14 on the code before 1.2

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-hook-settings-copy` and archive the change with `solo-sdd archive fix-hook-settings-copy --yes`
