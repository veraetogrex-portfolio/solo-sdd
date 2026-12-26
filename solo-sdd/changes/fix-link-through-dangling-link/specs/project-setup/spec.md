## ADDED Requirements

### Requirement: A link through a missing folder is refused
The function every write of "Project files stay in the project" passes SHALL also refuse a link whose target passes through a part that does not exist or is no folder: before the first write, exit 1, on the screen a message, with the link and its text. A folder part that is itself a link to a missing path does not exist. A link that leads outside or into `.git` keeps its own message.

#### Scenario: A dangling link in the middle
- **WHEN** a project has the links `a -> nowhere` and `.gitignore -> a/../b`, and `init --yes` or `ignore --write` writes `.gitignore`
- **THEN** the command prints a line with `.gitignore is a link to a/../b`, exits 1, and creates no file, `b` included

#### Scenario: A file under a dangling link
- **WHEN** `a -> nowhere` and `.gitignore -> a/x`
- **THEN** the same refusal with `a/x`, and `nowhere` does not exist

#### Scenario: A file in the middle
- **WHEN** `.gitignore -> f/../b`, where `f` is a file
- **THEN** the same refusal with `f/../b`, `f` keeps its bytes and `b` does not exist

#### Scenario: A file named as a folder
- **WHEN** `.gitignore -> new/`, where `new` does not exist
- **THEN** the same refusal with `new/`, and `new` does not exist

### Requirement: A link to a new file or folder is written through
The function of "Project files stay in the project" SHALL let a file be written through a link whose target, over any chain of links, lacks only its last part, when the target lies where that requirement allows a write. A linked folder in the path of the written file counts as such a link. `solo-sdd/config` stays refused as a link (Settings file writes), and `archive` keeps its own rule (Archive writes through no link).

#### Scenario: A link to a new file
- **WHEN** `.gitignore -> c`, `c -> docs/new.md`, `docs` exists and `new.md` does not, and `init --yes` runs
- **THEN** exit 0, `docs/new.md` holds the solo-sdd block and `.gitignore` is still the link

#### Scenario: A link to a new folder
- **WHEN** `docs -> area`, `area` does not exist in the project, or `docs -> area/`, and `init --yes` writes `docs/waiting.md`
- **THEN** exit 0, and `area/waiting.md` holds the text
