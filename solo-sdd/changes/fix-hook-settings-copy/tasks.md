## 1. Implementation

- [ ] 1.1 Rows in `tests/test_work_hooks.py` for Requirement Readers use the settings: a worktree without `solo-sdd/config`, the main folder setting the reply language, the project models and the auto-claim; each reader follows the main folder. They fail on the current code: `python3 tests/test_work_hooks.py`
- [ ] 1.2 Route the settings readers at `global/work_hooks.py` auto-claim, project models and reply language through `config_folder`; `python3 tests/test_work_hooks.py` passes

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-hook-settings-copy` and archive the change with `solo-sdd archive fix-hook-settings-copy --yes`
