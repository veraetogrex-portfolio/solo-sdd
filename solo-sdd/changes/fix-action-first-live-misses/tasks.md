## 1. Implementation

- [x] 1.1 Add three phrases to `PHRASES` of `tests/stands/action-first.py`, one per requirement: Step request defined `a lookup or data pull included`, Action lines copied from the analysis file `copied from that file after it is written`, A lookup with data gives actions `never the kind of request`; `python3 tests/stands/action-first.py selftest` shows the three new checks `FAIL` before task 1.2 (none of the three strings is in the current `global/AGENTS.md`)
- [x] 1.2 Edit sections 1 and 6 of `global/AGENTS.md` by What Changes, each new rule holding its phrase of task 1.1 verbatim (section 6: the step-request definition with a lookup example and its `Goal:`/`Check:` lines; section 1: the pointer to section 6 in the same wording, the section 6 rule, the pointer and the window clause all naming the class "a request of steps without a goal", the phrase `a lookup or data pull included` only in the section 6 rule and the pointer; the copy-from-file order, the `No action follows:` reason rule); `python3 tests/stands/action-first.py selftest` ends with `<n> of <n> checks passed`, `grep -cF 'a lookup or data pull included' global/AGENTS.md` prints `2` (the section 6 rule and the section 1 pointer), `python3 tests/test_repo_language.py` passes
- [ ] 1.3 Run `python3 tests/run.py --jobs 5 --affected global/AGENTS.md tests/stands/action-first.py`, then `python3 tests/run.py --jobs 5 --tier slow` once; both exit 0, and `python3 -m pyflakes solo_sdd global scripts sync.py` prints nothing

## 2. Acceptance

- [x] 2.1 Run the Live Scenario from verification.md, or its Fallback, and record the Result, Not Verified and Decisions Without Owner sections; a miss in steps 3-6 is recorded as it came
- [ ] 2.2 Run `solo-sdd validate fix-action-first-live-misses` (`0 errors`) and archive the change with `solo-sdd archive fix-action-first-live-misses --yes`
