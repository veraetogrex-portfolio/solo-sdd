## 1. Implementation

- [ ] 1.1 Rows in `tests/test_work_hooks.py` for Requirements Agent cannot enable override, Forced push refused, Secret file reads in Bash and Known bypasses of the merge guard: the three `tee` forms, `git push --mirror`, a `Monitor` call with `tail -f .env`, `git push --force` and `gh pr merge 5` refused, the GraphQL mutation passes; a row in `tests/test_cli.py` that the installed guard matcher holds `Monitor`. They fail on the current code: `python3 tests/test_work_hooks.py`
- [ ] 1.2 Fix the `tee` check of `global/work_hooks.py` to read every word of the `tee` segment, and add `--mirror` to the forced push forms; `python3 tests/test_work_hooks.py` passes
- [ ] 1.3 Add `Monitor` to the `guard` matcher of `solo_sdd/hooks.py` and run the Bash checks of `cmd_guard` for it; name the GraphQL merge in the known bypasses of `docs/hooks.md`; `python3 tests/test_work_hooks.py` and `python3 -m unittest test_cli.Hooks` from `tests/` pass

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-guard-bypass-forms` and archive the change with `solo-sdd archive fix-guard-bypass-forms --yes`
