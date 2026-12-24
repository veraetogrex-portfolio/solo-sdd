## 1. Implementation

- [ ] 1.1 Rows in `tests/test_cli.py` for Requirements Status and update, Doctor rules size, Doctor setup checks, Doctor hook errors and Process guard connected, one per reproduction item, plus the scenarios Valid TOML without tomllib and The process guard entry removed. In `test_minimal_toml_parser` the two valid inputs it expects to be refused (a nested array before the key, the key only inside a table) become read inputs by the MODIFIED Doctor rules size. The rows of the reproduction items fail on the current code: `SOLO_SDD_TESTS=slow python3 -m unittest test_cli` from `tests/`
- [ ] 1.2 Print the upgrade line in `update` of `solo_sdd/cli.py` also when the deployment raises; add the missing-script prelude to `GUARD` of `solo_sdd/hooks.py` and its form in `docs/hooks.md` with a line on replacing an entry connected with the old command; the rows of the update and the process guard pass
- [ ] 1.3 In `solo_sdd/doctor.py`: make the fallback TOML reader read statement by statement and refuse an unclassified line, compare only hook entries in the `hooks` row, and give an unreadable errors log its `warn hook errors: unreadable` line while the `context` hook stays silent (the copy in `global/work_hooks.py` by `python3 scripts/sync_blocks.py`); name the unreadable log in `docs/cli.md`; `SOLO_SDD_TESTS=slow python3 -m unittest test_cli` from `tests/` passes

## 2. Acceptance

- [ ] 2.1 Write the stand `tests/stands/update-and-doctor.py`, run the Live Scenario from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-cli-update-and-doctor` and archive the change with `solo-sdd archive fix-cli-update-and-doctor --yes`
