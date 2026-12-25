## Live Scenario

1. The shell step of the npm job, taken from `.github/workflows/release.yml` by the test, runs in bash with a fake `npm` first on `PATH`: a version that appears at the fourth question gives code 0 after four questions, one that never appears gives a non-zero code naming it, a "cannot publish over" answer of `publish` goes on to the wait, any other failure of `publish` fails the step: `/usr/bin/python3 tests/test_release.py NpmPublishStep`.
2. `npm pack --dry-run --json` in the repository lists `integrations/` and no `schema/`; `grep -rn 'schema/' solo-sdd/changes/fix-release-and-package-contract/specs` finds nothing, and after the archive neither does `grep -rn 'schema/' solo-sdd/specs`.

## Needs

A real release, to see the order of the two times, and what the registry answers to a second `npm publish` in the gap.

## Fallback

The step with a fake `npm`; the next release tag shows the real order, a row in `docs/waiting.md` until then. An unknown answer to a second `npm publish` fails the job with npm's output, and Re-run failed jobs after npm lists the version ends well.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- analyze: how "the version exists" is told from other failures of `npm publish` → its output holds `cannot publish over` in any case — npm 11.12.1 writes it for its own check (`lib/commands/publish.js`) and for `EPUBLISHCONFLICT` (`lib/utils/error-message.js`); `E403` and "previously published" also stand in other errors.
- analyze: the property test had no name, mutants or boundary → all three named in task 1.1.
- analyze: the `schema/` search of the main specs could not pass before the archive → before it the delta is searched, after it the main specs.
- analyze: interval, start of the limit and the kind of `npm view` error → a pause of 15 seconds between questions, the limit counted from the return of `npm publish`; any error counts as "not yet", since a rerun repairs nothing a later question does not, and the last answer is printed on failure.
- analyze: `integrations/` stood already in the npm list → that test file is run, not edited; the wheel list of `tests/test_cli.py` gets the path.
