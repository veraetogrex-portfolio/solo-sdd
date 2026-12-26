## Live Scenario

1. `/usr/bin/python3 tests/stands/open-fence.py` runs the real `python3 -m solo_sdd validate`, `archive` and `import openspec` in temporary projects through the scenarios, prints a line per check and `<n> of <n> checks passed`.
2. `python3 -m solo_sdd validate --all` in this repository prints `0 errors`: no spec here has such a fence.

## Needs

none

## Fallback

none needed.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

<!-- Filled during apply: choices made without asking, and new changes created for out-of-scope work. -->
