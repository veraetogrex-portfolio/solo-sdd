## 1. Implementation

- [ ] 1.1 Requirements An unclosed code fence is refused (both closing lengths; the error stands next to the line that names the added requirement, scenario An unclosed code block in the main spec of `process-cli`) and Import plan and write: a row per scenario in `tests/test_process_format.py` and `tests/test_import_openspec.py`, failing on the current code; proven by the two files
- [ ] 1.2 The check beside `fence_mask`, asked by `validate` and `archive`, and the count in `solo_sdd/import_openspec.py`; every existing assertion kept; proven by the two files and `/usr/bin/python3 tests/test_process_cli.py`
- [ ] 1.3 The stand `tests/stands/open-fence.py`, which removes its folders itself; proven by its last line

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-delta-open-fence` and archive the change with `solo-sdd archive fix-delta-open-fence --yes`
