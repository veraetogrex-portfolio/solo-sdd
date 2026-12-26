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

2026-12-26, branch `change/fix-release-tool-pins`:

- Step 1: in a clean clone, `wheel --version: 0.4.1`, `npm --version: 0.4.1`, `ok release v0.4.1`, exit 0 (`hatchling==1.27.0` fetched by `build` 1.4.4).
- Step 2: `tests/test_release.py`, 67 tests, OK; `ToolVersions` failed on the four unpinned places before the edit.
- Step 3: `test_ignored_files_on_disk_stay_out (__main__.Build) ... ok`.
- Step 4: the manual run 51944321120 of `test` on commit 970d6152, release tier: `test (ubuntu-latest)` success; `test (macos-latest)` got no runner from GitHub at the first attempt ("not acquired by Runner"), its rerun ended with success.
- The install line of `test.yml` with `/usr/bin/python3` 3.9.6 and an empty `PYTHONUSERBASE`: exit 0.
- Whole suite, `/usr/bin/python3 tests/run.py --jobs 3 --tier slow`: the first run had one failure, `OneTestCommand.test_files_run_in_parallel_up_to_jobs` (a wall time bound, 3.94 s of 3.6 s, at a load average of about 65); alone it passed; the last run: files 45, failed 0, exit 0.

Suite: 480.5 (review-changed-test-assertions) -> 1359.4

## Not Verified

- A real release run with the pins `twine==7.0.0` and `npm@11.21.3`: the next tag `v*` (row in `docs/waiting.md`). Ground for the archive: the Fallback "Until the next tag".

## Decisions Without Owner

<!-- Filled during apply: choices made without asking, and new changes created for out-of-scope work. -->

- analyze: the exact npm version breaks an existing assertion with no MODIFIED requirement → Registry publishing is MODIFIED (one exact npm version, 11.5.1 or newer) and task 1.1 names the assertion; the scenarios stay.
- analyze: nothing proved the sentence of `docs/release.md` → a scenario and a check in the row of task 1.1.
- analyze: the shell quoting of the markers, the meaning of "checked to install" and two missing fallbacks → written into task 1.2 and Fallback.
- The repeat of the analysis gave four MEDIUM and one LOW finding, all fixed in the artifacts: the split of versions in What Changes and a scenario for two Pythons, local files out of the workflow scenario, the manual run as Live Scenario step 4, the neighbouring changes and the local commands in Out of Scope.
- The macOS job without a runner was started again (`gh run rerun --failed`) as the same manual run.
- Review nit, dropped: the parser of the test does not see forms the workflows do not use (an option before the verb, a quoted `run:`, `bash -c`, `npx`, `pipx`); its comment names the limit and the set of tool names catches a tool that disappears.
- Review nit, dropped: `build==1.6` passes; it is an exact version for pip.
- The lesson went only into `LESSONS.md` with `Held by:`: the new test refuses its every case in the two workflows and `pyproject.toml`; that a version installs on the Python 3.9 of macOS is named there as not held (review round 2).
