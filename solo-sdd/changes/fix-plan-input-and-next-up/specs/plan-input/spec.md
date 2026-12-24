## MODIFIED Requirements

### Requirement: Only letter sections planned
The input SHALL say, in a line before its first letter section, that only the letter sections are planned and that `Already done`, `Already planned`, `Not checked` and `Not decided` are for the owner; the skill's reply SHALL count the items of each of those sections.

#### Scenario: The plan line
- **WHEN** the skill writes an input that has a `Not decided` item
- **THEN** a line before section `A` says only the letter sections are planned, and the reply counts one item not decided

#### Scenario: No item left undecided
- **WHEN** the input has items under `Already done` and none under `Not decided`
- **THEN** the line before section `A` still says only the letter sections are planned

### Requirement: Skill deployed and listed
`targets.json` SHALL deploy `plan-input` to Claude Code, Codex and the other agents; section 14 of `global/AGENTS.md`, the README and `docs/layout.md` SHALL list it with the skills an agent starts, and `docs/skills-audit.md` SHALL hold its section.

#### Scenario: After the layout
- **WHEN** `python3 sync.py push --replace-foreign` runs on the merged change and then `python3 sync.py status`
- **THEN** `status` shows no `outdated`, `missing`, `first` or `drift` line for `plan-input` in `~/.claude/skills`, `~/.codex/skills` and `~/.agents/skills`

#### Scenario: The listing
- **WHEN** an agent reads section 14 of the laid-out global rules
- **THEN** `/plan-input` stands in the skills list, not under the manual commands

## ADDED Requirements

### Requirement: Quoted lines searched whole
`plan-input` SHALL search each non-empty line of an item's quote on its own, as a fixed string, whatever quotes or shell characters it holds; the quote is found only when every such line is, and a quote with none counts as no quote. A temporary file of the search SHALL lie outside the target and be removed whatever the result; a failed `grep` or temporary file SHALL give `check could not run: <command>`.

#### Scenario: A line with a quote
- **WHEN** a decided item quotes the line `x = 'a'`, and `app.py` of the target repository holds it
- **THEN** the item is not under `Not checked` for that line, and the check creates or changes no file of the target repository

#### Scenario: One of two lines gone
- **WHEN** a decided item quotes two lines and the named file holds only the first
- **THEN** the item is under `Not checked` with `line not found: <the second line>`

### Requirement: Paths outside the target
A path an item names, after a deployed copy is replaced by its source, that resolves outside the target repository SHALL count as a missing path: no check opens it or runs `git` or `grep` on it. No check SHALL let the shell run text of a path.

#### Scenario: A path outside the target
- **WHEN** a decided item names `../outside.py`, a file that exists next to the target repository
- **THEN** the item is under `Not checked` with that path as the missing path, and the file is not opened

#### Scenario: A deployed copy named
- **WHEN** a decided item names `~/.claude/skills/x/SKILL.md`, whose source is `skills/x/SKILL.md` of the target
- **THEN** the checks run on `skills/x/SKILL.md`, and the item is not `Not checked` for its path

#### Scenario: Shell text in a path
- **WHEN** an item names the target's file `it's $(touch x).py`
- **THEN** the checks read that file and no file `x` appears
