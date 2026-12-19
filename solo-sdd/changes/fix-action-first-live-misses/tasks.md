## 1. Implementation

- [ ] 1.1 Add three phrases to `PHRASES` of `tests/stands/action-first.py`, one per requirement: Step request defined `a lookup or data pull included`, Action lines copied from the analysis file `copied from that file after it is written`, A lookup with data gives actions `never the kind of request`; `python3 tests/stands/action-first.py selftest` shows the three new checks `FAIL` before task 1.2 (none of the three strings is in the current `global/AGENTS.md`)
- [ ] 1.2 Edit sections 1 and 6 of `global/AGENTS.md` by What Changes, each new rule holding its phrase of task 1.1 verbatim (section 6: the step-request definition with a lookup example and its `Goal:`/`Check:` lines; section 1: the pointer to section 6 and the window clause "for a request of steps without a goal" in the same wording, the copy-from-file order, the `No action follows:` reason rule); `python3 tests/stands/action-first.py selftest` ends with `<n> of <n> checks passed`, `python3 tests/test_repo_language.py` passes
- [ ] 1.3 Run `python3 tests/run.py --jobs 5 --affected global/AGENTS.md tests/stands/action-first.py`, then `python3 tests/run.py --jobs 5 --tier slow` once; both exit 0

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario steps 0-6 from verification.md (step 7 by its Fallback) and record the Result, Not Verified and Decisions Without Owner sections; a miss in steps 2-5 leaves this task unchecked
- [ ] 2.2 Run `solo-sdd validate fix-action-first-live-misses` and archive the change with `solo-sdd archive fix-action-first-live-misses --yes`
