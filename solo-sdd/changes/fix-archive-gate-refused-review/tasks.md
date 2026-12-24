## 1. Implementation

- [ ] 1.1 A row of the Review before archive tests in `tests/test_work_hooks.py`: an edit, then an `Agent` `Review:` call whose tool result is an error; the archive command is refused. It fails on the current code: `python3 tests/test_work_hooks.py`
- [ ] 1.2 Pair each `Review:` tool use with its tool result in `unreviewed_edit` of `global/work_hooks.py` and count only a result that is not an error; `python3 tests/test_work_hooks.py` passes

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-archive-gate-refused-review` and archive the change with `solo-sdd archive fix-archive-gate-refused-review --yes`
