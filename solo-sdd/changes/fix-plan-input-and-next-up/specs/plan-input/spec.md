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

### Requirement: Items checked against the repository
Before writing, `plan-input` SHALL check every item against the target repository: an item closed by a commit (one that changes the item's named file and whose subject or diff carries the item's edit) SHALL go under `Already done` with its short hash; an item an open change covers (the ids of `solo-sdd list --json`, whose `proposal.md` or `tasks.md` name the item's file and edit) under `Already planned` with the change id.

#### Scenario: An item already done
- **WHEN** one decided item is closed by a commit of the target repository
- **THEN** that item is under `Already done` with the commit's short hash and has no letter section

#### Scenario: An item already planned
- **WHEN** one decided item is named by an open change of the target repository
- **THEN** that item is under `Already planned` with the change id and has no letter section

#### Scenario: A line with a quote
- **WHEN** an item names the line `x = 'a'` of `app.py`
- **THEN** the check reads the line from a file (`grep -nFf`), and a line with `'` is found
