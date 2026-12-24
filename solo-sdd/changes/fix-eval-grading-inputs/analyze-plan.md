# Analyze at plan time (2026-12-24)

The judge's kept findings of the outside run of `spec-plan` step 7a, for the author at `spec-next` step 4a. The attackers mostly hit the session's limit of 20 concurrent subagents, so most passes ran in the judge's own clean session.

Analyze: 7 found, kept 3, dropped 4; HIGH 1 (in session)
1 HIGH: MODIFIED Replay copy per change: scenario "The copy mark and the output" names record path outside the copy under setup --out folder, holding .sdd-eval fields + test command, compare reads only it; scenario in Oracle tests: run changed oracle/tests/oracle_prepare in .sdd-eval -> compare uses recorded values; requirement at 499 chars, use scenarios
2 MED: scenario "No test command" WHEN adds "or the setup record of the copy is missing" (code 3, copy name, no report)
3 MED: scenario "The result to lay over": "...of the copy's AGENTS.md at setup, taken from the setup record"
