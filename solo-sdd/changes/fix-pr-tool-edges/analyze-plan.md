# Analyze at plan time (2026-12-24)

The judge's kept findings of the outside run of `spec-plan` step 7a, for the author at `spec-next` step 4a. The attackers mostly hit the session's limit of 20 concurrent subagents, so most passes ran in the judge's own clean session.

Analyze: 11 found, kept 5 (CRITICAL 1 = Depends On open, intended: drop as not a defect), HIGH 2 (in session)
2 HIGH: compare path holds only baseRefName (head is a commit hash): THEN "the compare path encodes the base branch name"; 1.1 compare row with base `rel#1` -> compare/rel%231...<oid>; Why: compare takes baseRefName only
3 HIGH: Local land command text says edited tracked files give code 2 unconditionally: add clause "`delivery.merge-by: human` gives code 8 before every other check" (watch 500)
4 MED: reading merge-by first: with missing sdd-pr.py or broken settings + dirty MAIN gives 1 not 2; read only delivery.merge-by first and keep 2 when settings fail, or Decisions line
5 MED: live step: land-local on temp repo with merge-by human + edited tracked file -> exit 8, line `not merged: waits for human merge: branch change/<id>`
