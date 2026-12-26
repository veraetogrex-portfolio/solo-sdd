## Live Scenario

1. `/usr/bin/python3 tests/stands/config-broken-values.py`: in temporary git projects the real `python3 -m solo_sdd` and `global/sdd_pr.py` read each config of the scenarios; the stand prints one line per check with the exit code and the first output line, and ends with `<n> of <n> checks passed`, exit 0. The commit 866ff28 in place of the tree gives the traceback, the timeout and the bare codec line.
2. `solo-sdd config list` in this repository prints the same lines as before the change.

## Needs

none

## Fallback

none needed.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- analyze: the main spec prints a `delivery.base` with ESC, the delta refuses it → MODIFIED "Escaped setting output", its scenario takes a `PR title:` item, which is read as written — a branch name with ESC is no name git takes
- analyze: what a hook does with a config that is not UTF-8 → the defaults and a log line — hooks are fail-open
