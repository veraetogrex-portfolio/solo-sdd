# Tasks

## 1. Fix

- [ ] 1.1 **Requirement: A review launched in the background**: rows of the scenarios in the stand `tests/stands/archive-gates.py`, the lines copied from a real transcript with ids and texts replaced, run through the hook's own entry; the first row passes the archive on the current code
- [ ] 1.2 The launch and the notice as events of `transcript_events`, its copy in `global/sdd_eval.py` by `scripts/sync_blocks.py`; who wrote a line is read from its fields (`type`, `origin.kind`, `attachment.type`, `attachment.commandMode`), never from its text; a broken line is skipped as now
- [ ] 1.3 The refusal names a review that still runs apart from one that never ran; `docs/hooks.md` and step 7a say that the archive waits for the end of a background review

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-archive-gate-launched-review` and archive the change with `solo-sdd archive fix-archive-gate-launched-review --yes`
