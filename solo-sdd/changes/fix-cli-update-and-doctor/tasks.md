## 1. Implementation

- [ ] 1.1 Rows in `tests/test_cli.py` for Requirements Status and update, Doctor rules size, Doctor setup checks, Doctor hook errors and Process guard connected, one per reproduction item. They fail on the current code: `SOLO_SDD_TESTS=slow python3 -m unittest test_cli` from `tests/`
- [ ] 1.2 Print the upgrade line in `update` of `solo_sdd/cli.py` also when the deployment raises; add the missing-script prelude to `GUARD` of `solo_sdd/hooks.py` and its form in `docs/hooks.md`; the rows of the update and the process guard pass
- [ ] 1.3 In `solo_sdd/doctor.py`: report an unclassified line of the fallback TOML reader as unreadable, compare only hook entries in the `hooks` row, and give an unreadable errors log its `warn` line (the copy in `global/work_hooks.py` by `python3 scripts/sync_blocks.py`); `SOLO_SDD_TESTS=slow python3 -m unittest test_cli` from `tests/` passes

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-cli-update-and-doctor` and archive the change with `solo-sdd archive fix-cli-update-and-doctor --yes`
