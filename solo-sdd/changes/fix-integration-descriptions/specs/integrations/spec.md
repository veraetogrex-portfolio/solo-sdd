# integrations Delta

## MODIFIED Requirements

### Requirement: Broken description refused
A line that is not `key: value`, an unknown key, a repeated key, a wrong value (a number above 999999999 included) or a missing required key SHALL be refused with the file path, the line number (none for a missing key) and the key, and SHALL NOT be skipped silently. `integrations list` SHALL still print the readable integrations and exit 1.

#### Scenario: An unknown key
- **WHEN** line 3 of `solo-sdd/integrations/marker-check/integration` is `colour: red`
- **THEN** `integrations list` prints the other integrations, names `solo-sdd/integrations/marker-check/integration:3` and `colour`, and exits 1

#### Scenario: A wrong mode
- **WHEN** a description has `mode: strict`
- **THEN** it is refused naming the line and listing `gate, advice`

#### Scenario: A number too long
- **WHEN** a description has `timeout: ` and 401 or 5,001 digits, on the oldest and the newest supported Python
- **THEN** `integrations list`, `check --point checks` and `doctor` name the file, the line and `timeout`, print the other integrations and no traceback; `list` and `check` exit 1

### Requirement: Field defaults
`mode` SHALL take `gate` or `advice` and default to `advice`; `missing` SHALL take `warn` or `fail` and default to `warn`; `timeout` and `output` SHALL take a whole number from 1 to 999999999 and default to 120 seconds and 20 lines. `command` SHALL be required for the points `checks` and `ship`, `material` (a path inside the integration folder) for `review` and `audit`. An empty `applies` SHALL match any changed file.

#### Scenario: Defaults applied
- **WHEN** a description has only `name`, `about`, `points: checks` and `command`
- **THEN** it reads as `mode: advice`, `missing: warn`, `timeout: 120`, `output: 20`

#### Scenario: Material outside the folder
- **WHEN** a description with `points: review` has `material: ../secret.md`
- **THEN** it is refused naming the file, the line and `material`
