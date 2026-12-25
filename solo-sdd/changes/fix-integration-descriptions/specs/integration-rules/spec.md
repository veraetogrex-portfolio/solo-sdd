# integration-rules Delta

## ADDED Requirements

### Requirement: Rules of a broken integration stay
When an enabled integration has a description that cannot be read, `solo-sdd init`, `integrations enable` and `integrations disable` SHALL leave the solo-sdd block of `AGENTS.md` as it is, print the error with the file and the line, and exit 1. `integrations disable` of the broken integration itself SHALL remove its section.

#### Scenario: Init with a broken description
- **WHEN** `mc` is enabled, its section is in the block, its description gets an unknown key, and `init --yes` or `integrations enable other` runs
- **THEN** exit 1 naming `solo-sdd/integrations/mc/integration` and the line, the block keeps its bytes, and `other` is not enabled

#### Scenario: The broken one is disabled
- **WHEN** `integrations disable mc` runs in the same project
- **THEN** exit 0, the section `## Integration: mc` is gone, the sections of the others stay

## MODIFIED Requirements

### Requirement: Integration rules in the project block
For each enabled integration with a `rules.md`, the solo-sdd block of `AGENTS.md` SHALL end with a section `## Integration: <name>` holding that file, in name order; an empty or blank `rules.md` gives no section. `solo-sdd init`, `integrations enable` and `integrations disable` SHALL rewrite it, save for a broken description; text outside it SHALL keep its bytes. Under `rules.scope: global` no section SHALL be written and the command SHALL print that the rules were not written.

#### Scenario: Enable adds the section
- **WHEN** `marker-check` has a `rules.md` and `integrations enable marker-check` runs
- **THEN** the block of `AGENTS.md` ends with `## Integration: marker-check` and the file text, and the lines outside the block are unchanged

#### Scenario: Disable removes it
- **WHEN** `integrations disable marker-check` runs afterwards
- **THEN** the block has no `## Integration: marker-check` section
