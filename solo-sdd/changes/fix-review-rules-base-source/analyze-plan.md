# Analyze at plan time (2026-12-24)

The judge's kept findings of the outside run of `spec-plan` step 7a, for the author at `spec-next` step 4a. The attackers mostly hit the session's limit of 20 concurrent subagents, so most passes ran in the judge's own clean session.

Analyze: 9 found, kept 7, dropped 2; CRITICAL 1 HIGH 2 (two attackers ran)
1 CRIT: live scenario must run `python3 -m solo_sdd review-rules` in a temp repo with a worktree whose ignored config sets delivery.base: old -> exit 1 with line; plus row 3 case
2 HIGH: ReviewRules class is in tests/test_integration_run.py:534, not test_cli; fix Impact, tasks, verification command `python3 -m unittest test_integration_run.ReviewRules`
3 HIGH: worktree has no solo-sdd/config (not copied): take main checkout's value, no refusal; scenario + test row
4 MED: base_ref and move check read one value (main checkout's when config untracked)
5 MED: requirement text adds "or, with `solo-sdd/config` untracked, a working copy whose `delivery.base` differs from the main checkout's" (<500)
6 MED: config tracked at base_ref but deleted/ignored at HEAD: say which rule wins
7 LOW: .git/info/exclude line: move to What Changes or drop
