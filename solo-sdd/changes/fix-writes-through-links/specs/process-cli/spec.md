# process-cli Delta

## ADDED Requirements

### Requirement: Archive writes through no link
`solo-sdd archive` SHALL write a main spec through a new file whose name no file of the project has, and SHALL refuse, changing no file, when `solo-sdd/`, a main spec it would write, the change folder, the archive folder or a folder between the project root and one of them is a symlink: exit 1 with the path and its target. A failed archive SHALL remove no file but its own new one.

#### Scenario: A planted temporary file
- **WHEN** `solo-sdd/specs/cap/spec.md.tmp` is a link to a file outside the project and `archive demo --yes` writes `cap`
- **THEN** the outside file keeps its bytes, the main spec is a regular file with the new text, exit 0

#### Scenario: A linked spec
- **WHEN** `solo-sdd/specs/cap/spec.md`, `solo-sdd/specs/cap` or `solo-sdd/specs` is a link, also a broken one, or `solo-sdd` is a link, and the change writes `cap`
- **THEN** exit 1 naming the link, the outside file, the main specs and the change folder are byte for byte the same

#### Scenario: A linked change or archive folder
- **WHEN** `solo-sdd/changes`, `solo-sdd/changes/demo` or `solo-sdd/changes/archive` is a link and `archive demo --yes` runs
- **THEN** exit 1 naming the link, nothing is moved and no file changes

#### Scenario: A file of the old temporary name after a failure
- **WHEN** the project holds its own `solo-sdd/specs/cap/spec.md.tmp` and the write or the move of `archive demo --yes` fails
- **THEN** exit 1, that file and every spec are byte for byte the same, no new file is left
