## Live Scenario

1. In a temporary repository with a branch `change/a` and an open change `a`: `solo-sdd init --yes --set delivery.branch-prefix=feat/` exits 1 with the text of `config set`, and `git status --short` is as before.
2. In a copy of the demo project with pre-English items: `solo-sdd config get delivery.mode` prints the migration line on stderr; after `solo-sdd migrate-agents --write` it prints `pr` and no such line.

## Needs

none

## Fallback

none

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

<!-- Filled during apply: choices made without asking, and new changes created for out-of-scope work. -->
