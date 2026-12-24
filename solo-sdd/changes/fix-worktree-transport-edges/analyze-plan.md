# Analyze at plan time (2026-12-24)

The judge's kept findings of the outside run of `spec-plan` step 7a, for the author at `spec-next` step 4a. The attackers mostly hit the session's limit of 20 concurrent subagents, so most passes ran in the judge's own clean session.

Analyze: 10 found, kept 7, dropped 3; HIGH 4 (in session)
1 HIGH: sdd_worktree.py:454-455, :486-487 are inside # settings:begin/end block (copy of solo_sdd/settings.py, sync_blocks); task 1.3 edits only `section` (read(agents) at :600-603) leaving the block untouched
2 HIGH: decide outcome for unopenable AGENTS.md across setup/transport/refresh/remove: warn on stderr and go on with config's values kept (or raise BrokenSettings); sentence/scenario + Decisions line
3 HIGH: sdd-pr.py land drops stderr of transport/remove: name skipped symlink artifact on stdout in the `not transported:` line (e.g. `<path> (symlink)`)
4 HIGH: scenario WHEN "an artifact, or a folder on its path, is a symlink in WORKTREE" + row in 1.1
5 MED: 1.1: rows of items 1-3 fail on current code; item-4 row guards existing behaviour
6 MED: symlink THEN adds "the other artifacts are carried, code 0"
7 MED: Out of Scope names fix-owner-gate-paths
