## ADDED Requirements

### Requirement: A path blocked by a file
Before its first write `init` SHALL refuse a project in which a folder it lays out or needs for a planned file is there as something else than a folder, itself or through a link: exit 1, one line with the path of that folder and `not a folder`, nothing created. A link that "Project files stay in the project" or "A link through a missing folder is refused" refuses keeps its own message.

#### Scenario: A link to a file in place of docs
- **WHEN** `docs -> f`, where `f` is a file, and `init --yes` runs
- **THEN** exit 1, the line names `docs` and `not a folder`, there is no `solo-sdd/`, no `AGENTS.md` and no `.gitignore`, `f` keeps its bytes

#### Scenario: A file in place of a folder
- **WHEN** `docs`, `solo-sdd`, `solo-sdd/specs` or `solo-sdd/changes` is a file, and `init --yes` runs
- **THEN** exit 1 naming that path, no file is created or changed

#### Scenario: A link to a new folder in place of changes
- **WHEN** `solo-sdd/specs` or `solo-sdd/changes` is a link to a missing folder of the project, and `init --yes` runs
- **THEN** exit 0, the link stays and its target is not created

#### Scenario: A finished project
- **WHEN** every path `init` lays out is there, and `init --yes` runs again
- **THEN** exit 0 as before

### Requirement: Rules through a link to a new file
`init` SHALL take an `AGENTS.md` that is a link to a missing file as absent when "A link to a new file or folder is written through" allows the write: the rules block goes into the target, the link stays. A target that is the project's `CLAUDE.md` counts as the `CLAUDE.md` the project has: no line `@AGENTS.md` is written. Another missing target that is a path `init` lays out SHALL be refused before the first write.

#### Scenario: AGENTS.md leads to a new file
- **WHEN** `AGENTS.md -> newfile`, `newfile` does not exist, and `init --yes` runs
- **THEN** exit 0, `newfile` holds the rules block, `AGENTS.md` is still the link, and a second `init --yes` changes no file

#### Scenario: AGENTS.md leads to a missing CLAUDE.md
- **WHEN** `AGENTS.md -> CLAUDE.md`, `CLAUDE.md` does not exist, and `init --yes` runs
- **THEN** exit 0, `CLAUDE.md` holds the rules block and was not overwritten by a line `@AGENTS.md`, `AGENTS.md` is still the link, and a second `init --yes` changes no file

#### Scenario: AGENTS.md leads to a new file outside
- **WHEN** `AGENTS.md -> ../newfile` leads out of the project, and `init --yes` runs
- **THEN** exit 1 naming `AGENTS.md`, nothing is created

#### Scenario: AGENTS.md leads to a path init lays out
- **WHEN** `AGENTS.md` leads to `docs`, `solo-sdd`, `docs/waiting.md`, `solo-sdd/config` or `.gitignore`, also through another link, the target does not exist and its folder does, and `init --yes` runs
- **THEN** exit 1 naming `AGENTS.md` and its target, nothing is created
