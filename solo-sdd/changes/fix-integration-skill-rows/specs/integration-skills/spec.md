# integration-skills Delta

## MODIFIED Requirements

### Requirement: Integration skill status rows
`solo-sdd status` SHALL show every laid-out integration skill copy on its own row whose name is `integration:<name>`, with the same states as the other rows, and `no source` for a recorded copy whose integration no longer lays it out. `doctor` SHALL give its `layout` row `warn` with the count of such copies and the command that removes them.

#### Scenario: A status row
- **WHEN** the skill of `dup-scan` is laid out and unchanged
- **THEN** `solo-sdd status` has an `ok` row named `integration:dup-scan` with the copy path

#### Scenario: The source is gone
- **WHEN** the owner deletes the folder of `dup-scan`, whose skill is laid out, and `status` and `doctor` run
- **THEN** `status` has a `no source` row `integration:dup-scan` with the copy path, `doctor` has `warn layout` with `no source 1` and `solo-sdd update`

#### Scenario: An edited copy without a source
- **WHEN** the same copy was edited in place, and `solo-sdd update` kept it
- **THEN** `status` has a `drift` row for it, and `doctor` gives `fail layout` with `drift 1`

#### Scenario: Removed by hand
- **WHEN** the source and the copy are both gone
- **THEN** neither command has a row or a count for it

#### Scenario: A source that cannot be read
- **WHEN** the owner's integration folder is closed (no right to list it), so that `update` keeps its copies
- **THEN** `status` shows the copy with the state of its text, not `no source`, and `doctor` does not name `solo-sdd update` for it
