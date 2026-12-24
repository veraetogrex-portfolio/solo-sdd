## 1. Implementation

- [ ] 1.1 Tests in `tests/test_sdd_worktree.py`, failing on the current code: a kept archived folder alone prints `transported: copied 0, merged 0, deleted 0`; a symlinked file on `transport` and on `refresh`; the property test `test_symlinked_artifacts_property` (a file link, a broken link, a link of a folder on the path; `MAIN`'s copy same, changed or deleted; it fails when the symlink check is removed from `plan` or from `refresh`); an unopenable `AGENTS.md` (mode 000, a folder, a broken link) for `setup`, `refresh`, `plan` and `transport` (code 1, the reason on stderr, no file of `MAIN`, `WORKTREE` or the snapshot changed) and for `remove`. The rows `transported: nothing changed` and `vendor/notes.md` (`worktree.links: node_modules, vendor`) guard existing behaviour and pass at once: `python3 tests/test_sdd_worktree.py`. The stand `tests/stands/worktree_edges.py` of the Live Scenario
- [ ] 1.2 In `global/sdd_worktree.py`: the kept archived folder in the result line; one function that tells a path is or runs through a symlink, used by `plan` and `refresh`, with the names on stderr and in the `not transported:` line; the docstring says so. The rows of items 1 and 2 pass
- [ ] 1.3 In `section` of `global/sdd_worktree.py` an `AGENTS.md` that exists but cannot be opened raises `BrokenSettings`, which `remove` already handles; in `global/sdd_pr.py` `ship` and `land` print the script's stderr after code 0, with a row for each in `tests/test_sdd_pr.py` that fails on the current code, and a row for `land` with an unopenable main `AGENTS.md`; `python3 tests/test_sdd_worktree.py` and `python3 tests/test_sdd_pr.py` pass

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-worktree-transport-edges` and archive the change with `solo-sdd archive fix-worktree-transport-edges --yes`
