# integrations Delta

## MODIFIED Requirements

### Requirement: Broken description refused
A line that is not `key: value`, an unknown key, a repeated key, a wrong value (a `timeout` or `output` above 999999999 included) or a missing required key SHALL be refused with the file path, the line number (none for a missing key) and the key, and SHALL NOT be skipped silently. `integrations list` SHALL still print the readable integrations and exit 1.

#### Scenario: An unknown key
- **WHEN** line 3 of `solo-sdd/integrations/marker-check/integration` is `colour: red`
- **THEN** `integrations list` prints the other integrations, names `solo-sdd/integrations/marker-check/integration:3` and `colour`, and exits 1

#### Scenario: A wrong mode
- **WHEN** a description has `mode: strict`
- **THEN** it is refused naming the line and listing `gate, advice`

#### Scenario: A number too long
- **WHEN** a description has `timeout: ` and 401 or 5,001 digits, on Python 3.9 and on 3.11 or newer
- **THEN** `integrations list`, `check --point checks` and `doctor` name the file, the line and `timeout`, print the other integrations and no traceback; `list` and `check` exit 1

### Requirement: Field defaults
`mode` SHALL take `gate` or `advice` and default to `advice`; `missing` SHALL take `warn` or `fail` and default to `warn`; `timeout` and `output` SHALL take a whole number from 1 to 999999999 and default to 120 seconds and 20 lines. `command` SHALL be required for the points `checks` and `ship`, `material` (a path inside the integration folder) for `review` and `audit`. An empty `applies` SHALL match any changed file.

#### Scenario: Defaults applied
- **WHEN** a description has only `name`, `about`, `points: checks` and `command`
- **THEN** it reads as `mode: advice`, `missing: warn`, `timeout: 120`, `output: 20`

#### Scenario: Material outside the folder
- **WHEN** a description with `points: review` has `material: ../secret.md`
- **THEN** it is refused naming the file, the line and `material`

#### Scenario: The bounds
- **WHEN** a description has `output: 999999999`, and then `output: 1000000000`
- **THEN** the first reads, the second is refused naming the line and `output`

### Requirement: Integrations command
`solo-sdd integrations list` SHALL print one line `<name> <source> enabled|disabled <points>: <about>` per found integration. `integrations enable <name>` and `disable <name>` SHALL change only the `integrations` line of `solo-sdd/config` (`integrations.off` for a bundled one) and rewrite the solo-sdd block of `AGENTS.md`; `enable` SHALL refuse an unknown name or a broken description (exit 1), `disable` a name neither listed nor found. A repeated or refused call SHALL change nothing.

#### Scenario: Enable an owner integration
- **WHEN** the owner folder holds `dup-scan` and `solo-sdd integrations enable dup-scan` runs in a project
- **THEN** `solo-sdd config get integrations` prints `dup-scan` and the other lines of `solo-sdd/config` keep their bytes

#### Scenario: Enable twice, then disable
- **WHEN** `enable marker-check` runs twice and then `disable marker-check` runs
- **THEN** after the second enable the file is unchanged, and after disable `integrations` holds no `marker-check`

#### Scenario: Enable a broken one
- **WHEN** `enable marker-check` runs and its description has an unknown key
- **THEN** exit 1 naming the file, the line and the key; `solo-sdd/config` is unchanged

#### Scenario: Disable a bundled one
- **WHEN** `integrations disable antislop` runs
- **THEN** only the `integrations.off` line changes, and it holds `antislop`

#### Scenario: Another enabled one is broken
- **WHEN** `mc` and `other` are enabled, the description of `mc` has an unknown key, and `integrations disable other`, or `disable` of a listed name without a folder, runs
- **THEN** exit 1 naming `solo-sdd/integrations/mc/integration` and the line; `solo-sdd/config` and `AGENTS.md` keep their bytes
