# Analyze at plan time (2026-12-24)

The judge's kept findings of the outside run of `spec-plan` step 7a, for the author at `spec-next` step 4a. The attackers mostly hit the session's limit of 20 concurrent subagents, so most passes ran in the judge's own clean session.

Analyze: 8 found, kept 6, dropped 2; HIGH 1 (in session)
1 HIGH: live: run real tests/stands/plan-input.py (a subagent run, not selftest) on edited skill -> `plan line: yes` (paid: Needs); and `python3 sync.py status` after push shows no plan-input outdated/missing/drift
2 MED: one sentence in a requirement: every table cell next-up writes (queue + ## Closed) writes `|` as `\|` and a line break as a space; scenario with a line break in an issue title
3 MED: move quoted-line scenario under "Failed check named" (MODIFIED); THEN: item whose line `x = 'a'` is in app.py is not under Not checked; method stays in task words
4 MED: grep -nFf pattern file: a temporary file outside the target (mktemp), removed after the check
5 MED: Out of Scope names fix-global-rules-text (global/AGENTS.md), fix-process-docs-drift (docs/skills-audit.md, rules-audit.md)
6 LOW: docs/layout.md:5 count "23 skills: 15 of the algorithm and 8 manual commands" -> 16 and 7; name in 1.2
