# Analyze at plan time (2026-12-24)

The judge's kept findings of the outside run of `spec-plan` step 7a, for the author at `spec-next` step 4a. The attackers mostly hit the session's limit of 20 concurrent subagents, so most passes ran in the judge's own clean session.

Analyze: 9 found, kept 7, dropped 2; HIGH 3 (in session)
1 HIGH: name the head AGENTS.md source in 1.2 (gh api contents?ref=<head sha> or git show); scenario: head AGENTS.md unreadable -> code 1, no merge request, PR open
2 HIGH: one shared function in sdd_pr.py (files, main, wt) called by owner_gate and owner_wait (owner_wait loads sdd_pr as pr)
3 HIGH: transport plan = plan() in global/sdd_worktree.py; decide: load sdd_worktree.py by path, use put/drop keys of plan(main, wt); plan failure -> code 1 no merge; add global/sdd_worktree.py (+test) to Impact if changed
4 MED: scenarios for heading added above item and renamed AGENTS.md (code 8 naming AGENTS.md)
5 MED: scenario for hostile path (.. or newline) in PR file list: code 1, no merge request, PR open
6 MED: one sentence in each requirement body (transport set checked; head rule compared), within 500
7 MED: task 1.1 also names python3 tests/test_sdd_dispatch.py
