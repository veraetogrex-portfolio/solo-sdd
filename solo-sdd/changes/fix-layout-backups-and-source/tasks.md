## 1. Implementation

- [ ] 1.1 Requirements Backup keeps the mode of its original, The wrapper imports only its own package and An unreachable copy is not a deleted one: a row per scenario in `tests/test_sync.py`, failing on the current code; proven by `/usr/bin/python3 tests/test_sync.py`
- [ ] 1.2 The three fixes (`retire` follows the rule of `remove_copies`, with a row in 1.1) in `solo_sdd/layout.py`, `solo_sdd/hooks.py` and `sync.py`; every existing assertion kept; proven by the same file and `/usr/bin/python3 tests/test_cli.py`
- [ ] 1.3 The stand `tests/stands/layout-modes.py`, which removes its folders itself and gives the closed folder its mode back; proven by its last line

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-layout-backups-and-source` and archive the change with `solo-sdd archive fix-layout-backups-and-source --yes`
