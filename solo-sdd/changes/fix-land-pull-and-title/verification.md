# Verification

## Live Scenario

1. `/usr/bin/python3 tests/stands/land-pull.py` from the repository root: exit code 0; the stand or test names every scenario of the delta it proves.

## Needs

none

## Fallback

not needed: nothing outside the repository is used

## Result

<!-- Filled during apply. -->

## Not Verified

<!-- Filled during apply. -->

## Decisions Without Owner

- analyze: the tasks named no code edit for the title and `promote` → task 1.3 names the three edits.
- analyze: restoring the file after a failed pull had no task, the mode was missing → task 1.2 and the scenarios name bytes and mode.
- analyze: the for-any rule had no property test → a Hypothesis test in task 1.2, no sixth task (the bug fix limit is 5).
- analyze: line ends and filters had no scenario → scenario "Line ends written by git"; no text of `skills/ship/SKILL.md` or `docs/release.md` names the old title rule, so both left Impact.
- analyze: a failed git step of the check would give code 1 after the merge → scenario "A git step of the check fails", code 7.
- analyze: `git merge` replaces an empty folder and loses nothing → "a folder" became "a folder with files"; rejected: stopping on an empty folder, which git does not list.
