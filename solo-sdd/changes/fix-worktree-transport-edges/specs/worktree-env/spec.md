## ADDED Requirements

### Requirement: Transport result line
`sdd-worktree.py transport` that ends with code 0 SHALL print `transported: copied <n>, merged <n>, deleted <n>`; it SHALL print `transported: nothing changed` instead only when no file is written or deleted and no archived file that `MAIN` still has is gone from `WORKTREE`.

#### Scenario: Only an archived folder gone
- **WHEN** the only difference in `WORKTREE` is an archived folder of the snapshot deleted there
- **THEN** `MAIN` keeps it, the command prints `transported: copied 0, merged 0, deleted 0` and ends with code 0; `<WORKTREE>.undo` of an earlier transfer stays

#### Scenario: Nothing differs
- **WHEN** `WORKTREE` equals the snapshot
- **THEN** the command prints `transported: nothing changed` and ends with code 0

### Requirement: Symlinked artifacts
`sdd-worktree.py transport`, `plan` and `refresh` SHALL skip an artifact whose path in `WORKTREE` is a symlink or runs through a symlinked folder: `MAIN`'s copy, the snapshot, the link and its target stay as they are. `transport` and `refresh` SHALL name each skipped artifact on stderr, and `transport` also as `<path> (symlink)` in its `not transported:` line; the skip alone does not change the exit code. `remove` keeps no copy of it.

#### Scenario: A symlinked file
- **WHEN** an artifact of the snapshot is a symlink in `WORKTREE`, `MAIN`'s copy is changed or not, and another artifact is changed in `WORKTREE`
- **THEN** `transport` ends with code 0, stderr names the symlink, stdout has `not transported: <path> (symlink)`, `MAIN`'s copy is as before, the other artifact is carried

#### Scenario: A symlinked file on refresh
- **WHEN** an artifact changed or deleted in `MAIN` after `setup` is a symlink in `WORKTREE`, and another artifact is changed in `MAIN`
- **THEN** `refresh` ends with code 0 and names the symlink on stderr; the link, its target and the snapshot's copy are as before, the other artifact is carried

#### Scenario: A symlinked folder on the path
- **WHEN** a folder on the path of an artifact is a symlink in `WORKTREE`
- **THEN** `transport` and `refresh` treat every artifact under it as a symlinked file

#### Scenario: A symlink outside the snapshot
- **WHEN** a symlink that git ignores appears in `WORKTREE` under an artifact root after `setup`, whether or not `MAIN` has a file at its path
- **THEN** `refresh` and `transport` name it the same way, a link of a folder by the folder's path, code 0; the links `setup` made are not named

#### Scenario: Only a symlink differs
- **WHEN** a symlinked artifact that git ignores is the only difference in `WORKTREE`
- **THEN** `transport` prints `not transported: <path> (symlink)`, then `transported: nothing changed`, code 0; `remove` then prints no `kept:` line for it and removes the worktree

### Requirement: Unopenable AGENTS.md
When `AGENTS.md` of `MAIN` exists but cannot be opened (no read permission, a folder, a broken link), `sdd-worktree.py setup`, `refresh`, `plan` and `transport` SHALL end with code 1, name the file and the reason on stderr and carry no artifact in either direction. An absent `AGENTS.md` SHALL mean the settings of `solo-sdd/config` and the defaults.

#### Scenario: Transport with an unopenable file
- **WHEN** `AGENTS.md` of `MAIN` cannot be opened, and an artifact is changed in `WORKTREE`
- **THEN** `transport` and `plan` end with code 1, stderr names `AGENTS.md` and the reason, `MAIN` is unchanged

## MODIFIED Requirements

### Requirement: Kept list without settings
When `solo-sdd/config` or `AGENTS.md` of `MAIN` cannot be read by its rules, `sdd-worktree.py remove` SHALL name the reason on stderr and still copy and remove: the list is built without the settings' `worktree.paths`, with the linked folders taken from the setup record `<WORKTREE>.links` (none: `node_modules` and `.venv`); a setting broken since `setup` never blocks the cleanup.

#### Scenario: Broken settings
- **WHEN** `solo-sdd/config` of `MAIN` cannot be read by its rules, `WORKTREE/.env` differs from `MAIN/.env`, and `remove` runs
- **THEN** code 0, stderr names the settings, the output has the `kept:` line naming `.env`, the worktree is removed

#### Scenario: An AGENTS.md that cannot be opened
- **WHEN** `AGENTS.md` of `MAIN` exists but cannot be opened, `WORKTREE/.env` differs from `MAIN/.env`, and `remove` runs
- **THEN** code 0, stderr names `AGENTS.md` and the reason, the output has the `kept:` line naming `.env`, the worktree is removed

### Requirement: Individually ignored files
`sdd-worktree.py setup` SHALL include in the ignored artifact set the document files of `MAIN` (`.md`, `.txt`, `.rst`, `.adoc`) up to 1 MiB that git ignores individually, not as part of an ignored folder (a file in a folder git ignores is excluded even if the folder has a tracked file), except links, files in the `worktree.links` folders (default `node_modules`, `.venv`) and `.env*`.

#### Scenario: A project document under .gitignore
- **WHEN** in `MAIN` `docs/` is under git, and `docs/architecture.md` is in `.gitignore`; the change appended a line to it in `WORKTREE`, and meanwhile a neighbouring change appended another line in `MAIN`
- **THEN** after `transport` `MAIN/docs/architecture.md` has both lines, code 0

#### Scenario: An ignored folder does not get into the set
- **WHEN** in `MAIN` the folders `out/` and `.cache-data/` with files inside are ignored
- **THEN** `setup` does not copy them, `transport` neither carries nor names them

#### Scenario: An ignored folder with a tracked file
- **WHEN** the folder `out/` is in `.gitignore`, `out/keep.txt` is tracked, and `out/app.md` lies next to it
- **THEN** `setup` does not copy it, `transport` neither carries nor names it

#### Scenario: A generated file and settings
- **WHEN** `tsconfig.tsbuildinfo` and `.env` are ignored individually, and both are changed in `WORKTREE`
- **THEN** `setup` did not copy them; `transport` does not touch them in `MAIN`, names `tsconfig.tsbuildinfo` and `.env` in the line "not transported", code 0

#### Scenario: A large document
- **WHEN** an individually ignored `docs/dump.md` of 5 MiB is changed in `WORKTREE`
- **THEN** `transport` does not carry it, prints "not transported: docs/dump.md" and ends with code 0

#### Scenario: A conflict in a document
- **WHEN** one line of `docs/architecture.md` was changed both in `MAIN` and in `WORKTREE`
- **THEN** `transport` gives code 3 and names the file, `MAIN` is not changed

#### Scenario: How individually ignored files are found
- **WHEN** `setup` collects individually ignored files
- **THEN** it takes the entries of `git ls-files --others --ignored --exclude-standard --directory` without a trailing `/`; a file in a folder git ignores is excluded even if the folder has a tracked file

#### Scenario: Linked folders from the setting
- **WHEN** `worktree.links` is `node_modules, vendor`, and `vendor/notes.md` is ignored individually
- **THEN** `setup` does not take the file into the set: neither `WORKTREE/vendor` nor the snapshot holds a copy of it, `WORKTREE/vendor` is the link to `MAIN/vendor`
