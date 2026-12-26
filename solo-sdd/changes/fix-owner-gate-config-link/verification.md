# Verification

## Live Scenario

1. `/usr/bin/python3 tests/stands/owner-gate-config-link.py` from the repository root: exit code 0; the stand or test names every scenario of the delta it proves.

## Needs

none

## Fallback

not needed: nothing outside the repository is used

## Result

<!-- Filled during apply. -->

## Not Verified

<!-- Filled during apply. -->

## Decisions Without Owner

- analyze: who judges the `<folder>/..` entries of the walk for the settings file → the folder check of `named_hits`, moved into one function both call — one rule for both files.
- analyze: code 7 of A carried target was checked by no task → rows of `land` for an open and a merged PR in task 1.2 — `land-local` of the stand cannot give code 7.
- analyze: the requirement holds for any chain of links and had no property test → task 1.3.
- analyze: the start of the shared walk was not named → the path is a parameter split on `/`, no walk without a main folder.
- analyze: "way" and "chain" name one thing, kept by the judge as LOW, not fixed in the spec → the wording is that of the neighbouring requirement; the tasks now cite scenarios by title.
- analyze: the outcome for a target that does not exist yet was not stated → code 8, a new scenario — the added file is read as the settings.
- analyze: code 7 of a merged PR read as a contradiction of `land --after-merge` → the scenario names both.
- analyze: `tests/affected.json` in Impact had no task → dropped: its entry for `tests/stands/` covers the new stand.
- the folder check counted no link to a folder as a file that keeps the folder, so an edit next to it was a false hit (found by the property test) → it counts one now, for `AGENTS.md` too: the function is shared.
- "fails on the current code" of task 1.2 was shown by turning the walk of the settings file off: 13 rows fail; the property test fails on a walk that stops after the first link.
- review round 1, Important: a way made a folder or a loop gave code 1 with a raw OS error in `land` and `land-local` → the paths already named are kept, code 8; an error with no path named stays code 1. Rows in the stand and in the `land` test.
- review round 1, Nit: a walk of more than 1000 steps was cut though the system opens such a path → the walk counts links (40), not steps; a row.
- review round 1, Nit: a failed read of the head for a file in a left folder is printed under "settings:" → dropped: the text names the file and the reason, and the code is 1 either way.
- review round 2, Nit: no test held the refusal of an unopenable WORKTREE copy with no path named → `test_land_config_that_cannot_be_opened`, red when the error is swallowed.
- review round 2, Nit: beside an unrelated hit the unopenable copy is not named → dropped: the owner is asked and nothing merges, the next run names it.
