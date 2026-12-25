# integration-skills Delta

## MODIFIED Requirements

### Requirement: Integration skill status rows
`solo-sdd status` SHALL show every integration skill copy laid out for a chosen agent on a row named `integration:<name>`, with the same states as the other rows, and every existing recorded copy whose source is gone, refused or closed: `drift` when edited, `unreachable` when it cannot be read, else `no source`, or `ok` when the source is only closed. `doctor` SHALL count these rows in its `layout` row, at least `warn` on a `no source` copy, with that count and the command that removes them.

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
- **WHEN** the copy is gone, and its source is gone or closed
- **THEN** neither command has a row or a count for it

#### Scenario: A source that cannot be read
- **WHEN** the owner's integration folder is closed (it cannot be listed or entered), so that `update` keeps its copies
- **THEN** `status` shows an unedited copy as `ok` and an edited one as `drift`, neither as `no source`, and `doctor` does not name `solo-sdd update` for them

#### Scenario: Together with another state
- **WHEN** one copy has no source and another copy is `missing`, `drift` or `unreachable`, or is `first` or `outdated`
- **THEN** the `layout` row keeps the level and the counts of the other state (`fail` or `warn`) and adds `no source 1` with `solo-sdd update`

#### Scenario: A copy that cannot be read
- **WHEN** the source is gone and the copy is closed or not UTF-8
- **THEN** `status` has an `unreachable` row for it, and `doctor` gives `fail layout` with `unreachable 1`
