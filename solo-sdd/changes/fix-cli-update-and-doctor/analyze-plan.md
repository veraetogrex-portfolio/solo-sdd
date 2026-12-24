# Analyze at plan time (2026-12-24)

The judge's kept findings of the outside run of `spec-plan` step 7a, for the author at `spec-next` step 4a. The attackers mostly hit the session's limit of 20 concurrent subagents, so most passes ran in the judge's own clean session.

Analyze: 9 found, kept 7, dropped 2; HIGH 2 (in session)
1 HIGH: define classes for fallback TOML reader: blank, comment, table header, key = value whose brackets/quotes close incl. continuation lines; scenario: valid multi-line array + table + project_doc_max_bytes = 65536 -> limit 65536, no unreadable
2 HIGH: Doctor setup checks THEN: "the `hooks` line is `ok`; when the depth variable was removed, the depth line is `warn`"
3 MED: What Changes item 3 false: status line, six kill deny rules, autoMode merge rule have no row; say not reported (Decisions)
4 MED: hooks.apply puts missing GUARD in hooks step (hooks.py:178-180): process guard entry excluded from hooks row, reported by `process guard` row; scenario
5 MED: recent_errors synced block second consumer cmd_context (work_hooks.py:956): name its behaviour for unreadable log (stays silent); keep return contract safe
6 MED: Decisions: old hand-connected guard entries are not rewritten (or doctor warns on hand entry lacking the check)
7 MED: Out of Scope names fix-guard-bypass-forms (changes guard matcher, _need())
