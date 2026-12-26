## ADDED Requirements

### Requirement: A link through a missing folder is refused
Every writer of a project file SHALL refuse a link whose target passes through a part that does not exist, or that is no folder, and write nothing. The refusal SHALL name the link and its target. A link whose target lacks only its last part, in an existing folder of the project outside `.git`, SHALL be written through, a link to a folder on the way to the file too; `solo-sdd/config` stays refused as a link (Settings file writes).

#### Scenario: A dangling link in the middle
- **WHEN** a project has the links `a -> nowhere` and `c -> a/../b`, and a command writes `c`
- **THEN** the command prints a line with `c is a link to`, exits 1, and `b` does not exist

#### Scenario: A file in the middle
- **WHEN** `c -> f/../b`, where `f` is a file
- **THEN** the same refusal, `f` keeps its bytes and `b` does not exist

#### Scenario: A link to a new file
- **WHEN** `c -> docs/new.md`, `docs` exists and `new.md` does not
- **THEN** `docs/new.md` is written and `c` reads the new text

#### Scenario: A link to a new folder
- **WHEN** `docs -> area`, `area` does not exist in the project, and `solo-sdd init --yes` writes `docs/waiting.md`
- **THEN** exit 0, and `area/waiting.md` holds the text
