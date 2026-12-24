## 1. Implementation

- [ ] 1.1 Rows in `tests/test_work_hooks.py` for every scenario the deltas add: the `tee` forms refused, behind a runner and with a heredoc too, and the three passing ones, `--mirror` and `--mir` refused, `git -c remote.origin.mirror=true push origin` and the GraphQL mutation pinned as passing, the refused `Monitor` forms with the Bash reason, a plain watch, a watch of another session's CLAIM, unreadable `Monitor` input, broken and long input around `tee`; a Hypothesis test named after Monitor commands guarded, which draws refused and passing commands with wrappers and separators and finds the same answer for `Monitor` and Bash (it fails when one check skips `Monitor`); a row that `docs/hooks.md` names `Monitor`, `--mirror`, the configured mirror and `mergePullRequest`; `Monitor` in the matcher rows of `tests/test_cli.py`. The rows of the refused forms fail on the current code: `python3 tests/test_work_hooks.py`
- [ ] 1.2 In `global/work_hooks.py` read the words after a `tee`, wherever it stands in a command, through the readers of the merge guard, keeping the old forms, and add `--mirror` to the forced push options; `python3 tests/test_work_hooks.py` passes
- [ ] 1.3 Add `Monitor` to the `guard` matcher of `solo_sdd/hooks.py`, and in `global/work_hooks.py` to `SECRET_TOOLS` and to the Bash branch of `cmd_guard`, without the CLAIM note; in `docs/hooks.md` name `Monitor`, `--mirror`, the configured mirror and the GraphQL `mergePullRequest` in the lists of forms and known bypasses; write the stand `tests/stands/monitor-guard.py`; `python3 tests/test_work_hooks.py` and `python3 tests/test_cli.py` pass

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-guard-bypass-forms` and archive the change with `solo-sdd archive fix-guard-bypass-forms --yes`
