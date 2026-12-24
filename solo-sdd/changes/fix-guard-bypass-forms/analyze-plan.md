# Analyze at plan time (2026-12-24)

The judge's kept findings of the outside run of `spec-plan` step 7a, for the author at `spec-next` step 4a. The attackers mostly hit the session's limit of 20 concurrent subagents, so most passes ran in the judge's own clean session.

Analyze: 11 found, kept 6, dropped 5; HIGH 2 (in session)
1 HIGH: MODIFIED secret-guard "Unreadable guard input refused" names Monitor (SECRET_TOOLS work_hooks.py:2933); rows: Monitor non-object tool_input and non-string command refused naming guard input; Monitor ws call with no command passes
2 HIGH: live step after sync.py push + install --hooks: real haiku session in temp repo with .env, Monitor `tail -f .env` refused, no .env value in transcript; fallback: pipe Monitor PreToolUse JSON into deployed ~/.claude/hooks/work_hooks.py guard -> deny
3 MED: ADDED requirement: guard runs on a Monitor command every check it runs on a Bash command (cmd_guard); scenario listing tail -f .env, git push --force, gh pr merge 5, solo-sdd archive x; Decisions on note_claim_cmd for Monitor
4 MED: row/live step: docs/hooks.md holds mergePullRequest on known-bypass line
5 MED: Out of Scope names fix-cli-update-and-doctor, fix-hook-settings-copy
6 MED: history-guard known bypass list adds "a configured `remote.<name>.mirror`" with passing row (or Out of Scope)
