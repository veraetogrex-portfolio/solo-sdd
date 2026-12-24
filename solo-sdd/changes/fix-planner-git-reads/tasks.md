## 1. Implementation

- [ ] 1.1 Class `UnpushedAndUnreadableGit` in `tests/test_sdd_dispatch_plan.py` for the requirements "Unpushed change artifacts" and "Unreadable git state": real repositories with a bare `origin` for each push scenario, real dubious ownership, and a row per git subcommand the planner calls that exits 128; a Hypothesis test of `plan()` named after "Unreadable git state" and "Unpushed change artifacts" over any combination of waiting reasons, running and waiting ids, which fails when two of the reasons are swapped (checked by that mutation in 1.2). It fails on the current code: `/usr/bin/python3 tests/test_sdd_dispatch_plan.py UnpushedAndUnreadableGit`
- [ ] 1.2 `global/sdd_dispatch_plan.py`: one helper runs every git call of the planner and raises on a failure; the readers call it, the plan prints `git failed: git <subcommand>` and, in `pr` mode, `not pushed`; its docstring names both reasons and their order. The class of 1.1 passes; with two branches of the reason chain swapped its property test fails, then the swap is undone
- [ ] 1.3 `skills/spec-dispatch/SKILL.md` step 3: both reasons in the list of waiting reasons; `skills/spec-dispatch/report.md`: what the report asks for each ("push the change folder"; "git failed", the command, fix the repository), and step 2: in `pr` mode a `git fetch` before every plan, and what a failed fetch means; a row in the class of 1.1 reads both reasons in the skill

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-planner-git-reads` and archive the change with `solo-sdd archive fix-planner-git-reads --yes`
