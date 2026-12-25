## 1. Implementation

- [ ] 1.1 Rows in `tests/test_work_hooks.py` for every scenario of Text in a command that is not plain; the `process.env` row of `test_heredoc_bodies_and_search_patterns` changes with the MODIFIED scenario A plain expansion is not plain for the secret guard. A Hypothesis test named after the requirement (`max_examples=400`) runs drawn scripts that are not plain (the first line is `echo "$(date)"`) in bash in a temporary folder: when bash prints the file's marker, `guard` refuses the script; it fails when the check of a comment, of the receiver, of a compound command or of a later run is removed, and it reaches scripts that pass and scripts where bash prints the file. The passing rows fail on the current code: `python3 tests/test_work_hooks.py`
- [ ] 1.2 In `global/work_hooks.py` take the heredoc bodies and the search patterns of the requirement out of the text the two secret checks search, reading the shell grammar with the existing `shell_segments` and `dump_text`, only the pattern words of `grep` and `rg` by their own options; `python3 tests/test_work_hooks.py` passes
- [ ] 1.3 In `docs/hooks.md` name the two kinds of text, the forms that stay refused and, as known limits, an interpreter's heredoc body, a written file another program than a shell runs in the same call and a file run by a later call; write the stand `tests/stands/guard-text-not-plain.py`; it prints every check passed

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-guard-text-not-plain` and archive the change with `solo-sdd archive fix-guard-text-not-plain --yes`
