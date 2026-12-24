# Analyze at plan time (2026-12-24)

The judge's kept findings of the outside run of `spec-plan` step 7a, for the author at `spec-next` step 4a. The attackers mostly hit the session's limit of 20 concurrent subagents, so most passes ran in the judge's own clean session.

Analyze: 8 found, kept 6, dropped 2; HIGH 2 (in session)
1 HIGH: 1.2 criterion -> "every line this task adds or edits at most 600 characters; the data-pull order stays the first sentence of its rule" (AGENTS.md has 11 lines >600, line 19 is 1807)
2 HIGH: ALGORITHM.md:127 has same Dial predicate defect: add ALGORITHM.md to Impact, 1.2, 1.1 row ("three numbers from 1 to 3"); fix-setting-fallback-texts edits same row -> Depends On or Out of Scope
3 MED: name exact sentences in 1.1: "For an analysis, its actions take the place of those plain lines." and "An answer whose actions window holds `No action follows:` needs no file."
4 MED: MODIFIED action-first "Analysis opens with actions and their effect" and "Analysis data delivered as a file" with "as a sentence of its own" (or Decisions)
5 MED: Out of Scope names fix-setting-fallback-texts, fix-process-docs-drift, fix-plan-input-and-next-up with shared files
6 LOW: kept scenario "A form and a menu": "menu at the narrowest width of `ui.widths`"
