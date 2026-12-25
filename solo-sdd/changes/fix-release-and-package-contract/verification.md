## Live Scenario

1. The shell step of the npm job, taken from `.github/workflows/release.yml` by the test, runs in bash with a fake `npm` first on `PATH`: a version that appears at the fourth question gives code 0 after four questions, one that never appears gives a non-zero code naming it, an "already exists" answer of `publish` goes on to the wait.
2. `npm pack --dry-run --json` in the repository lists `integrations/` and no `schema/`; `grep -rn schema/ solo-sdd/specs` finds nothing in the four capabilities.

## Needs

A real release, to see the order of the two times.

## Fallback

The step with a fake `npm`; the next release tag shows the real order, a row in `docs/waiting.md` until then.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

<!-- Filled during apply: choices made without asking, and new changes created for out-of-scope work. -->
