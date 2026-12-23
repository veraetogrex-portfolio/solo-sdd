## 1. Implementation

- [ ] 1.1 Move the module-body import reader of `missing_imports` in `tests/run.py` into `body_imports(files)` returning `{module: [files]}`, called by `missing_imports`; behaviour unchanged. Proof: `cd tests && python3 test_runner.py` passes (the import-check tests keep every assertion)
- [ ] 1.2 Before any edit of `tests/test_runner.py`, run Live Scenario step 1 and note its output for Result. Then in `test_a_stale_map` of `tests/test_runner.py`, take the importers of each module `tests/<name>.py` the suite imports from `run_mod.body_imports` over the suite, and assert, before the `tests/marks.py` equality, that each module's file key (an absent key counts as empty) names all its importers, the failure naming the module and the missing files; the `tests/marks.py` equality reads its importers from the same reader. Add `tests/test_providers.py` under `tests/marks.py` in `tests/affected.json`. Proof: Live Scenario steps 2-4a
- [ ] 1.3 `python3 tests/run.py --jobs 5 --tier slow`, `python3 -m pyflakes solo_sdd global scripts sync.py` without output, `python3 -m solo_sdd validate --all`

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate stale-map-helper-importers` and archive the change with `solo-sdd archive stale-map-helper-importers --yes`
