## ADDED Requirements

### Requirement: The list is changed through one path
`solo-sdd config set integrations`, `config unset integrations`, the settings screen and `solo-sdd integrations` SHALL change the list by one function with the same refusals and the same update of the rules section. A refused list SHALL write nothing and exit 1. `config set integrations` with a bundled name SHALL be refused, naming it and `integrations.off`.

#### Scenario: An unknown name
- **WHEN** `solo-sdd config set integrations nope,antislop` runs, and no source has `nope`
- **THEN** it exits 1 with a line that names `nope`, `solo-sdd/config` keeps its bytes

#### Scenario: A name the project has
- **WHEN** `solo-sdd config set integrations own` runs for a valid project integration `own` with a rules file
- **THEN** `solo-sdd config get integrations` prints `own`, and `AGENTS.md` holds the same section `solo-sdd integrations enable own` writes

#### Scenario: The list removed
- **WHEN** `solo-sdd config unset integrations` runs in that project
- **THEN** the section of `own` is gone from the block, the rest of `AGENTS.md` keeps its bytes

#### Scenario: A broken description
- **WHEN** `solo-sdd config set integrations own` runs, and the description of `own` has an unknown key
- **THEN** it exits 1 naming the file and the line, `solo-sdd/config` and `AGENTS.md` keep their bytes

#### Scenario: A bundled name
- **WHEN** `solo-sdd config set integrations antislop` runs
- **THEN** it exits 1 with a line that names `antislop` and `integrations.off`, no file changes
