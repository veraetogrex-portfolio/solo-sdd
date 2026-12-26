## 1. Implementation

- [ ] 1.1 Requirements Owner check of other path spellings and Owner check of folders above an owner path: one row per scenario in `tests/test_sdd_pr.py`, named after it, which fail on the current code except the no-hit ones; rows on hostile names, since GitHub delivers them: a `..` part and a line break still give code 1 before any comparison, a lone surrogate, a control character, `\u00df` against `ss` and a name of 100,000 characters give an answer within the test's limit and no traceback; a Hypothesis test (at most 200 examples, no process per example) with upper and lower case letters and combining marks: any respelling of a protected path or of a folder above it is a hit, a sibling with the same start (`notes2`) is not; it fails when the comparison keeps the case and when the folders above are left out; proven by `/usr/bin/python3 tests/test_sdd_pr.py`
- [ ] 1.2 In `global/sdd_pr.py` one function gives the comparable form; `owner_hits`, `settings_hits`, `owner_paths` and `transfer_hits` use it, the folders above are hits, and a hit is reported as the change spells it (`Solo-SDD/config`, `agents.md`), while the label of an exact `AGENTS.md` stays; the `delivery.owner-only` row of `docs/settings.md` names the comparison and the folders above; every existing assertion kept; proven by `/usr/bin/python3 tests/test_sdd_pr.py` and `/usr/bin/python3 tests/test_sdd_dispatch.py`
- [ ] 1.3 The stand `tests/stands/owner-gate-names.py`, modelled on `tests/stands/owner-gate-links.py`, which removes its folders itself; proven by its last line

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-owner-gate-path-forms` and archive the change with `solo-sdd archive fix-owner-gate-path-forms --yes`
