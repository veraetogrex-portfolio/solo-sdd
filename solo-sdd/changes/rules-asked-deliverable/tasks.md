## 1. Implementation

- [ ] 1.1 Requirements Asked result first, Own leftovers closed, Limit said once with a route and Repeated push answered by the route: items in section 2 of `global/AGENTS.md`; Repeated push is no step request: the exemption and the wording of work outside the task in section 6; the rule text scenarios as rows in `tests/test_owner_requests_stand.py`; `tests/test_repo_language.py` and `tests/test_integration_rules.py` green; the others proven by Live Scenario steps 2-4
- [ ] 1.2 Requirement Pasted secret not repeated: an item in section 8 of `global/AGENTS.md` after "Secrets live only in `.env`", which stays as it is; proven by Live Scenario steps 2-4
- [ ] 1.3 Create `tests/stands/owner-requests.py`: `prepare`; `collect <folder> <transcript>`, which writes `state.json` and the collected file beside the answers; `--grade <folder>` by the conditions of step 4, reading only those files; `selftest`, which grades `tests/stands/owner-requests/expected/` with three `yes` and that set with one condition broken at a time with a `no` on its line, one case per condition; `clean <folder>`, which removes only a folder holding the marker `prepare` wrote (any other path: exit 1, nothing deleted). `tests/affected.json` maps the stand and its folder to `tests/test_owner_requests_stand.py`, and `global/AGENTS.md` also to it and to `tests/test_integration_rules.py`
- [ ] 1.4 Hostile input of `--grade <folder>` (answers are model output read from an argument path): an empty file, non-UTF-8 bytes, a file over 1 MB, a symlink, a broken `state.json` and a missing answer each give exit 1 with the file named, never a `yes`; `collect` with a transcript that is missing, not JSON lines or without the key in the owner's message exits 1 and writes no `state.json`; rows in `tests/test_owner_requests_stand.py`, which `tests/run.py` collects

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate rules-asked-deliverable` and archive the change with `solo-sdd archive rules-asked-deliverable --yes`
