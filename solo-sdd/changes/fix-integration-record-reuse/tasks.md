## 1. Implementation

- [x] 1.1 Requirements Record keyed by the files that run, Folder that gives no reuse, Record reuse and Result recorded by tree: a row per scenario in `tests/test_integration_run.py`; "An edited owner script", "A linked owner folder" and "The tool is installed" fail on the current code. Hostile rows: a FIFO, a link loop, a name that is not UTF-8 (where the file system takes one), 1,000 and 1,001 entries, 20 MiB and one byte more, an unreadable file and an unreadable subfolder. A Hypothesis test `test_record_keyed_by_the_files_that_run_property`: any change of a path, bytes, executable bits or a link target changes the digest, no change keeps it; it fails with the path or the mode dropped from the hash; proven by `/usr/bin/python3 tests/test_integration_run.py`
- [x] 1.2 The key and the reuse condition in `solo_sdd/integration_run.py`, the reuse rule in `docs/integrations.md` and in the integrations line of `skills/ship/SKILL.md` (Ship point); links in the folder are hashed as links, never followed; every existing assertion kept; proven by the same file
- [x] 1.3 The stand `tests/stands/integration-reuse.py`, which removes its folders itself; proven by its last line

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-integration-record-reuse` and archive the change with `solo-sdd archive fix-integration-record-reuse --yes`
