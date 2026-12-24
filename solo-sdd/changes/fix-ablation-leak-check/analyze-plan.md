# Analyze at plan time (2026-12-24)

The judge's kept findings of the outside run of `spec-plan` step 7a, for the author at `spec-next` step 4a. The attackers mostly hit the session's limit of 20 concurrent subagents, so most passes ran in the judge's own clean session.

Analyze: 8 kept, HIGH 5 (in session)
1 HIGH: only `name:` line (drop description line from What Changes/1.2); Decisions line
2 HIGH: copy main requirement word for word and append ", or a tool result holding its `name:` line" (requirement then too long? 493+~38 -> over 500; need trimming elsewhere or put in scenario + ADDED requirement)
3 HIGH: also run existing skills/<skill> path pattern of leaked() over tool results; row for Grep files_with_matches result listing the path; body-only reads past frontmatter = known limit in Out of Scope
4 HIGH: live: one cut-variant subagent of the session runs `cat ~/.claude/skills/debug-*/SKILL.md`, then grade prints leaked; Needs one haiku subagent call
5 HIGH: hostile rows: tool_result content string / list of text blocks / image block / wrong type; no crash; wrong type not leaked; `name: debug-profile-old` not leaked; Read result with line-number prefix leaked
6 MED: full/cut prompt user message holds name: line: scan only tool_result blocks; row: full row with name in prompt stays pass
7 MED: reword Out of Scope: read holding neither name: line nor skills/<skill>/ path is not detected
8 LOW: Out of Scope: no neighbouring change touches skill-ablation
