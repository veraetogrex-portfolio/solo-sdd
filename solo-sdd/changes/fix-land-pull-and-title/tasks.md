# Tasks

## 1. Fix

- [ ] 1.1 **Requirement: An identical untracked file in the pull**: the stand `tests/stands/land-pull.py` with real git, a bare `origin` and a fake `gh` in its `PATH`: the script of 38d53aac gives code 7 on the equal file, this tree's code 0 (scenario 1); scenarios 2 to 4 give code 7; failing on the current code: 1, 2 with an ignored file (`git merge` overwrites it silently today) and The merge title; The stand has no golden answer in the reach of what it tests, pins the scripts of 38d53aac as the base by `git show`, and removes its folders itself.
- [ ] 1.2 The bytes are compared with the blob of the incoming commit as git would write it (a checkout filter and line ends included), before any file gives way; the untracked entries come from `untracked_written`, no second list
- [ ] 1.3 **Requirements Land after green, PR merge commit title and Refused promotion name**: rows in the tables of `tests/test_sdd_pr.py`; the assertions of the old title rule change by the MODIFIED scenarios; the texts of `skills/ship/SKILL.md` and `docs/release.md` that name the old rule follow, if any does

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-land-pull-and-title` and archive the change with `solo-sdd archive fix-land-pull-and-title --yes`
