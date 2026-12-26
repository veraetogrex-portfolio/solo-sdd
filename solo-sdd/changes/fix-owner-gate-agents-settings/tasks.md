## 1. Implementation

- [ ] 1.1 Requirements Owner check of settings in AGENTS.md and Owner check of a folder in place of a protected file: a row per scenario in `tests/test_sdd_pr.py`, the hit rows failing on the current code; rows for a hostile head `AGENTS.md`: not UTF-8, "Orchestrators:" with 5,000 digits, a line of 1 MB, an unclosed backquote; each stands next to a new "Prepare:" item, so the answer is code 8 or 1 whether the reader takes or refuses the hostile item, never a traceback or a merge; proven by `/usr/bin/python3 tests/test_sdd_pr.py`
- [ ] 1.2 In `global/sdd_pr.py` the comparison through the existing reader of the items (never a second parser), which gets a form that takes the text, in `solo_sdd/settings.py`, copied by `python3 scripts/sync_blocks.py`, used by `owner_paths` and `transfer_hits`; the label of the "Owner only:" item stays; every existing assertion kept; proven by the same file and `/usr/bin/python3 tests/test_sdd_dispatch.py`
- [ ] 1.3 The stand `tests/stands/owner-gate-items.py`, which removes its folders itself; proven by its last line

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-owner-gate-agents-settings` and archive the change with `solo-sdd archive fix-owner-gate-agents-settings --yes`
