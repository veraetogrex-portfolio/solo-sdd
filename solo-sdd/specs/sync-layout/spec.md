# sync-layout Specification

## Purpose
Deploying solo-sdd into the agent folders loses no version of a file it overwrites.

## Requirements

### Requirement: Backup never overwritten
Every `sync.py push` run that overwrites at least one existing copy SHALL save the previous texts into its own new folder `~/.local/share/solo-sdd/backup/<YYYYMMDD-HHMMSS>-<pid>-<n>/`. A backup SHALL match the previous file byte for byte. Writing a backup SHALL NOT replace an existing file. For any sequence of `push` runs and copy edits between them, every text replaced by one of the last 20 runs that wrote a backup SHALL lie in at least one kept backup.

#### Scenario: Two deployments in one second
- **WHEN** `push` replaced a foreign `~/.claude/CLAUDE.md` with the text `ORIGINAL`, the file was edited again to `EDIT2`, and `push --force` ran in the same second
- **THEN** `backup/` has two folders, one with `ORIGINAL`, the other with `EDIT2`

#### Scenario: The backup path is taken
- **WHEN** two copies from `targets.json` give the same path inside the backup folder, and `push` overwrites both
- **THEN** the first is saved and replaced, the second is untouched, an output line names it with the reason `backup already exists`, the backup file stayed the same, exit code 1

#### Scenario: A deployment without overwriting
- **WHEN** `push` only creates missing copies
- **THEN** no new folder is created in `backup/`

#### Scenario: A new backup folder
- **WHEN** `push` creates a backup folder
- **THEN** the folder is created atomically and matches no existing one

#### Scenario: The path is taken
- **WHEN** a backup path is taken
- **THEN** the destination copy is not overwritten, an output line names it with the reason `backup already exists`, the run ends with code 1

#### Scenario: A rules file turned into a block
- **WHEN** `push` turns a rules file into a managed block with the same text
- **THEN** no backup is needed: the text stayed in the file

### Requirement: State written atomically
`state.json` SHALL be written to a new file in the same folder and moved into place with an atomic replace; a run stopped at any point SHALL leave either the old or the new file whole.

#### Scenario: A stopped write
- **WHEN** the write is interrupted after the temporary file is written and before the replace
- **THEN** `state.json` holds the old text and parses

### Requirement: Broken state refused
When `state.json` exists and cannot be read, does not parse or is not a JSON object, `status`, `install`, `update`, `uninstall`, `sync pull` and `doctor` SHALL exit 1 with `fail state: <path>: <reason>` and change no file. A missing `state.json` stays a fresh deployment. A run that requirement Unknown arguments refused refuses, or answers with the usage, ends by it before the state is read.

#### Scenario: A truncated state
- **WHEN** `state.json` holds `{"skills/ship/SKILL.md"` and `solo-sdd install` runs
- **THEN** exit 1 with `fail state:`, no copy and no backup is written

#### Scenario: Doctor on a broken state
- **WHEN** `state.json` holds `[]` and `solo-sdd doctor` runs
- **THEN** the output has `fail state:` and the exit code is 1

#### Scenario: Sync pull with an unknown argument on a broken state
- **WHEN** `state.json` holds `[]` and `solo-sdd sync pull ship --bogus` runs
- **THEN** the output starts with `unknown argument --bogus`, the exit code is 2, and no file changes

### Requirement: Foreign copy kept
`install`, `update` and `push` SHALL NOT overwrite a whole-file target that has no state entry and differs from its source: they SHALL print `foreign <path>: kept (install --replace-foreign replaces it)`, lay out the rest and exit 1. With `--replace-foreign` such a file SHALL be backed up and replaced. A target equal to its source SHALL be adopted as `ok`. A rules file laid out as a block keeps its text and gets the block as before.

#### Scenario: A foreign skill
- **WHEN** `~/.claude/skills/ship/SKILL.md` was written by another tool and `solo-sdd install` runs
- **THEN** the file is byte for byte the same, the output has `foreign`, the exit code is 1, the other copies are laid out

#### Scenario: Replaced on request
- **WHEN** the same with `install --replace-foreign`
- **THEN** the file is replaced and its previous text is in a backup folder

#### Scenario: A foreign rules file
- **WHEN** `~/.claude/CLAUDE.md` holds the owner's text, has no state entry, and `solo-sdd install` runs with the global rules chosen
- **THEN** the owner's text stays in the file with the block added, no `foreign` line for it

### Requirement: Backup retention
After writing its backup folder, a run SHALL keep the 20 newest run folders in `~/.local/share/solo-sdd/backup/` by the time in their names, then by modification time, delete the older ones and print `pruned backups: <n>` when it deleted any. A run folder name is `<YYYYMMDD-HHMMSS>-<pid>-<n>` or the `<YYYYMMDD-HHMMSS>` an earlier version wrote. The current run's folder SHALL never be deleted. An entry whose name is not a run folder name SHALL be neither counted nor deleted.

#### Scenario: Many backups
- **WHEN** the backup folder holds 25 folders and a push writes one more
- **THEN** 20 folders are left, the current run's among them, the output has `pruned backups: 6`

#### Scenario: A foreign entry
- **WHEN** the backup folder holds 21 run folders and a folder `mine`, and a push writes one more
- **THEN** `mine` stays, 20 run folders are left, the output has `pruned backups: 2`

#### Scenario: Folders of an earlier version
- **WHEN** the backup folder holds 21 folders named `<YYYYMMDD-HHMMSS>` and a push writes one more
- **THEN** the two oldest of them are deleted and the output has `pruned backups: 2`

#### Scenario: A run without a backup
- **WHEN** the backup folder holds 25 run folders and a push overwrites nothing
- **THEN** all 25 stay and there is no `pruned backups` line

### Requirement: Unknown arguments refused
`sync.py status` SHALL accept only `--quiet`; `push` only `--force`, `--quiet`, `--global-rules` and `--replace-foreign`; `pull` and `solo-sdd sync pull` only one name and `--from <place>`. `--help` or `-h`, alone or anywhere after one of these commands, SHALL print the usage, exit 0 and write nothing, also next to an unknown argument. Otherwise any other argument SHALL give `unknown argument <arg>`, the usage and exit 2 before the state is read or a file is written.

#### Scenario: Help on push
- **WHEN** `python3 sync.py push --help` runs on an empty temporary home
- **THEN** the usage is printed, the exit code is 0, and the home has no file

#### Scenario: Help next to an unknown argument
- **WHEN** `python3 sync.py push --bogus --help` runs on an empty temporary home
- **THEN** the usage is printed, the exit code is 0, and the home has no file

#### Scenario: An unknown option on push
- **WHEN** `python3 sync.py push --frobnicate` runs on an empty temporary home
- **THEN** the output starts with `unknown argument --frobnicate` and holds the usage, the exit code is 2, and the home has no file

#### Scenario: An unknown option before a broken state
- **WHEN** `state.json` holds `[]` and `python3 sync.py push --bogus` runs
- **THEN** the output starts with `unknown argument --bogus`, not `fail state:`, the exit code is 2, and the home is byte for byte the same

#### Scenario: An unknown option on pull
- **WHEN** a deployed copy of a skill was edited in place and `solo-sdd sync pull <skill> --bogus` runs
- **THEN** the exit code is 2, the repository source of the skill is byte for byte the same, and so is the home

#### Scenario: A prefix of a known option
- **WHEN** `python3 sync.py push --forc` or `push --force=yes` runs
- **THEN** it is refused as an unknown argument with exit 2 and no file written

### Requirement: Backup keeps the mode of its original
A backup of the layout and of the hook settings SHALL have exactly the permission bits of its original, whatever the umask, and at no moment a bit the original lacks. Both SHALL be created by one function.

#### Scenario: A private settings file
- **WHEN** `~/.claude/settings.json` has mode 0600, and `solo-sdd install --hooks` changes it
- **THEN** the backup file has mode 0600

#### Scenario: A private agent file
- **WHEN** a deployed copy with mode 0600 is replaced by `sync.py push`
- **THEN** its backup has mode 0600 and the bytes of the replaced copy

#### Scenario: The mode at creation
- **WHEN** the umask is 022, the original has mode 0600, and the backup file has just been created and is still empty
- **THEN** it has no permission bit the original lacks

#### Scenario: A strict umask
- **WHEN** the umask is 077 and the original has mode 0644
- **THEN** the finished backup has mode 0644

### Requirement: The wrapper imports only its own package
`sync.py` SHALL import the package only from the folder it lies in; the copy an installed package holds (`solo_sdd/data/sync.py`) SHALL import that package.

#### Scenario: A planted module above
- **WHEN** the folder two levels above the repository holds a `json.py` that writes a marker file, and `python3 sync.py status` runs
- **THEN** there is no marker file, and the output is that of `python3 -m solo_sdd status` without its first line `source: <path> <version>`

#### Scenario: Run through a link
- **WHEN** `sync.py` runs through a symbolic link in another folder that holds a `json.py` and a `solo_sdd/layout.py`, each writing a marker file
- **THEN** there is no marker file, exit 0 and the rows are those of the real folder

#### Scenario: The copy inside an installed package
- **WHEN** `python3 <folder>/solo_sdd/data/sync.py status` runs, where `<folder>` holds an unpacked wheel that is on no import path
- **THEN** exit 0 and a row for each copy of the map

### Requirement: An unreachable copy is not a deleted one
Every removal of recorded copies SHALL take a copy as gone only when the system answers that its path does not exist; a link is there even when its target is not. A copy whose path it cannot look up or read is unreachable: it SHALL keep the record, name the path with the system's reason and exit 1. `uninstall --purge` with such a copy SHALL keep the data folder and the schema, and print `fail purge: <path> not reached`.

#### Scenario: A closed folder
- **WHEN** a recorded copy lies in a folder with mode 000, and `uninstall`, or `sync.py push` after the integration skill it came from is gone, runs
- **THEN** a `no access` line names the copy with `Permission denied`, exit 1, the record stays, and a repeat after the folder is opened removes the copy and the record

#### Scenario: A retired copy in a closed folder
- **WHEN** a recorded copy an earlier version laid out and this one does not (`~/.local/bin/openspec-after-update.py`) lies in a folder with mode 000, and `sync.py push` runs
- **THEN** a `kept` line names it with `Permission denied`, exit 1, the record stays, and a repeat after the folder is opened removes the copy and the record

#### Scenario: Uninstall with a retired copy
- **WHEN** the same recorded retired copy lies in the closed folder, and `uninstall` runs
- **THEN** a `no access` line names it, exit 1, the record stays, and a repeat after the folder is opened removes the copy and the record

#### Scenario: A retired path without a record
- **WHEN** `~/.local/bin` has mode 000, the state has no record of a retired path in it, and `sync.py push` of a map that lays nothing there runs
- **THEN** no line names the retired path, exit 0

#### Scenario: A link without its target
- **WHEN** a recorded copy is now a link to a missing file, and `uninstall` runs
- **THEN** a `no access` line names it, exit 1, the link and the record stay

#### Scenario: A deleted copy
- **WHEN** a person deleted a recorded copy together with its folder, and `uninstall` runs
- **THEN** no line names it, exit 0, the record is gone; the same when a file now stands in place of the folder

#### Scenario: A copy that is not UTF-8
- **WHEN** a recorded copy was overwritten with bytes that are not UTF-8, and `uninstall --purge` runs
- **THEN** a `no access` line names it with `not UTF-8`, exit 1, the copy stays and no `fail purge:` line is printed: it was reached and is an edit

#### Scenario: Purge with a closed folder
- **WHEN** a recorded copy lies in a folder with mode 000, and `solo-sdd uninstall --purge` runs
- **THEN** exit 1 with `fail purge: <path> not reached`, the state file and `backup/` stay, and a repeat after the folder is opened removes the copy and the data

### Requirement: A retired copy that cannot be deleted
When a recorded copy that the current version no longer lays out equals its last layout and the system refuses to delete it, `sync.py push`, `solo-sdd install` and `solo-sdd update` SHALL print a `kept` line with the path, `not deleted` and the system's reason, keep its record and exit 1. The other copies are laid out.

#### Scenario: A folder without the write right
- **WHEN** a recorded retired copy (`~/.local/bin/openspec-after-update.py`) equals its last layout, its folder has mode 555, every copy the map lays there is up to date, and `sync.py push` runs
- **THEN** exit 1, the line has the path, `not deleted` and `Permission denied` and no `not readable`, the record stays, and a repeat after the folder gets mode 755 removes the copy and the record with exit 0; `solo-sdd install` and `solo-sdd update` in that state give the same line and exit 1

#### Scenario: Another copy is missing
- **WHEN** the same folder has mode 555, a copy the map lays in another folder is missing, and `sync.py push` runs
- **THEN** the missing copy is laid out in the same run, exit 1

#### Scenario: An edited retired copy
- **WHEN** the same copy was edited in place and `sync.py push` runs
- **THEN** the `kept` line names the drift and the exit code is 0, as before
