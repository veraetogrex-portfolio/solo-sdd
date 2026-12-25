# process-cli Delta

## ADDED Requirements

### Requirement: Archive writes through no link
`solo-sdd archive` SHALL write a main spec through a new file whose name no file of the project has, and SHALL refuse, changing no file, when `solo-sdd/` itself, a main spec it would write, a folder on its path, the change folder or the archive folder is a symlink: exit 1 with the path.

#### Scenario: A planted temporary file
- **WHEN** `solo-sdd/specs/cap/spec.md.tmp` is a link to a file outside the project and `archive demo --yes` writes `cap`
- **THEN** the outside file keeps its bytes, the main spec is a regular file with the new text, exit 0

#### Scenario: A linked spec
- **WHEN** `solo-sdd/specs/cap/spec.md`, `solo-sdd/specs/cap` or `solo-sdd` is a link and the change writes `cap`
- **THEN** exit 1 naming the link, the outside file, the main specs and the change folder are byte for byte the same
