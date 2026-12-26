## Live Scenario

1. `/usr/bin/python3 scripts/release_check.py v0.4.1` in a clean clone of the branch prints `wheel --version: 0.4.1`, `npm --version: 0.4.1` and `ok release v0.4.1`.
2. `/usr/bin/python3 tests/test_release.py` passes with the new row.

## Needs

- The network for step 1: `build` fetches the pinned `hatchling` from PyPI, no account and no cost.
- A manual run of the workflow `test` on the branch, the `release` tier on Ubuntu and macOS (GitHub Actions of a public repository, no cost).
- The merge by the owner: the change edits `.github/workflows/**`.
- A real release run with the pins: the next tag.

## Fallback

Without the manual run: a virtual environment of Python 3.9 on this computer installs the pins of `test.yml`, and the macOS run stays in Not Verified with a row in `docs/waiting.md`. Without the network: the test of the texts; the release run with the pins stays in Not Verified with a row in `docs/waiting.md`.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

<!-- Filled during apply: choices made without asking, and new changes created for out-of-scope work. -->
