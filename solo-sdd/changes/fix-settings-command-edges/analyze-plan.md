# Analyze at plan time (2026-12-24)

The judge's kept findings of the outside run of `spec-plan` step 7a, for the author at `spec-next` step 4a. The attackers mostly hit the session's limit of 20 concurrent subagents, so most passes ran in the judge's own clean session.

Analyze: 8 kept, CRITICAL 0 HIGH 4 (in-session judge, attackers hit subagent limit)
1 HIGH ignore subfolder: decide which .gitignore gets the block and how slashed items anchor (repo root with app/ prefix vs app/.gitignore); THEN for --write with slashed item; row in 1.1
2 HIGH escape also in `config describe` and set/unset echo; one place all prints pass (reuse settings_ui.shown)
3 HIGH property test (Hypothesis) for "never raw": C0, DEL, C1, U+2028 through list/get/describe; mutation = escape removed; in 1.1
4 HIGH symlink refusal + atomic write in settings_ui and init: scenarios for screen save and init; atomicity sentence + check (failed write keeps old bytes); failing rows in 1.1
5 MED THEN names literal form `\x1b` for ESC
6 MED refuse str.splitlines separators in check_value naming key and "line separator" (config set and screen call it)
7 MED "any symlink" (also inside tree); read side decision (follow or refuse) in Decisions Without Owner
8 MED live step: run the four reproductions with python3 -m solo_sdd in a scratch repo
