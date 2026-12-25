## Live Scenario

1. `/usr/bin/python3 tests/stands/writes-through-links.py`: in temporary repositories with links to a file outside, `archive`, `init`, `integrations enable` and `ignore --write` leave the outside file byte for byte the same; on the pinned base 430a8ad the same stand shows it changed. The last line is `<n> of <n> checks passed`.

## Needs

none

## Fallback

none

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- An `AGENTS.md` linked to a rules file outside the project is refused too: nothing tells the owner's link from a planted one, and the message names the link; `rules.scope: global` serves such an owner.
