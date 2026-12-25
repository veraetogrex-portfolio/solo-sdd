## Live Scenario

1. In a temporary home: an owner integration with a skill, `solo-sdd install --agents codex`, the folder deleted: `solo-sdd status` prints the `no source` row and `doctor` the warning; `solo-sdd update` removes the copy and both are clean. The stand `/usr/bin/python3 tests/stands/integration-skills.py` holds the steps and prints every check passed.

## Needs

none

## Fallback

none

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- analyze: an edited copy fell under both `no source` and `drift` → `no source` only when unedited — the main spec keeps an edited copy as `drift`.
- analyze: the state of a copy whose source is closed was not named → `ok` when it equals its last layout, `drift` when edited — the source text cannot be compared, and `update` keeps the copy.
- analyze: `no source` next to another state → the other state keeps its level, the count and `solo-sdd update` are added — a `fail` is not lowered.
- analyze: no property test for "every copy" → added to task 1.1 — the change already has the maximum of 5 tasks.
- analyze: a copy that cannot be read → `unreachable`, as for the other rows; the neighbouring changes are named in Out of Scope.
- analyze: a copy of an agent dropped from the choice → no row while its source is there, as for a solo-sdd skill; with the source gone it has a row, since `update` acts on it.
- A recorded copy of a closed source that was deleted by hand has no row: `update` cannot create it, so `missing` would name a repair that does not exist.
