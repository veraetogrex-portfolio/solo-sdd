## ADDED Requirements

### Requirement: Unreadable files refused before the first write
Before its first write `init` SHALL refuse a project where a file it will read and change (`AGENTS.md`, `solo-sdd/rules-block`, `solo-sdd/config`, `.gitignore`) is a folder, cannot be opened or is not UTF-8: exit 1, one line with the file and the reason that ends in `nothing written`, nothing created. A link to a missing file that may be written through counts as absent. Under `rules.scope: global` `AGENTS.md` and `solo-sdd/rules-block` SHALL NOT count.

#### Scenario: AGENTS.md cannot be read
- **WHEN** `AGENTS.md` is a folder, or holds the byte `\xe9` alone, and `init --yes` runs
- **THEN** exit 1 naming `AGENTS.md` and `Is a directory` or `not UTF-8`, there is no `solo-sdd/`, no `docs/` and no `.gitignore`

#### Scenario: The ignore file cannot be read
- **WHEN** `.gitignore` is a folder or not UTF-8, and `init --yes` runs
- **THEN** exit 1 naming `.gitignore`, nothing is created

#### Scenario: The record leads nowhere
- **WHEN** `solo-sdd/rules-block` is a link to a missing file, and `init --yes` runs
- **THEN** exit 1 naming `solo-sdd/rules-block`, nothing is created beside it

#### Scenario: Global rules
- **WHEN** `AGENTS.md` is not UTF-8, and `init --yes --set rules.scope=global` runs
- **THEN** exit 0, `AGENTS.md` keeps its bytes

### Requirement: Two files of init in one
Before its first write `init` SHALL refuse a project where two of the files it lays out or changes are one file through links, existing or missing, except `AGENTS.md` with `CLAUDE.md`: exit 1, one line with the link and its target that ends in `nothing written`, nothing created.

#### Scenario: The config leads to another file of init
- **WHEN** `solo-sdd/config` is a link to `rules-block`, `project.md` or `../.gitignore`, and `init --yes` runs
- **THEN** exit 1 naming `solo-sdd/config` and its target, nothing is created

#### Scenario: A config of its own through a link
- **WHEN** `solo-sdd/config` is a link to `../settings/solo`, a file with `mode: solo`, and `init --yes` runs
- **THEN** exit 0, the link stays

## MODIFIED Requirements

### Requirement: A link to a new file or folder is written through
The function of "Project files stay in the project" SHALL let a file be written through a link whose target, over any chain of links, lacks only its last part, when the target lies where that requirement allows a write. A linked folder in the path of the written file counts as such a link. `solo-sdd/config` stays refused as a link (Settings file writes), `init` writing the rules refuses such a `solo-sdd/rules-block`, and `archive` keeps its own rule (Archive writes through no link).

#### Scenario: A link to a new file
- **WHEN** `.gitignore -> c`, `c -> docs/new.md`, `docs` exists and `new.md` does not, and `init --yes` runs
- **THEN** exit 0, `docs/new.md` holds the solo-sdd block and `.gitignore` is still the link

#### Scenario: A link to a new folder
- **WHEN** `docs -> area`, `area` does not exist in the project, or `docs -> area/`, and `init --yes` writes `docs/waiting.md`
- **THEN** exit 0, and `area/waiting.md` holds the text
