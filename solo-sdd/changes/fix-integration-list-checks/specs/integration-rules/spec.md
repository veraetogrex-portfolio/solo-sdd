## MODIFIED Requirements

### Requirement: Rules of a broken integration stay
When an integration enabled after the call has a description that cannot be read, or an enabled name is in no source, `solo-sdd init`, `integrations enable` and `disable` SHALL write no file, print the error as `integrations list` does and exit 1, under any `rules.scope`; for `disable` a name in no source counts only while a source cannot be listed. `integrations disable` of the only broken or missing integration SHALL remove its section and exit 0.

#### Scenario: Init with a broken description
- **WHEN** `mc` is enabled, its section is in the block, its description gets an unknown key, and `init --yes` or `integrations enable other` runs
- **THEN** exit 1 naming `solo-sdd/integrations/mc/integration` and the line, `AGENTS.md` and `solo-sdd/config` keep their bytes, no file is created, and `other` is not enabled

#### Scenario: The broken one is disabled
- **WHEN** `integrations disable mc` runs in the same project
- **THEN** exit 0, the section `## Integration: mc` is gone, the sections of the others stay

#### Scenario: Two broken ones
- **WHEN** `mc` and `zz` are enabled, both descriptions are broken, and `integrations disable mc` runs
- **THEN** exit 1 naming the file of `zz`, nothing changed; once the file of `zz` is repaired the same call exits 0

#### Scenario: The owner folder cannot be listed
- **WHEN** `dup-scan` of the owner's folder is enabled, its section is in the block, the owner's `integrations` folder is a plain file, or it or the folder above it is closed (also listable but not searchable), and `init --yes` runs
- **THEN** exit 1 naming that folder, and the block keeps its bytes

#### Scenario: The folder is gone
- **WHEN** `own` is enabled with its section in `AGENTS.md`, its folder is deleted, and `solo-sdd init --yes` runs
- **THEN** exit 1 with a line that holds `own` and `no folder in`, and no file changes

#### Scenario: Two missing ones
- **WHEN** `integrations: gone1, gone2` is set, no source holds either, and `integrations disable gone1` runs
- **THEN** exit 0, `gone2` stays listed, its section is gone too, and the output has a line that holds `gone2` and `no folder in`

### Requirement: Integration rules in the project block
For each enabled integration with a `rules.md`, the solo-sdd block of `AGENTS.md` SHALL end with a section `## Integration: <name>` holding that file, in name order; a blank one gives no section. `solo-sdd init`, `integrations enable` and `disable`, and `config set` and `unset` of `integrations` SHALL rewrite it, save for a refused call; text outside it SHALL keep its bytes. Under `rules.scope: global` no section SHALL be written and the command SHALL print that the rules were not written.

#### Scenario: Enable adds the section
- **WHEN** `marker-check` has a `rules.md` and `integrations enable marker-check` runs
- **THEN** the block of `AGENTS.md` ends with `## Integration: marker-check` and the file text, and the lines outside the block are unchanged

#### Scenario: Disable removes it
- **WHEN** `integrations disable marker-check` runs afterwards
- **THEN** the block has no `## Integration: marker-check` section
