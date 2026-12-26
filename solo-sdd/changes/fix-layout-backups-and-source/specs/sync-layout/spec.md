## ADDED Requirements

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
