# Analyze at plan time (2026-12-24)

The judge's kept findings of the outside run of `spec-plan` step 7a, for the author at `spec-next` step 4a. The attackers mostly hit the session's limit of 20 concurrent subagents, so most passes ran in the judge's own clean session.

Analyze: 9 found, kept 7, dropped 2; HIGH 4 (in session)
1 HIGH: ignored_artifacts is project state: failing check-ignore (exit other than 0/1) makes every change wait `git failed: ...`; exit 1 = nothing ignored; scenario
2 HIGH: ADDED requirement for unpushed/unreadable state with order: git failed first, then CLAIM/WAITING/not merged chain, then not committed, then not pushed; keep old requirement
3 HIGH: base = ref the worktree starts from as preparation.md:10 resolves (delivery.base, else origin/HEAD, else current branch); no remote / no remote ref: no push check, issued as local mode; scenario
4 HIGH: consumer skills/spec-dispatch/SKILL.md:46 lists waiting reasons and report wording; add to Impact + task: not pushed -> "push the change folder", git failed -> "git failed: fix the repository"
5 MED: define `<command>` form, e.g. `git failed: git status` (subcommand + first word)
6 MED: one git-run helper in sdd_dispatch_plan.py all four readers call
7 MED: Out of Scope names sibling changes (fix-worktree-transport-edges, fix-pr-tool-edges, fix-owner-gate-paths)
