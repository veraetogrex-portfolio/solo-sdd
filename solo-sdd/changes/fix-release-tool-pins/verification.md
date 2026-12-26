## Live Scenario

1. `/usr/bin/python3 scripts/release_check.py v0.4.1` in a clean clone of the branch prints `wheel --version: 0.4.1`, `npm --version: 0.4.1` and `ok release v0.4.1`.
2. `/usr/bin/python3 tests/test_release.py` passes with the new row.
3. `/usr/bin/python3 tests/test_release.py -v Build.test_ignored_files_on_disk_stay_out` makes a commit of the tree in a temporary folder, runs the release check of the current version there, removes the folder and prints a line that ends with `ok`: step 1 as one command that leaves no files.
4. `gh workflow run test.yml --ref change/fix-release-tool-pins`: the jobs of Ubuntu and macOS end green.

## Needs

- The network for step 1: `build` fetches the pinned `hatchling` from PyPI, no account and no cost.
- A manual run of the workflow `test` on the branch, the `release` tier on Ubuntu and macOS (GitHub Actions of a public repository, no cost).
- The merge by the owner: the change edits `.github/workflows/**`.
- A real release run with the pins: the next tag.

## Fallback

Without the manual run: `/usr/bin/python3` (3.9) on this computer with an empty `PYTHONUSERBASE` installs the pins of `test.yml`, and the macOS run stays in Not Verified with a row in `docs/waiting.md`. Without the network: the test of the texts; the release run with the pins stays in Not Verified with a row in `docs/waiting.md`. Without the merge: the PR stays green and waits for the owner. Until the next tag: the pins of `release.yml` (`twine`, `npm`) stay in Not Verified with a row in `docs/waiting.md`.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

<!-- Filled during apply: choices made without asking, and new changes created for out-of-scope work. -->

- analyze: the exact npm version breaks an existing assertion with no MODIFIED requirement → Registry publishing is MODIFIED (one exact npm version, 11.5.1 or newer) and task 1.1 names the assertion; the scenarios stay.
- analyze: nothing proved the sentence of `docs/release.md` → a scenario and a check in the row of task 1.1.
- analyze: the shell quoting of the markers, the meaning of "checked to install" and two missing fallbacks → written into task 1.2 and Fallback.
