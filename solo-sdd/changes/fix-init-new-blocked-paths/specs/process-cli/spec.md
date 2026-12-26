## ADDED Requirements

### Requirement: New change through a linked folder
`solo-sdd new <id>` SHALL create the change through a `solo-sdd/changes` that is a link to a folder of the project, also to one that does not exist yet and lacks only its last part. When `solo-sdd/changes`, or what it leads to, is not a folder, it SHALL exit 1 with one line that names it, and create nothing.

#### Scenario: A link to a new folder
- **WHEN** `solo-sdd/changes -> nowhere` and `solo-sdd new add-x` runs
- **THEN** exit 0, the three files lie in `solo-sdd/nowhere/add-x/`, `solo-sdd/changes` is still the link, and `solo-sdd list` names `add-x`

#### Scenario: A file in place of the folder
- **WHEN** `solo-sdd/changes` is a file or a link to a file, and `solo-sdd new add-x` runs
- **THEN** exit 1, one line names `solo-sdd/changes`, no traceback, the file keeps its bytes

#### Scenario: A link that leads outside
- **WHEN** `solo-sdd/changes -> ../../out`, outside the project and missing, and `solo-sdd new add-x` runs
- **THEN** exit 1 naming the link, nothing is created
