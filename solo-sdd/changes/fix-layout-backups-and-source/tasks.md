## 1. Implementation

- [x] 1.1 Requirements Backup keeps the mode of its original, The wrapper imports only its own package and An unreachable copy is not a deleted one, and the `cli` scenario A recorded copy is unreachable: a row per scenario in `tests/test_sync.py`, failing on the current code (A deleted copy, A retired path without a record, The copy inside an installed package and A copy that is not UTF-8 guard what already works), and a Hypothesis test named after Backup keeps the mode of its original over any mode and umask for both backup paths, which fails when the file is created with the default mode; proven by `/usr/bin/python3 tests/test_sync.py`
- [x] 1.2 The three fixes (one function creates every backup, one function answers whether a copy is gone for `remove_copies` and `retire`, `uninstall` also goes through the recorded retired copies) in `solo_sdd/layout.py`, `solo_sdd/hooks.py` and `sync.py`; every existing assertion kept; proven by the same file and `/usr/bin/python3 tests/test_cli.py`
- [x] 1.3 The stand `tests/stands/layout-modes.py`, which removes its folders itself and gives the closed folder its mode back; proven by its last line, run by a user other than root

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-layout-backups-and-source` and archive the change with `solo-sdd archive fix-layout-backups-and-source --yes`
