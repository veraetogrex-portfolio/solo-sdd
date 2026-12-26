# foreign-import Specification

## Purpose
Converts an existing `openspec/` process tree into `solo-sdd/`, so a project moves to solo-sdd without losing its specs, open changes and archive.

## Requirements

### Requirement: Import plan and write
`solo-sdd import openspec [folder]` SHALL print the conversion plan (the counts of specs, open and archived changes, and the files it would create) and change nothing; with `--write` it SHALL create `solo-sdd/` by that plan, `specs/` and `changes/` copied byte for byte without the `.openspec.yaml` files, and print the created paths. A change folder, open or archived, without a Markdown file SHALL be neither copied nor counted, and named as left out. It SHALL NOT delete or change `openspec/`.

#### Scenario: Plan only
- **WHEN** `import openspec` runs in a project with 3 specs, 2 open and 5 archived changes
- **THEN** the plan names 3, 2 and 5, no file is created

#### Scenario: Write
- **WHEN** the same command runs with `--write`
- **THEN** `solo-sdd/` holds the 3 specs, 2 changes and 5 archived ones byte for byte, `openspec/` is unchanged, the last line names deleting `openspec/` as the next step after a check

#### Scenario: Only the marker file
- **WHEN** `openspec/changes/foo/` holds only `.openspec.yaml`, or that and a `CLAIM` or `WAITING` file
- **THEN** the plan says `0 open changes`, a line names `foo` as left out, and no file of `foo` is in the plan

#### Scenario: An archived folder without text
- **WHEN** `openspec/changes/archive/2026-01-01-foo/` holds no Markdown file and the import runs with `--write`
- **THEN** it says `0 archived changes`, a line names the folder as left out, control characters of its name written as escapes, and `solo-sdd/` holds no such folder

### Requirement: Import project files
The import SHALL write `solo-sdd/project.md` from the `context` text of `openspec/config.yaml` (a plain, single-quoted, double-quoted, literal or folded value, read as YAML 1.2 reads it; any other form refused), with the lines `Language:` and `Mode:` taken from it when present, copy `openspec/analyze.md` to `solo-sdd/analyze.md`, add `Specs: none` under `## Capabilities` for a change whose `.openspec.yaml` has `skip_specs: true`, and keep `CLAIM` and `WAITING` files.

#### Scenario: Context and language
- **WHEN** `config.yaml` has a `context` block with `Language: en.` and `Mode: prod`
- **THEN** `project.md` holds the context text and the lines `Language: en` and `Mode: prod`

#### Scenario: A change without specs
- **WHEN** a change's `.openspec.yaml` has `skip_specs: true`
- **THEN** its imported `proposal.md` has `Specs: none` under `## Capabilities`

#### Scenario: Forms of the context
- **WHEN** `context` is a plain value on the following indented lines, a single- or double-quoted value over several lines, a folded block (`>`), a value under the key `"context"`, or the file starts with a byte order mark
- **THEN** `project.md` holds the whole text, with the line breaks and escapes read as YAML reads them

#### Scenario: Keys in a folded text
- **WHEN** a folded or quoted `context` holds the source lines `Language: en`, `Mode: prod` and two lines of text
- **THEN** `project.md` holds the lines `Language: en` and `Mode: prod`, each on its own line, and the text folded into one line

#### Scenario: A context the import cannot read
- **WHEN** `context` is a list, a mapping, an anchor, an alias or a tag, an unclosed quote, a text with a character YAML does not allow raw (a control character other than a tab, a line break or U+0085), or stands twice, or the top level of the file is a flow mapping that names `context`
- **THEN** exit 1, the line names `openspec/config.yaml` and `context`, nothing is written

#### Scenario: No context
- **WHEN** `context` is missing, empty or null (`null`, `Null`, `NULL`, `~`), or there is no `config.yaml`
- **THEN** exit 0, `project.md` holds only its heading

### Requirement: Import is idempotent and safe
A repeat of `import openspec --write` after a successful one SHALL change nothing and say so. If a non-empty `solo-sdd/` differs from the plan (a file changed, missing or extra), the import SHALL refuse with exit code 1 and name the first differing path. A folder without `openspec/` SHALL give `no openspec/ tree` and exit 1.

#### Scenario: Repeat
- **WHEN** `import openspec --write` runs twice
- **THEN** the second run prints `nothing to import`, no file changes

#### Scenario: Foreign content
- **WHEN** `solo-sdd/specs/cli/spec.md` exists and differs from `openspec/specs/cli/spec.md`
- **THEN** exit code 1, the message names that path, no file changes

### Requirement: Links in the imported tree refused
`solo-sdd import openspec` SHALL read no file through a symlink: `openspec/` itself, `config.yaml`, `analyze.md`, `specs/`, `changes/` or any file or folder under these two that is a link, wherever it leads, SHALL refuse the plan and the write with one line naming the link, exit 1, and `solo-sdd/` SHALL stay as it was; a link at `solo-sdd` or under it SHALL refuse the same way. Every read SHALL pass one check.

#### Scenario: A linked spec
- **WHEN** `openspec/specs/a/spec.md` is a link to a file outside the project and `import openspec --write` runs
- **THEN** exit 1, the line names `openspec/specs/a/spec.md` and its target, control characters written as escapes, no `solo-sdd/` is created, and the outside text is in no output

#### Scenario: A linked top folder
- **WHEN** `openspec/changes` or `openspec` is a link to a folder, or a link to nothing
- **THEN** exit 1, the line names it, nothing is written

#### Scenario: Linked project files
- **WHEN** `openspec/config.yaml` or `openspec/analyze.md` is a link, a broken one included
- **THEN** exit 1, the line names it, nothing is written

#### Scenario: A link inside the project
- **WHEN** `openspec/changes/c0/tasks.md` is a link to `.env` of the same project
- **THEN** exit 1, the line names `openspec/changes/c0/tasks.md`, nothing is written, and no text of `.env` is in the output

#### Scenario: A linked solo-sdd
- **WHEN** `solo-sdd` is a link to a folder, or a link to nothing
- **THEN** exit 1, the line names `solo-sdd`, the link and its target stay as they were

#### Scenario: A project under a linked folder
- **WHEN** the project folder is reached through a link, as `/tmp` is on macOS, and has no link of its own
- **THEN** it is imported as before

#### Scenario: A link the import does not read
- **WHEN** `openspec/AGENTS.md` is a link and `import openspec --write` runs
- **THEN** exit 0, the import neither reads nor copies it

#### Scenario: A link and another refusal
- **WHEN** what the import reads of `openspec/` holds a link and `solo-sdd/` differs from the plan, or several links
- **THEN** the only line names one link, one in `openspec/` before one in `solo-sdd/`
