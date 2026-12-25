## 1. Implementation

- [ ] 1.1 The check of Budget form and the rows of the helper, which fail on the current tree: `python3 tests/test_shared_repo.py`. The helper runs drawn short scripts with background jobs (`max_examples` through `marks.examples`), and no process of a group is left
- [ ] 1.2 The counts of the eight tests through `marks.examples`, full counts and assertions unchanged, and the helper in `tests/marks.py` or beside it, used by the property test of `tests/test_work_hooks.py`; the changed test files pass
- [ ] 1.3 The lesson about the process group: the line `stand-runs-what-it-tests` or `work-bounds-in-cpu-time` of `AGENTS.md` refined, its text in `LESSONS.md`; `python3 tests/test_public_tree.py` passes

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-property-test-budgets` and archive the change with `solo-sdd archive fix-property-test-budgets --yes`
