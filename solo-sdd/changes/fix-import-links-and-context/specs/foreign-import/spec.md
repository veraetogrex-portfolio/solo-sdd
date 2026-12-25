# foreign-import Delta

## ADDED Requirements

### Requirement: Links in the imported tree refused
`solo-sdd import openspec` SHALL read no file through a symlink: `openspec/` itself, `config.yaml`, `analyze.md`, `specs/`, `changes/` or any file or folder under them that is a link, wherever it leads, SHALL refuse the plan and the write with one line naming the link, exit 1, and `solo-sdd/` SHALL stay as it was; a `solo-sdd` that is a link SHALL refuse the same way.

#### Scenario: A linked spec
- **WHEN** `openspec/specs/a/spec.md` is a link to a file outside the project and `import openspec --write` runs
- **THEN** exit 1, the line names `openspec/specs/a/spec.md`, no `solo-sdd/` is created, and the outside text is in no output

#### Scenario: A linked top folder
- **WHEN** `openspec/changes` or `openspec` is a link to a folder
- **THEN** exit 1, the line names it, nothing is written

#### Scenario: Linked project files
- **WHEN** `openspec/config.yaml` or `openspec/analyze.md` is a link, a broken one included
- **THEN** exit 1, the line names it, nothing is written

## MODIFIED Requirements

### Requirement: Import project files
The import SHALL write `solo-sdd/project.md` from the `context` text of `openspec/config.yaml`, in any form YAML gives a text value, with the lines `Language:` and `Mode:` taken from it when present, copy `openspec/analyze.md` to `solo-sdd/analyze.md`, add `Specs: none` under `## Capabilities` for a change whose `.openspec.yaml` has `skip_specs: true`, and keep `CLAIM` and `WAITING` files.

#### Scenario: Context and language
- **WHEN** `config.yaml` has a `context` block with `Language: en.` and `Mode: prod`
- **THEN** `project.md` holds the context text and the lines `Language: en` and `Mode: prod`

#### Scenario: A change without specs
- **WHEN** a change's `.openspec.yaml` has `skip_specs: true`
- **THEN** its imported `proposal.md` has `Specs: none` under `## Capabilities`

#### Scenario: Forms of the context
- **WHEN** `context` is a plain value on the following indented lines, a single- or double-quoted value over several lines, a value under the key `"context"`, or the file starts with a byte order mark
- **THEN** `project.md` holds the whole text, with the line breaks and escapes read as YAML reads them

#### Scenario: A context the import cannot read
- **WHEN** `context` is a list, a mapping, an anchor or alias, or an unclosed quote
- **THEN** exit 1, the line names `openspec/config.yaml` and `context`, nothing is written
