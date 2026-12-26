## MODIFIED Requirements

### Requirement: Referenced skills exist
Every skill that a Markdown file right in `skills/<name>/`, `ALGORITHM.md` or `global/AGENTS.md` names in backquotes as `/name`, `plugin:name` or a hyphenated `name` SHALL be a git-tracked folder in `skills/` or be named in the optional tools list of `README.md` (for `plugin:name`, the plugin). `tests/test_public_tree.py` SHALL fail on any other and name the file, the line and the skill. Backquoted hyphenated words that are not skills (modes, commands, libraries) are listed in the test as such.

#### Scenario: An unshipped skill
- **WHEN** `ALGORITHM.md` has the line "a disputed decision: `my-skill`" and there is no `skills/my-skill/`
- **THEN** the test fails and names `ALGORITHM.md`, the line and `my-skill`

#### Scenario: A skill only on disk
- **WHEN** `skills/my-skill/` lies on disk but is not tracked by git, and `global/AGENTS.md` names `/my-skill`
- **THEN** the test fails and names `global/AGENTS.md` and `my-skill`

#### Scenario: An optional tool
- **WHEN** `debug-profile` mentions `toolbox:trace`, and `README.md` lists toolbox among optional tools
- **THEN** no finding

#### Scenario: A step file
- **WHEN** `skills/spec-next/closing.md` names `/my-skill`, and there is no `skills/my-skill/`
- **THEN** the test fails and names `skills/spec-next/closing.md`, the line and `my-skill`

### Requirement: No unsourced citations
`README.md`, `ALGORITHM.md`, `global/AGENTS.md` and the Markdown files right in `skills/<name>/` SHALL NOT cite an article, a talk, a paper or a post together with a date and without an `http` address on the same line; such a citation is replaced by the idea itself. `tests/test_public_tree.py` SHALL fail on such a line and name the file and the line.

#### Scenario: A dated article
- **WHEN** `ALGORITHM.md` has a line citing "an article of 22.10.2026" with no address
- **THEN** the test fails and names `ALGORITHM.md` and the line

#### Scenario: A citation with its address
- **WHEN** a skill line cites a post of 2026-10-22 with its `https://` address
- **THEN** no finding

#### Scenario: The idea without the citation
- **WHEN** the rule of `ALGORITHM.md` step 7 is read after this change
- **THEN** it keeps "every handoff between agents loses precision" and names no article

#### Scenario: A dated article in a step file
- **WHEN** `skills/spec-next/closing.md` cites "an article of 22.10.2026" with no address
- **THEN** the test fails and names the file and the line

### Requirement: Rules name no owner tools
`README.md`, `ALGORITHM.md`, `global/AGENTS.md` and the Markdown files right in `skills/<name>/` SHALL NOT name a tool of the owner's own environment (a notes app or its index file, a workflow service, a desktop framework, a chat tool's function); they SHALL name the kind of source instead. The names SHALL be on the local denylist, so No owner traces catches them; a name a kept tracked file holds (a test string of a command form) SHALL stay off the list.

#### Scenario: A notes app in a skill
- **WHEN** the local denylist has `NotesApp`, and `skills/context-resume/SKILL.md` says "start with the index of NotesApp"
- **THEN** `tests/test_public_tree.py` fails and names the file and the line

#### Scenario: A source by kind
- **WHEN** `context-resume` lists its memory sources
- **THEN** it names "a notes vault, if the project names one" and "chat search, if the agent has it"

#### Scenario: A kept test string
- **WHEN** the denylist is filled and `tests/test_work_hooks.py` still holds the desktop framework variable in a command form
- **THEN** `tests/test_public_tree.py` on the real tree ends with code 0
