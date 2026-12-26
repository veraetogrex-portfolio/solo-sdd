## MODIFIED Requirements

### Requirement: Import plan and write
`solo-sdd import openspec [folder]` SHALL print the conversion plan (the counts of specs, open and archived changes, and the files it would create) and change nothing; with `--write` it SHALL create `solo-sdd/` by that plan, `specs/` and `changes/` copied byte for byte without the `.openspec.yaml` files, and print the created paths. A change folder, open or archived, without a Markdown file SHALL be neither copied nor counted, and named as left out. `openspec/` SHALL NOT change.

#### Scenario: Plan only
- **WHEN** `import openspec` runs in a project with 3 specs, 2 open and 5 archived changes
- **THEN** the plan names 3, 2 and 5, no file is created

#### Scenario: Write
- **WHEN** the same command runs with `--write`
- **THEN** `solo-sdd/` holds the 3 specs, 2 changes and 5 archived ones byte for byte, `openspec/` is unchanged, the last line names deleting `openspec/` as the next step after a check

#### Scenario: Only the marker file
- **WHEN** `openspec/changes/foo/` holds only `.openspec.yaml`
- **THEN** the plan says `0 open changes`, and a line names `foo` as left out
