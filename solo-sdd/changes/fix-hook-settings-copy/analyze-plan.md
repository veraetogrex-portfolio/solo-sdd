# Analyze at plan time (2026-12-24)

The judge's kept findings of the outside run of `spec-plan` step 7a, for the author at `spec-next` step 4a. The attackers mostly hit the session's limit of 20 concurrent subagents, so most passes ran in the judge's own clean session.

Analyze: 8 found, kept 6, dropped 2; CRITICAL 1 HIGH 3 (one attacker ran)
F4 CRIT: live after sync.py push: real worktree whose main folder has git-ignored solo-sdd/config; feed events to installed ~/.claude/hooks/work_hooks.py: Lookup: Agent on sonnet denied with key named; English AskUserQuestion under reply.language: ru denied; tasks.md tick under hooks.auto-claim: off creates no CLAIM
F1 HIGH: also base_ref delivery.base (:904), context check (:961) and integration check (:3239) read integrations list from worktree top: add to 1.2 + rows, or narrow What Changes and Out of Scope
F2 HIGH: project models -> MODIFIED "Project models within the machine policy" (event folder's settings, main checkout's when worktree lacks git-ignored copy) + worktree scenario; auto-claim -> MODIFIED "Stop gate switches" scenario; keep only reply language under "Readers use the settings"
J1 HIGH: WHEN adds "the repository ignores `solo-sdd/config`"
F5 MED: Out of Scope names fix-archive-gate-refused-review, fix-cli-update-and-doctor, fix-guard-bypass-forms, fix-process-docs-drift
F6 MED: name test e.g. test_readers_in_a_worktree_without_a_config and what it asserts (deny texts, no CLAIM)
