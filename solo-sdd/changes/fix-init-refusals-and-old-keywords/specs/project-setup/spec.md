# project-setup Delta

## MODIFIED Requirements

### Requirement: Questions and flags
On a terminal `init` SHALL ask for mode, agents and delivery with the proposal preselected, Enter accepting it. Without a terminal or with `--yes` it SHALL take the proposals without questions. `--solo`, `--team`, `--agents`, `--delivery` and repeatable `--set key=value` SHALL override proposals; a value that is wrong, or that `config set` would refuse in this project, SHALL be refused before any file is written.

#### Scenario: Non-interactive
- **WHEN** `solo-sdd init --team --agents claude --set dispatch.limit=3` runs with stdin closed
- **THEN** no question is printed, the config has the three values

#### Scenario: A project on openspec
- **WHEN** the folder has `openspec/` and no `solo-sdd/`
- **THEN** no question is asked, only the import hint is printed

#### Scenario: A wrong set
- **WHEN** `--set delivery.mode=cloud` is given
- **THEN** exit 1 with the allowed values, no file is created

#### Scenario: A prefix an open change stands under
- **WHEN** `change/a` is a local branch, `a` is an open change, and `init --yes --set delivery.branch-prefix=feat/` runs with no `solo-sdd/config`, or `init --yes --reconfigure --set delivery.branch-prefix=feat/` with one
- **THEN** exit 1 with the text `config set` prints, and no file is created or changed

#### Scenario: An ignore item that hides the tree
- **WHEN** `solo-sdd/specs/notes/` exists and `init --yes --set git.ignore=notes/` runs
- **THEN** exit 1 naming the folder, `solo-sdd/config` is not created, or keeps its bytes when it exists

#### Scenario: Two equal prefixes
- **WHEN** `init --yes --set delivery.plan-prefix=change/` runs
- **THEN** exit 1, no file is created or changed
