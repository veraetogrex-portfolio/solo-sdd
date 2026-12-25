# project-setup Delta

## MODIFIED Requirements

### Requirement: Questions and flags
On a terminal `init` SHALL ask for mode, agents and delivery with the proposal preselected, Enter accepting it. Without a terminal or with `--yes` it SHALL take the proposals without questions. `--solo`, `--team`, `--agents`, `--delivery` and repeatable `--set key=value` SHALL override proposals; a wrong value, and a flag or answer `config set` would refuse in this project, judged on the resulting settings together, SHALL be refused before any file is written.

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
- **WHEN** `solo-sdd/specs/notes/` exists and `init --yes --set git.ignore=notes/` runs with no `solo-sdd/config`, or `init --yes --reconfigure --set git.ignore=notes/` with one, also one that already holds `git.ignore: notes/`
- **THEN** exit 1 with the text `config set` prints, naming the folder, and no file is created or changed

#### Scenario: An emptied ignore list
- **WHEN** the config holds `git.ignore: notes/`, `solo-sdd/specs/notes/` exists and `init --yes --reconfigure --set git.ignore=` runs
- **THEN** exit 0 and the config holds an empty `git.ignore`, as after `config set git.ignore ""`

#### Scenario: Two equal prefixes
- **WHEN** `init --yes --set delivery.plan-prefix=change/` runs with no `solo-sdd/config`
- **THEN** exit 1 naming both prefix keys, no file is created or changed

#### Scenario: Two prefixes swapped at once
- **WHEN** `init --yes --set delivery.branch-prefix=plan/ --set delivery.plan-prefix=change/` runs with no `solo-sdd/config` and no change branch
- **THEN** exit 0 and the config has both values: the pair is judged as the resulting settings, not one value at a time

#### Scenario: Changes that cannot be listed
- **WHEN** the folder `solo-sdd/changes` cannot be read and `init --yes --set delivery.branch-prefix=feat/` or `config set delivery.branch-prefix feat/` runs
- **THEN** exit 1 with one line naming the folder and the reason, and no file is created or changed

#### Scenario: An answer config set would refuse
- **WHEN** `init --reconfigure` runs on a terminal in a project with the branch `change/a` of the open change `a`, and the answer for `delivery.branch-prefix` is `feat/`; or the config holds `git.ignore: notes/`, `solo-sdd/specs/notes/` exists, and the answer for `git.ignore` is `notes/` or Enter
- **THEN** exit 1 with the text `config set` prints after the questions, and no file is created or changed
