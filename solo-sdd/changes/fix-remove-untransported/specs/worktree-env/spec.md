## MODIFIED Requirements

### Requirement: Worktree removal
`sdd-worktree.py remove <MAIN> <WORKTREE>` SHALL delete the `node_modules` link folders created by `setup` (only with the `.sdd-worktree` mark) and the `.venv` link, the snapshot `<WORKTREE>.base/`, the copy `<WORKTREE>.undo/`, the record `<WORKTREE>.start` and the worktree (`git worktree remove` without `--force`: uncommitted work fails it; ignored files go, except the kept copies), without touching the folders the links point to.

#### Scenario: Cleanup
- **WHEN** the worktree was prepared by `setup` and the change is merged
- **THEN** `git worktree list` does not show the worktree, there is no snapshot, undo copy or `.start` record, `node_modules` in `MAIN` is in place

## ADDED Requirements

### Requirement: Untransported copies kept
Before deleting anything, `sdd-worktree.py remove` SHALL copy every file `transport` names as "not transported" (individually ignored, outside the set, a regular file in `MAIN` and `WORKTREE` that differs), with its mode bits, to `<common>/sdd-kept/<WORKTREE name>-<HEAD 12 hex>/<path>` (`<common>`: the absolute git common dir of `MAIN`), and print `kept: <folder>: <files>` (`, ` between files). No such file: no line, no folder.

#### Scenario: A changed ignored file kept
- **WHEN** `.env` is ignored and outside the set, `MAIN/.env` holds `A=1`, `WORKTREE/.env` holds `C=3` with mode 0600, the worktree is clean, and `remove` runs
- **THEN** code 0, the output has `kept: <absolute MAIN>/.git/sdd-kept/<WORKTREE name>-<HEAD 12 hex>: .env`, that folder's `.env` holds `C=3` with mode 0600, `MAIN/.env` holds `A=1`, the worktree is removed

#### Scenario: The same file is not kept
- **WHEN** `MAIN/.env` and `WORKTREE/.env` are the same, and `remove` runs
- **THEN** code 0, no `kept:` line, no `sdd-kept/<WORKTREE name>-<HEAD 12 hex>` folder

#### Scenario: A file only in the worktree
- **WHEN** the folder `build/` is ignored as a whole and `build/out.js` exists only in `WORKTREE`, and `remove` runs
- **THEN** it is not copied and goes with the worktree, no `kept:` line

### Requirement: Kept copy failure
If the list of untransported files cannot be built (broken settings, a git error) or a copy fails, `sdd-worktree.py remove` SHALL print the reason to stderr, end with code 1 and delete nothing; a partly written kept folder stays. A folder of the same name left by an earlier `remove` SHALL be reused, each file overwritten.

#### Scenario: The copy failed
- **WHEN** `WORKTREE/.env` differs from `MAIN/.env`, and `<MAIN>/.git/sdd-kept` is a file, so the copy fails
- **THEN** code 1 with the reason in stderr, the worktree, `<WORKTREE>.base`, `<WORKTREE>.undo`, its links and its `.start` record are in place

#### Scenario: Broken settings
- **WHEN** `solo-sdd/config` of `MAIN` cannot be read by its rules, and `remove` runs
- **THEN** code 1 with the reason in stderr, nothing is deleted

#### Scenario: A repeated remove
- **WHEN** an earlier `remove` copied `.env` and then `git worktree remove` failed, `WORKTREE/.env` now holds `D=4`, and `remove` runs again with the cause gone
- **THEN** code 0, the same kept folder's `.env` holds `D=4`, the worktree is removed
