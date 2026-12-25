# project-setup Delta

## ADDED Requirements

### Requirement: Project files stay in the project
`init`, `new`, `config set` and `unset`, the settings screen, `integrations enable` and `disable`, `ignore --write`, `migrate-agents --write` and the result line of `check` SHALL write a file or create a folder only where its real path lies under the project's git top level (outside git, its folder) and not in `.git`. The one function every such write passes SHALL refuse another path or a link loop before the first write: exit 1, on the screen a message, with the link and its target.

#### Scenario: AGENTS.md leads outside
- **WHEN** `AGENTS.md` is a link to a file outside the project without the current rules block and `init --yes` runs
- **THEN** exit 1 naming `AGENTS.md` and the target, the outside file keeps its bytes, no file is created

#### Scenario: A linked ignore file and a linked folder
- **WHEN** `.gitignore` is a link outside the project and `ignore --write` would change it or `init --yes` runs, or `docs` is a link to an outside folder without `waiting.md` and `init --yes` runs
- **THEN** exit 1 naming the link, nothing outside changes, `init` creates no file

#### Scenario: The other writers
- **WHEN** `migrate-agents --write` would change an `AGENTS.md` linked outside, `new demo` with `solo-sdd/changes` linked outside, or `check --point checks --change demo` with `verification.md` linked outside, whether an integration is enabled or not
- **THEN** each prints the link and exits 1, `check` before it runs an integration, and nothing outside changes

#### Scenario: A project under a linked folder
- **WHEN** the project itself is reached through a link, as `/tmp` is on macOS, and has no link of its own
- **THEN** every command writes as before

#### Scenario: A link inside the project
- **WHEN** `CLAUDE.md` is a link to `AGENTS.md` of the same project and `init --yes` runs
- **THEN** exit 0, the rules block is in `AGENTS.md`, and `CLAUDE.md` is still the link

#### Scenario: A linked solo-sdd folder
- **WHEN** `solo-sdd` is a link to an outside folder and `init --yes`, `config set mode team` or `integrations enable dup` would write a file or create a folder under it
- **THEN** exit 1 naming `solo-sdd`, nothing outside or inside changes

#### Scenario: A refused save on the settings screen
- **WHEN** `solo-sdd` is a link to an outside folder and a changed setting is saved on the settings screen
- **THEN** the screen shows the link and its target as its message and stays open, the outside file keeps its bytes

#### Scenario: A broken link and a link loop
- **WHEN** `AGENTS.md`, `docs` or `solo-sdd/rules-block` is a link to a missing outside path, or one of them or `solo-sdd/config` a link to itself, and `init --yes` runs
- **THEN** exit 1 naming the link, no file is created inside or outside

#### Scenario: A looped settings file
- **WHEN** `solo-sdd/config` is a link to itself and `config set`, `init --reconfigure`, `integrations enable` or the settings screen reads it
- **THEN** the message names the link and its target, a command exits 1, no file changes

#### Scenario: A link into the git folder
- **WHEN** `.gitignore` is a link to `.git/config`, or to `.GIT/config` on a disk that ignores case, and `ignore --write` or `init --yes` runs
- **THEN** exit 1 naming the link, `.git/config` keeps its bytes, `init` creates no file

#### Scenario: A linked file the command does not write
- **WHEN** `CLAUDE.md` is a link to an outside file and `init --yes` runs
- **THEN** exit 0, the outside file keeps its bytes and `CLAUDE.md` is still the link
