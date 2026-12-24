## 1. Implementation

- [x] 1.1 Rows in `tests/test_sdd_eval.py` for Requirement Oracle tests and comparison: the copy's `Tests` row edited to `true`, and `oracle`, `project`, `main`, `tests`, `oracle_prepare` and `spec_notes` edited in `.sdd-eval` or the file deleted, leave a failing oracle test failed and the spec lines of the report as set up; they fail on the current code: `python3 tests/test_sdd_eval.py`
- [x] 1.2 `setup` in `global/sdd_eval.py` writes `<folder>/runs/<id>.setup.json` (scenario "The copy mark and the output"); `compare` takes `oracle`, `project`, `main`, `tests`, `oracle_prepare`, `spec_notes` and `test_command` only from it, `label_metrics` the main branch too; rows for a missing and an unreadable record give code 3 with the copy name and no report (the case of `test_copy_without_meta_is_code_3`), the wrong `main` of `test_oracle_failure_no_traceback` moves into the record; `test_setup_copy` checks the record; `python3 tests/test_sdd_eval.py` passes
- [x] 1.3 `tests/stands/eval-replay.py`: the replayed run of one change edits the `Tests` row and `.sdd-eval` of its copy, and `compare` still names its failed oracle test; `tests/stands/eval-process-signals.py` writes the record for its toy copies; both exit 0 (the count of 8 copies stops counting `runs/`); `tests/eval/README.md` names the record

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-eval-grading-inputs` and archive the change with `solo-sdd archive fix-eval-grading-inputs --yes`
