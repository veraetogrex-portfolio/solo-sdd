# Tasks

## 1. Fix

- [ ] 1.1 **Requirement: Time of many heredoc markers**: both scenarios with the bound read by `cpu()` of `tests/cpu_clock.py`, failing on the current code; a row of the stand `tests/stands/command-guards.py`: the `guard` entry of `work_hooks.py` and `process-guard.py` get a Bash call with 8,000 markers on stdin, and each answers within the 10 s of the host with the verdict of the same command with one marker
- [ ] 1.2 **Requirement: Time of many heredoc markers** (in the test name): a property-based test (Hypothesis, `max_examples=300`, pure text), an open quote, a marker at the line end and a marker inside a body among its pieces: for commands made of markers, quotes, `\`, separators, pipes and bodies the new reader gives the text the reader of 38d53aac gives; that reader stands in the test as a copy; it fails when a quote state is dropped
- [ ] 1.3 One pass over the line gives the quote state and the part of every marker, and one from the last part to the first whether each part's text runs (`runs_text`), once per part; the copy in `global/process-guard.py` by `scripts/sync_blocks.py`

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-heredoc-marker-time` and archive the change with `solo-sdd archive fix-heredoc-marker-time --yes`
