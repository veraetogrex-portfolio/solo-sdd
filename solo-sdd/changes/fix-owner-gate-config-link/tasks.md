# Tasks

## 1. Fix

- [ ] 1.1 **Requirement: Settings file reached through a link**: the stand `tests/stands/owner-gate-config-link.py` with real git and the real `land-local`: the scripts of 38d53aac merge the edit in scenarios 1, 2 (the chain) and 5, for the linked folder of scenario 2 they give code 8 naming only `solo-sdd/config`; this tree's give code 8 naming the changed path in all of them; A link out of the folder, A link to itself and Another file next to the target are rows that stay as they are; The stand has no golden answer in the reach of what it tests, pins the scripts of 38d53aac as the base by `git show`, and removes its folders itself.
- [ ] 1.2 The walk `agents_chain` does for `AGENTS.md` serves the settings file too: one function, no second walk; `settings_hits` uses it, so every caller gets it. Rows for `merge` (fake `gh`) and the scenarios the stand does not hold, in the table of the owner check in `tests/test_sdd_pr.py`

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-owner-gate-config-link` and archive the change with `solo-sdd archive fix-owner-gate-config-link --yes`
