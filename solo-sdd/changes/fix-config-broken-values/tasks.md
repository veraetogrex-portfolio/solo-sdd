## 1. Implementation

- [ ] 1.1 Tests named after the three requirements in `tests/test_settings.py`, rows of a table each, failing on the current code; `test_escape_forms` moves to the value of the MODIFIED "Escaped setting output" with every assertion kept, and so does the property `check_escaped_output`, whose raw-output mutants must still fail; one Hypothesis property test (`max_examples=marks.examples(60)`): for a `git.ignore` item drawn from `*`, `?`, `/`, `.` and letters, the item hides the same process paths as the same item with its runs collapsed, and `ignore_hides` never misses a path that `git check-ignore` hides (the generator reaches runs of 40 and leading, middle and last `**` parts; proven to fail when the collapse drops a part)
- [ ] 1.2 The fix in the settings block of `solo_sdd/settings.py`, carried into its copies in `global/`; proven by those tests and the test that compares the copies
- [ ] 1.3 The stand `tests/stands/config-broken-values.py`, with one row per scenario; proven by its run on the tree and on 866ff28

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-config-broken-values` and archive the change with `solo-sdd archive fix-config-broken-values --yes`
