## ADDED Requirements

### Requirement: Backup keeps the mode of its original
A backup of the layout and of the hook settings SHALL be created with the permission bits of its original, without a moment with wider ones.

#### Scenario: A private settings file
- **WHEN** `~/.claude/settings.json` has mode 0600, and `solo-sdd install --hooks` changes it
- **THEN** the backup file has mode 0600

#### Scenario: A private agent file
- **WHEN** a deployed copy with mode 0600 is replaced by `sync.py push`
- **THEN** its backup has mode 0600 and the bytes of the replaced copy

#### Scenario: The mode at creation
- **WHEN** the umask is 022, the original has mode 0600, and the mode of the new backup is read before its first byte is written
- **THEN** it has no permission bit the original lacks

### Requirement: The wrapper imports only its own package
`sync.py` SHALL import the package only from the folder it lies in.

#### Scenario: A planted module above
- **WHEN** the folder two levels above the repository holds a `json.py` that writes a marker file, and `python3 sync.py status` runs
- **THEN** there is no marker file, and the output is that of `python3 -m solo_sdd status` without its first line `source: <path> <version>`

### Requirement: An unreachable copy is not a deleted one
Removal of copies SHALL take a copy as gone only when it does not exist. For a copy it cannot reach it SHALL keep the record, name the path with the reason and exit 1. `uninstall --purge` with such a copy SHALL keep the data folder and print `fail purge: <path> not reached`.

#### Scenario: A closed folder
- **WHEN** a recorded copy lies in a folder with mode 000, and the uninstall or the removal of its source runs
- **THEN** the output names the copy, the exit code is not 0, the record stays, and a repeat after the folder is opened removes it

#### Scenario: Purge with a closed folder
- **WHEN** the same copy, and `solo-sdd uninstall --purge` runs
- **THEN** exit 1 with `fail purge:` and the path, the state file stays, and a repeat after the folder is opened removes the copy and the data
