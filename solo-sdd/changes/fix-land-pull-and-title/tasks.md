# Tasks

## 1. Fix

- [x] 1.1 **Requirement: An identical untracked file in the pull**: the stand `tests/stands/land-pull.py` with real git, a bare `origin` and a fake `gh` in its `PATH` asserts every THEN of each scenario (code, named entry, bytes and mode, tracked or untracked, the main branch commit, worktree and branch removed). It also runs `global/sdd_pr.py` of 38d53aac taken by `git show`: code 7 on the scenario "The same bytes", a silent overwrite on "Other bytes" with an ignored file, and the old subject on "The merge title". The stand removes its folders itself.
- [x] 1.2 `land` in `global/sdd_pr.py`, before `merge --ff-only`: the entries in the way come from `untracked_written` of MAIN and the ref `merge --ff-only` gets (`origin/<the PR's base branch>`), no second list; its failure gives code 7. Each is compared with what git would write for the incoming commit (attributes of that commit, filters, line ends, executable bit) before anything changes; a failed pull leaves equal files untracked with their bytes. Property test `test_an_identical_untracked_file_in_the_pull_property` (Hypothesis) in `tests/test_sdd_pr.py`: entries equal, one byte off, mode off, a link, a folder with files, ignored or not; either all are equal and tracked, or every unequal one is named and nothing changed; it fails on a mutant that skips the mode comparison
- [x] 1.3 **Requirements Land after green, PR merge commit title and Refused promotion name**: in `global/sdd_pr.py` `land` passes no title, so `merge` takes the PR title; ` (#<n>)` is added only when the title does not end with it; `promote` prints refused names through `refused()`. Rows in `tests/test_sdd_pr.py` for "The head is a service commit", an empty PR title in `land`, "The number is already there", "An escape character" and "A long name", failing on the current code; the assertions of the old title rule change by the MODIFIED scenarios, in `tests/stands/ship-land.py` too, whose PR title gets to differ from the commit subject

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-land-pull-and-title` and archive the change with `solo-sdd archive fix-land-pull-and-title --yes`
