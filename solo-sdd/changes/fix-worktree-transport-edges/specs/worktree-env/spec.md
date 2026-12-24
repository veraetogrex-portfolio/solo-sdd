## MODIFIED Requirements

### Requirement: Ignored artifacts transport
`sdd-worktree.py transport <MAIN> <WORKTREE>` SHALL carry into `MAIN` the changes of the ignored artifacts of the `setup` set:
- a file in `WORKTREE` and not in the snapshot: copy it into `MAIN`;
- a file changed in `WORKTREE` against the snapshot: a `git merge-file` merge, base the snapshot, ours `MAIN`, theirs `WORKTREE`;
- a file in the snapshot, deleted in `WORKTREE` (the change folder after the archive): delete it in `MAIN` if it matches the snapshot there, except under `changes/archive/`.

#### Scenario: Two lines in AGENTS.md
- **WHEN** after the worktree was created `MAIN` got a line of a neighbouring change, and `WORKTREE` its own line in another place of `AGENTS.md`
- **THEN** after the transfer `MAIN` has both lines, exit code 0

#### Scenario: A change archive
- **WHEN** in `WORKTREE` the change moved into `solo-sdd/changes/archive/`, and the capability spec is updated
- **THEN** `MAIN` got the archive folder, there is no active change folder, the spec is updated

#### Scenario: A conflict
- **WHEN** the same spec line was changed both in `MAIN` and in `WORKTREE`
- **THEN** exit code 3, the list names the file, no file of `MAIN` is changed

#### Scenario: Undoing the transfer
- **WHEN** the transfer passed, and the checks after merge failed
- **THEN** after `undo` the ignored artifacts of `MAIN` match the state before the transfer: the change archive is deleted, the specs and `AGENTS.md` are as before

#### Scenario: An archived folder gone from WORKTREE
- **WHEN** an archived folder of the snapshot is deleted in `WORKTREE`, changed or not in `MAIN`
- **THEN** `MAIN` keeps it, the command prints `deleted 0` and ends with code 0

#### Scenario: An empty set
- **WHEN** the set of ignored artifacts is empty
- **THEN** the command does nothing and ends with code 0

#### Scenario: Only an archived folder gone
- **WHEN** the only difference in `WORKTREE` is an archived folder of the snapshot deleted there
- **THEN** `MAIN` keeps it, the command prints `deleted 0`, not `nothing changed`, and ends with code 0

### Requirement: Worktree refresh
`sdd-worktree.py refresh <MAIN> <WORKTREE>` SHALL carry into `WORKTREE` the changes of the ignored artifacts of `MAIN` made after `setup`: a three-way merge where the base is the snapshot, ours is `WORKTREE`, theirs is `MAIN`; new files of `MAIN` are copied; a file deleted in `MAIN` (for example, a neighbouring change folder after its archive) is deleted in `WORKTREE` if it equals the snapshot there, otherwise it is a conflict and the file in `WORKTREE` stays.

#### Scenario: A neighbouring change appended to AGENTS.md
- **WHEN** after `setup` `MAIN/AGENTS.md` got a line of a neighbouring change, and `WORKTREE/AGENTS.md` its own
- **THEN** after `refresh` `WORKTREE/AGENTS.md` has both lines, the snapshot equals `MAIN/AGENTS.md`, code 0

#### Scenario: A conflict on update
- **WHEN** one spec line was changed both in `MAIN` and in `WORKTREE`
- **THEN** the file in `WORKTREE` has conflict markers, code 3, the file is named

#### Scenario: A neighbouring change went to the archive
- **WHEN** after `setup` in `MAIN` the folder `solo-sdd/changes/<neighbour>/` moved to `solo-sdd/changes/archive/<date>-<neighbour>/`, and its files in `WORKTREE` did not change
- **THEN** after `refresh` `WORKTREE` has no `solo-sdd/changes/<neighbour>/`, the neighbour's archive exists, code 0

#### Scenario: Deleted in MAIN, changed in WORKTREE
- **WHEN** a neighbouring change folder is deleted in `MAIN` after `setup`, and its file in `WORKTREE` is changed
- **THEN** `refresh` gives code 3 and names the file; `transport` gives code 3, the folder did not appear in `MAIN`; after deleting the file in `WORKTREE` `transport` gives code 0

#### Scenario: A conflict with markers
- **WHEN** a conflict arose on `refresh`
- **THEN** the file in `WORKTREE` gets conflict markers for manual resolution, the command prints the file list and ends with code 3

#### Scenario: A symlinked artifact
- **WHEN** an artifact of the snapshot is a symlink in `WORKTREE`
- **THEN** `refresh` and `transport` skip it and name it on stderr; neither writes through it nor deletes `MAIN`'s copy

### Requirement: Kept list without settings
When `solo-sdd/config` or `AGENTS.md` of `MAIN` cannot be read by its rules, `sdd-worktree.py remove` SHALL name the reason on stderr and still copy and remove: the list is built without the settings' `worktree.paths`, with the linked folders taken from the setup record `<WORKTREE>.links` (none: `node_modules` and `.venv`); a setting broken since `setup` never blocks the cleanup.

#### Scenario: Broken settings
- **WHEN** `solo-sdd/config` of `MAIN` cannot be read by its rules, `WORKTREE/.env` differs from `MAIN/.env`, and `remove` runs
- **THEN** code 0, stderr names the settings, the output has the `kept:` line naming `.env`, the worktree is removed

#### Scenario: An AGENTS.md that cannot be opened
- **WHEN** `AGENTS.md` of `MAIN` exists but cannot be opened
- **THEN** stderr names `AGENTS.md` and the reason, and the copy and removal go on

### Requirement: Individually ignored files
`sdd-worktree.py setup` SHALL include in the ignored artifact set the document files of `MAIN` (`.md`, `.txt`, `.rst`, `.adoc`) up to 1 MiB that git ignores individually, not as part of an ignored folder (`git ls-files --others --ignored --exclude-standard --directory`, entries without a trailing `/`; a file in a folder git ignores is excluded even if the folder has a tracked file), except links, the `worktree.links` folders (default `node_modules`, `.venv`) and `.env*`.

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
- **THEN** the file is not in the artifact set
