# Analyze at plan time (2026-12-24)

The judge's kept findings of the outside run of `spec-plan` step 7a, for the author at `spec-next` step 4a. The attackers mostly hit the session's limit of 20 concurrent subagents, so most passes ran in the judge's own clean session.

Analyze: 7 kept, HIGH 4 (in session)
1 HIGH: behaviour belongs to settings "Interface settings" and project-init reqs "Test command under dispatcher", "Working copy values in the settings"; tests/test_skill_commands.py:576 and :711 assert "no `solo-sdd/` tree, no command or a failed call" -> need MODIFIED reqs (or ADDED one-sentence req) and task 1.2 names those assertions flip
2 HIGH: decide outcome per place after failure named: e.g. step stops and report quotes the command's error; project-init:79 failed `config set` named, values reported unwritten
3 HIGH: same cause in shell form `LP="$(solo-sdd config get commit.light-prefix 2>/dev/null)" || LP=light:` at skills/spec-plan/SKILL.md:15, skills/report/SKILL.md:26, skills/work-status/SKILL.md:13: default only on exit 127 / missing tree; add to 1.2 + test row
4 HIGH: LESSONS.md ### setting-sources full text says "or the call fails" (opposite of AGENTS.md line): remove from Out of Scope, edit full text in 1.2
5 MED: spec-plan mode read: missing command/tree -> local rules / Mode: line (global §11); failed call -> named
6 MED: live step after sync.py push: deployed copies no longer contain "a failed call"; sync.py status no drift
7 MED: Out of Scope names fix-process-docs-drift, fix-global-rules-text
