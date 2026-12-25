## 1. Implementation

- [ ] 1.1 Rows for the scenarios in `tests/test_process_format.py` and `tests/test_process_cli.py`, and a Hypothesis test named after Comments in a spec (`max_examples` 200, no process per example) that compares what `validate` counts with what `archive` writes, and one named after Archive keeps main spec comments that finds each comment outside a changed requirement verbatim in the written spec, both drawing open comments, comments with several blank lines in a row, code blocks and `<!--` in code spans; the stand `tests/stands/commented-delta.py`; they fail on the current code: `python3 tests/test_process_format.py`, `python3 tests/test_process_cli.py`
- [ ] 1.2 In `solo_sdd/process_format.py` the one reader of a document without comments for deltas and main specs, taking lines, used by `check_spec`, `has_delta`, `changed_by_open`, `read_doc` and by `split_main` in `solo_sdd/process_cli.py` (through it `list --specs`, `dry_run`, `archive` and the check of the written spec), which finds headers in the blanked lines and cuts the original lines by the same indexes; `collapse` leaves blank lines inside a comment, RENAMED replaces only the name in the header line; its copy in `global/sdd_dispatch.py` by `python3 scripts/sync_blocks.py`; `python3 tests/test_process_format.py`, `python3 tests/test_process_cli.py` and `python3 -m solo_sdd validate --all` pass

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-commented-delta` and archive the change with `solo-sdd archive fix-commented-delta --yes`
