# Analyze at plan time (2026-12-24)

The judge's kept findings of the outside run of `spec-plan` step 7a, for the author at `spec-next` step 4a. The attackers mostly hit the session's limit of 20 concurrent subagents, so most passes ran in the judge's own clean session.

Analyze: 8 kept, HIGH 4 (in session)
1 HIGH: PRs = the (#n) of each such commit with a diff outside solo-sdd/ (not latest = archive PR); THEN golden answers come from PR #2; move subject forms into scenario to fit 500; 1.2 names PR rule
2 HIGH: `review-principles.py selftest` does not exist (only prepare, clean, review-prompt, --grade*, --references); use a new REFERENCES row run by --references and/or test_skill_commands assertion of step-1 wording
3 HIGH: live: prepare with plan/code/archive fixture, subagent runs /review-principles parallel 1 from prompt.md, grader shows Review diff holds x (#2) code, matched > 0 (paid: one subagent run, owner consent / Needs)
4 HIGH: archive commit `<id>: archived` diff outside solo-sdd/ holds LESSONS.md / AGENTS.md lessons = golden answers leak: exclude archive commit (or LESSONS.md, AGENTS.md); scenario
5 MED: `git show` of each such commit, oldest first, never a range diff
6 MED: id boundary: id followed by ` (`, `:`, `,` or end of subject; scenario with prefix id (settings-tui vs settings-tui-home)
7 MED: Out of Scope names fix-review-rules-base-source, fix-process-docs-drift
8 LOW: keep "and SHALL never be written over it"
