## 1. Implementation

- [x] 1.1 Class `TrackedTreeTests` in `tests/test_sdd_eval.py` with a project that tracks its tree. Rows for "The archive is in git" (the copy, a worktree made from it, an `openspec/` archive at the base, `git log --all`, `git status --short`, a new archive folder added and committed, no `CLAIM` tracked at the base in the change's own folder) and for "A tracked dependency"; both fail on the current code: `/usr/bin/python3 tests/test_sdd_eval.py TrackedTreeTests`. The property test `test_replay_copy_per_change_holds_no_other_change` (requirement "Replay copy per change", `max_examples` through `marks.examples`) draws the archive, the open changes and the dependencies, no other change included, and asserts for two runs that the copy holds the change and its dependencies only and that `HEAD` and the tree hash are equal; it fails on the current code and on the mutation "the open changes stay"
- [x] 1.2 `build_copy` of `global/sdd_eval.py` names the other changes the base tracks in the copy's sparse checkout, so that git shows no deletion, `HEAD` stays the base and a worktree made from the copy inherits it; the change's own folder is replaced, not overlaid; the test file passes; the limitation in `tests/eval/README.md` says what still holds. What a tracked `AGENTS.md` does in `land-local` goes into `Not Verified`

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-eval-copy-archive` and archive the change with `solo-sdd archive fix-eval-copy-archive --yes`
