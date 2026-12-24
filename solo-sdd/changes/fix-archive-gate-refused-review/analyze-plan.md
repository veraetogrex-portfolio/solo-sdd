# Analyze at plan time (2026-12-24)

The judge's kept findings of the outside run of `spec-plan` step 7a, for the author at `spec-next` step 4a. The attackers mostly hit the session's limit of 20 concurrent subagents, so most passes ran in the judge's own clean session.

Analyze: 7 found, kept 5, dropped 2; HIGH 2 (in session)
1 HIGH: a Review: call with no paired result still counts (only is_error:true removes it); sentence+scenario; Decisions line (existing REVIEW5 fixtures have no id/result)
2 HIGH: transcript_events (work_hooks.py:3035) skips tool_result lines and yields no id; it is a sync_blocks block copied into global/sdd_eval.py; name in 1.2 where results are read (extend block + regenerate copy, add global/sdd_eval.py to Impact, run tests/test_sync_blocks.py) or a separate raw-line pass; test row from real tool_result shape (type user, content[].type tool_result, is_error true, tool_use_id)
3 MED: live step on a real transcript line of a hook-refused Agent call (copy verbatim into fixture)
4 MED: Out of Scope names fix-guard-bypass-forms (Monitor + archive)
5 LOW: Decisions: "a file tool" means Write, Edit, MultiEdit, NotebookEdit
