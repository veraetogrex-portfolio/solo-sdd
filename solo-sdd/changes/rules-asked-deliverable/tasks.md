## 1. Implementation

- [ ] 1.1 Requirements Asked deliverable first and Limit said once with a route: two items in section 2 of `global/AGENTS.md`, the side work offered in the `Proposals:` line form of section 6; `tests/test_repo_language.py` and `tests/test_integration_rules.py` green; proven by Live Scenario steps 3-4
- [ ] 1.2 Requirement Pasted secret not repeated: the first item of section 8 of `global/AGENTS.md` ("Secrets live only in `.env`") rewritten to hold the pasted secret, `.env` and the Keychain where the project keeps secrets; proven by Live Scenario steps 3-4
- [ ] 1.3 `tests/stands/owner-requests.py` (`prepare` the three scratch copies and prompts, `clean` of its own copies only, `--grade <folder>` by the three lines of step 4) with references `expected/` and `wrong/` in `tests/stands/owner-requests/`; proven by `--grade` on both references giving three `yes` and three `no`
- [ ] 1.4 Hostile input of `--grade <folder>` (answers are model output read from an argument path): an empty file, non-UTF-8 bytes, a file over 1 MB, a symlink out of the folder and a missing answer each give exit 1 with the file named, never a `yes`; tests in `tests/stands/owner-requests/test_grade.py`

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate rules-asked-deliverable` and archive the change with `solo-sdd archive rules-asked-deliverable --yes`
