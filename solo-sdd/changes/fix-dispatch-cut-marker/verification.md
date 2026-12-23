## Live Scenario

The live check runs the laid-out tool after the merge and `python3 sync.py push` (project.md Apply rules), from the merged main checkout. `python3 tests/stands/dispatch-cut-marker.py` writes three status blocks into a temporary folder it creates and removes (`VALIDATE: seq 1 500; exit 1`, `VALIDATE: printf 'a\nb\nc\nd\n'; exit 1` and `VALIDATE: printf 'a\nb\nc\n'; exit 1`, with `LIVE` and `ARCHIVE` of a temporary change; the temporary `WORKTREE` holds no `solo-sdd/` tree and `ARCHIVE` lies outside one, so `accept` runs the stated `VALIDATE` command), runs `python3 ~/.local/bin/sdd-dispatch.py accept <block>` on each and prints one line per check.

1. `python3 sync.py status` shows `ok` for `global/sdd_dispatch.py` → `~/.local/bin/sdd-dispatch.py`.
2. `python3 tests/stands/dispatch-cut-marker.py` → `long: marker yes, 498-500 yes, 497 no`, `four: marker yes, b-d yes, a no`, `short: marker no, a-c yes`, and the last line `3 of 3 checks passed`; the temporary folder is gone.

## Needs

none

## Fallback

None needed: the stand runs the laid-out script on this computer.

## Result

2026-12-23, branch `change/fix-dispatch-cut-marker` from main c82b58a7, `/usr/bin/python3`.

- Task 1.1: on the old code `test_status_comparison_long_output_cut_marker` (the long and four-line rows), `test_live_text_missing_and_tail3` (the `LIVE` marker) and `StatusComparisonCutMarkerPropertyTest.test_status_comparison_cut_marker` fail; the three-line row passes. The reviewer repeated this on a copy of HEAD.
- Task 1.2: `cut_tail` and `CUT` in `global/sdd_dispatch.py` serve the two mismatch lines of `accept`; `tail` and the three `land-local` calls are unchanged; `python3 tests/test_sdd_dispatch.py` → `OK`.
- Task 1.3: `python3 tests/stands/dispatch-cut-marker.py global/sdd_dispatch.py` → `long: marker yes, 498-500 yes, 497 no`, `four: marker yes, b-d yes, a no`, `short: marker no, a-c yes`, `folder removed: yes`, `3 of 3 checks passed`, exit 0; on the not yet laid-out `~/.local/bin/sdd-dispatch.py` it gives `1 of 3 checks passed`.
- `tests/run.py --jobs 5 --affected global/sdd_dispatch.py` → `files: 15, failed: 0`; `tests/run.py --jobs 5 --tier slow` after the last edit → `files: 44, failed: 0, seconds: 321.0`; lint prints nothing.
- Independent acceptance: 1 `Review:` round, `Important: 0`; both Nits fixed (`@example` rows for 3 and 4 lines of each field in the property, PEP 8 blank lines).

## Not Verified

nothing

## Decisions Without Owner

<!-- Filled by /spec-next. -->

- analyze (judge, CRITICAL): `land-local` shares `tail`, and a marker there would break Requirement Local land after a red check ("up to 20") and `test_red_junction` → the marker is only in the mismatch lines of `accept`; `land-local` is Out of Scope.
- analyze (judge, MEDIUM and LOW): the four-line boundary row, the stand in Impact, the counting rule and the printed form are stated.
- analyze repeat (HIGH): the `LIVE` half got its row and the property draws both fields; the failing test is named after Requirement Status comparison. (MEDIUM): the count is stated in the property, the stand's worktree holds no `solo-sdd/` tree, the stand is a What Changes item, and the `land-local` half is recorded in row H-07.
