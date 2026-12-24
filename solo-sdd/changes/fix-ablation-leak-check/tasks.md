## 1. Implementation

- [ ] 1.1 Rows in `tests/test_skill_ablation.py` for Requirement Full skill out of reach in the cut variants: the glob, `cd` and Grep reads, each with a tool result holding `name: debug-profile`. They fail on the current code: `python3 tests/test_skill_ablation.py`
- [ ] 1.2 Mark a row `leaked` on a tool result holding the skill's `name:` or description line in `tests/stands/skill-ablation.py`; `python3 tests/test_skill_ablation.py` passes

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-ablation-leak-check` and archive the change with `solo-sdd archive fix-ablation-leak-check --yes`
