## Live Scenario

1. `python3 tests/stands/owner-paths.py`: the real `global/sdd_pr.py`, `global/sdd_dispatch.py` and `global/sdd_worktree.py` on real git, with a fake `gh` only: a PR renaming the `## Delivery` heading gets code 8 naming `AGENTS.md` on `merge` with no PUT, and a WORKTREE edit of the ignored `notes/plan.md` under `delivery.owner-only: notes/**` gets code 8 naming it on `land` and `land-local`, main unchanged; the last line is `total: N of N`.
2. `python3 tests/test_sdd_pr.py` and `python3 tests/test_sdd_dispatch.py` pass, their new rows included.

## Needs

none

## Fallback

Not needed: the scenario needs nothing external.

## Result

2026-12-24, Python 3.9.6 (`/usr/bin/python3`: the default `python3` 3.15 of this machine has no hypothesis).

- The new rows and stand scenarios failed on the old code (11 failures; the stand 10 of 14: `land`, `land-local` and `merge` gave code 0) and pass on the new.
- `python3 tests/stands/owner-paths.py`: `total: 19 of 19`.
- `python3 tests/run.py --jobs 5 --tier slow`: exit 0, 44 files, 0 failed.
- Lint without output, `solo-sdd validate --all` 0 errors.
- Independent acceptance: 3 rounds, Important 3, 1, 0; all closed.

Suite: 309 (stale-map-helper-importers) -> 370


## Not Verified

- The raw `contents` answer of the real GitHub API: the stand and the tests fake `gh`; a wrong answer there stops the merge (code 8 or 1), it does not open the gate.

## Decisions Without Owner

- analyze: the kept findings of the plan-time run are in `analyze-plan.md`, not fixed at plan time → 17 changes were planned in one session; the orchestrator fixes every kept CRITICAL and HIGH at `spec-next` step 4a, before the first code edit, together with its own outside run.
- analyze (step 4a, judge J1): the Live Scenario was only unit tests → the stand `tests/stands/owner-paths.py` runs the real commands and reads their printed code 8 lines — under the dispatcher the stand runs the repository's `global/` scripts, the files `sync.py push` deploys; the dispatcher pushes after merge.
- analyze (J2, plan 2): no single place for the owner check → `owner_paths` of `global/sdd_pr.py`, called by `owner_gate` and `owner_wait`.
- analyze (J3, plan 1): head `AGENTS.md` source and failure → `gh api .../contents/AGENTS.md?ref=<head sha>` with the raw media type for `merge` and `land`, HTTP 404 is absent (a rename away gives code 8), any other failure code 1; `land-local` reads `git ls-tree -z <branch> -- AGENTS.md` (empty: absent; a failure: code 1, as for `merge`), then `git show`. The patch check of the item stays as a second trigger: a large patch still waits.
- analyze (J5, plan 3): the transport set → a read-only subcommand `sdd-worktree.py plan` prints the keys of `put` and the entries of `drop` and `bad` of its `plan(main, wt)`, NUL-ended; `bad` is included because a conflict resolved later would be carried; a non-zero code gives code 1, nothing merged. Rejected while coding: loading the module by path (`analyze-plan.md`, item 3): its git calls would run in `land-local` without the timeout the main requirement Command timeouts demands.
- analyze (J6, plan 6): the pr-tool body is at 487 of 500 characters → the new behaviour is the ADDED requirement Owner check of the head item and carried files; Owner-only paths gate is unchanged, so its MODIFIED copy is dropped.
- analyze (J10, plan 5): a PR path with a `..` part or a line break → code 1 in `owner_paths`, so `land-local` refuses such a branch path too; the existing row that expected such names to merge now expects code 1, by the ADDED requirement.
- analyze (J12): `fix-worktree-transport-edges` changes what `plan` carries; no requirement is shared, so no Depends On: whichever merges later runs on the other's plan.
- analyze (J4, J7, J8, J13 to J16, J18) dropped by the judge; J13 (the 3000-file PR list limit) is outside this change and named in Out of Scope.
- analyze repeat (A2): main `AGENTS.md` unreadable and the PR changes `AGENTS.md` → the comparison is skipped, as the main requirement drops an unreadable main item; rejected: code 8 on every such PR, which would block all AGENTS.md edits in a project whose main copy cannot be read.
- analyze repeat (A3): a head copy that is not UTF-8 → decoded with replacement characters and compared (a broken item differs: code 8); rejected: code 1, which would hide that the item itself changed.
- `solo-sdd/config` among the carried paths does not wait by itself → the main scenarios The config outside git and An ignored config the main branch now tracks already decide it (`carried_config`); the carried paths are matched against the owner-only patterns only.
- review round 1: the merge may widen what the transfer carries, and `land` of a merged PR skipped the gate → the ADDED requirement Owner check right before the transfer; `land --after-merge`, the step a person runs after merging, names the files and carries them; rejected: refusing there too, which would leave no way to finish an approved change.
- review round 2: a carried `solo-sdd/config` is matched by the transfer plan, not by main's ignore state.
- review Nits dropped: `rule_touched` still reads the patch (it only adds stops, existing assertions hold it); `except AttributeError` in `owner_wait` fails safe with code 1; `carried_config` stays: `LandOwnerPaths.test_land_config_outside_git` needs it in a tree the plan leaves out; the old-item branch of `transfer_hits` has no test: it only adds a stop.
- review Pre-existing, for separate changes: `owner_hits` is case-sensitive on a case-insensitive disk (`Notes/x` passes `notes/**`); a main `AGENTS.md` that is not UTF-8 skips the item comparison.
