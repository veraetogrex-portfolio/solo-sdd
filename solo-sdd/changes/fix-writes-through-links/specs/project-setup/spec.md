# project-setup Delta

## ADDED Requirements

### Requirement: Project files stay in the project
Every command of the package that writes into a project (`init`, `new`, `integrations enable` and `disable`, `ignore --write`, `migrate-agents --write`, the result line of `check`) SHALL write a file only where its real path lies under the real path of the project's git top level (the folder itself outside git): one function every such write passes SHALL refuse another one with exit 1, the path and its target, before any file is written.

#### Scenario: AGENTS.md leads outside
- **WHEN** `AGENTS.md` is a link to a file outside the project and `init --yes` runs
- **THEN** exit 1 naming `AGENTS.md` and the target, the outside file keeps its bytes, no file is created

#### Scenario: A linked ignore file and a linked folder
- **WHEN** `.gitignore` is a link outside the project and `ignore --write` runs, or `docs` is a link to an outside folder and `init --yes` runs
- **THEN** exit 1 naming the link, nothing outside changes

#### Scenario: The other writers
- **WHEN** `migrate-agents --write` runs with `AGENTS.md` linked outside, `new demo` with `solo-sdd/changes` linked outside, or `check --change demo` with a linked `verification.md`
- **THEN** each exits 1 naming the link, or for `check` prints it, and nothing outside changes

#### Scenario: A project under a linked folder
- **WHEN** the project itself is reached through a link, as `/tmp` is on macOS, and has no link of its own
- **THEN** every command writes as before

#### Scenario: A link inside the project
- **WHEN** `CLAUDE.md` is a link to `AGENTS.md` of the same project and `init --yes` runs
- **THEN** exit 0, the rules block is in `AGENTS.md`, and `CLAUDE.md` is still the link
