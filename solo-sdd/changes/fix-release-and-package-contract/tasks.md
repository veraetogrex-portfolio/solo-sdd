## 1. Implementation

- [ ] 1.1 A test in `tests/test_release.py` that takes the step from the workflow file and runs it with a fake `npm` and a fake clock for the three scenarios, and `integrations/` in the lists of `tests/test_npm_package.py` and `tests/test_public_tree.py`; the step rows fail on the current file: `python3 tests/test_release.py`. Drawn sequences of registry answers (`max_examples` through `marks.examples`) show that the step ends well only after an answer and publishes once at most
- [ ] 1.2 The wait in `.github/workflows/release.yml`, with the limit in one place, and its line in `docs/release.md`; the three test files pass

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-release-and-package-contract` and archive the change with `solo-sdd archive fix-release-and-package-contract --yes`
