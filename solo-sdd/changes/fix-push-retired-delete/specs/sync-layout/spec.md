## ADDED Requirements

### Requirement: A retired copy that cannot be deleted
When a recorded copy that the current version no longer lays out equals its last layout and the system refuses to delete it, `sync.py push` and `solo-sdd install` SHALL print a `kept` line with the path, `not deleted` and the system's reason, keep its record and exit 1. The other copies are laid out.

#### Scenario: A folder without the write right
- **WHEN** a recorded retired copy (`~/.local/bin/openspec-after-update.py`) equals its last layout, its folder has mode 555, every copy the map lays there is up to date, and `sync.py push` runs
- **THEN** exit 1, the line has the path, `not deleted` and `Permission denied` and no `not readable`, the record stays, and a repeat after the folder gets mode 755 removes the copy and the record with exit 0; `solo-sdd install` in that state gives the same line and exit 1

#### Scenario: An edited retired copy
- **WHEN** the same copy was edited in place
- **THEN** the `kept` line names the drift and the exit code is 0, as before
