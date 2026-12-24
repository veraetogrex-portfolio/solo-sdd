## 1. Implementation

- [ ] 1.1 Rows in `tests/test_sdd_pr.py` and `tests/test_sdd_dispatch.py` for Requirements Owner-only paths gate and Owner-only paths in local land: the renamed heading, a heading added above the item, a renamed `AGENTS.md`, a transported owner-only path; hostile input rows: a PR file list with a path holding `..` or a newline is refused. They fail on the current code: `python3 tests/test_sdd_pr.py`
- [ ] 1.2 Compare the owner rule of the PR head's `AGENTS.md` (or its old name) with the main folder's in `owner_gate` of `global/sdd_pr.py`; the rows of the heading and the rename pass
- [ ] 1.3 Check the keys of the transport plan against the owner-only patterns in `owner_wait` of `global/sdd_dispatch.py` and in `owner_gate` for `land`; `python3 tests/test_sdd_pr.py` and `python3 tests/test_sdd_dispatch.py` pass

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-owner-gate-paths` and archive the change with `solo-sdd archive fix-owner-gate-paths --yes`
