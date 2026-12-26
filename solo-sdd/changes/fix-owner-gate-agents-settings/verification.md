## Live Scenario

1. `/usr/bin/python3 tests/stands/owner-gate-items.py` runs the real `land-local` with real git in temporary repositories, once with the scripts of the pinned base 9240856 and once with this tree's: on the base the new "Prepare:" command is merged, on this tree it gives code 8 naming `worktree.prepare`, and a branch that adds only a lesson is merged; it prints a line per check and `<n> of <n> checks passed`.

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
- The gate asks the owner for any difference of a setting in `AGENTS.md`, since `solo-sdd/config` already asks for the same keys; the cost is one question for a change that edits such an item.
