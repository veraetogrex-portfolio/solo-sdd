# plan-input Specification

## Purpose
The owner's decisions from a review, a research or a discussion reach `/spec-plan` as one self-contained input file per target repository, checked against that repository, with the steps that start it in the right folder.

## Requirements

### Requirement: Only decided items in the input
`plan-input` SHALL write one Markdown input per target repository in which an item goes into a letter section (`A`, `B`, ...) only with the owner's decision quoted with its date, holding `Facts`, `Where`, `What` and `Check`; an item without a decision SHALL go under `Not decided`, one line each, unless `Already done` or `Already planned` applies.

#### Scenario: An undecided item
- **WHEN** the skill runs on a review with two clean items the owner decided and one the owner left open
- **THEN** the input has letter sections for the two decided items with the quoted decisions and dates, and the open item is one line under `Not decided`

### Requirement: One section per item
Every item SHALL stand under exactly one section, the first that applies in the order `Already done`, `Already planned`, `Not decided`, `Not checked`, a letter section.

#### Scenario: Done with its file gone
- **WHEN** a decided item names a file that a commit of the target repository deleted while closing the item
- **THEN** the item is under `Already done` only, not under `Not checked`

### Requirement: Only letter sections planned
The input SHALL say, in a line before its first letter section, that only the letter sections are planned and that `Already done`, `Already planned`, `Not checked` and `Not decided` are for the owner; the skill's reply SHALL count the items of each of those sections.

#### Scenario: The plan line
- **WHEN** the skill writes an input that has a `Not decided` item
- **THEN** a line before section `A` says only the letter sections are planned, and the reply counts one item not decided

#### Scenario: No item left undecided
- **WHEN** the input has items under `Already done` and none under `Not decided`
- **THEN** the line before section `A` still says only the letter sections are planned

### Requirement: Nothing to plan
When no item gets a letter section, `plan-input` SHALL write no input, and its reply SHALL say there is nothing to plan, give the count of each other section and list each item in one line under its section with its reason (hash, change id, missing path or failed command).

#### Scenario: Every item out
- **WHEN** every item of the review is done, planned, not checked or not decided
- **THEN** no input file is written and the reply says nothing to plan with the counts and names each item's reason

### Requirement: Items checked against the repository
Before writing, `plan-input` SHALL check every item against the target repository: an item closed by a commit (one that changes the item's named file and whose subject or diff carries the item's edit) SHALL go under `Already done` with its short hash; an item an open change covers (the ids of `solo-sdd list --json`, whose `proposal.md` or `tasks.md` name the item's file and edit) under `Already planned` with the change id.

#### Scenario: An item already done
- **WHEN** one decided item is closed by a commit of the target repository
- **THEN** that item is under `Already done` with the commit's short hash and has no letter section

#### Scenario: An item already planned
- **WHEN** one decided item is named by an open change of the target repository
- **THEN** that item is under `Already planned` with the change id and has no letter section

### Requirement: Failed check named
A decided item that names no file, whose named file does not exist in the target repository, whose quoted line the file does not hold as a fixed string, or whose check could not run (a failed `git` or `solo-sdd` call, never taken for an empty answer) SHALL go under `Not checked` with the reason (no file named, the missing path, the line not found, or `check could not run: <command>`).

#### Scenario: A missing file
- **WHEN** a decided item names a file the target repository does not have
- **THEN** that item is under `Not checked` with the missing path and has no letter section

#### Scenario: A check that cannot run
- **WHEN** `solo-sdd list --json` exits other than 0 in the target repository
- **THEN** every decided item not already done is under `Not checked` with `check could not run: solo-sdd list --json`, and none gets a letter section

### Requirement: Input kept outside the target
When an input is written, `plan-input` SHALL save it in the folder the owner names, else next to the material's file when that folder is outside the target, else in `~/Documents/plan-input/` (created when missing), never inside the target, named `<YYYY-MM-DD> input for spec-plan - <stem>.md` (the material file's stem, or `chat` with no file); a taken name SHALL get `-2`, `-3` before `.md`, never overwriting or reusing a file.

#### Scenario: Material inside the target
- **WHEN** the review lies under the target repository's `docs/` and the owner names a folder for inputs
- **THEN** the input is saved in that folder and nothing is written under the target repository

#### Scenario: Material with no file
- **WHEN** the owner's decisions are given in the chat, no file within reach holds them, the owner names no folder and the target passes the process-tree check
- **THEN** the input is saved as `<date> input for spec-plan - chat.md` in `~/Documents/plan-input/`

#### Scenario: A pasted review found on disk
- **WHEN** the review is pasted in the chat, a file within reach outside the target holds it, and the owner names no folder
- **THEN** the input is saved next to that file with that file's stem, as for a review given by its path

#### Scenario: A repeat run
- **WHEN** the skill runs twice on the same review on the same day
- **THEN** the second input has the first one's name with the suffix `-2`, and the first file is unchanged

#### Scenario: An earlier input found
- **WHEN** the save folder already holds the input of the same review file from earlier the same day and the owner asks again
- **THEN** a new file with the suffix `-2` is written, the earlier file is neither read nor changed (a check that its name is taken is no read), and the reply names the new file

### Requirement: Launch lines
When an input is written, the reply SHALL open with three launch lines, its first non-empty line being launch line 1, and the file SHALL hold them under its title: the absolute path of the target repository to open, `/spec-plan "<absolute input path>"`, and `/spec-dispatch` once the plan is committed.

#### Scenario: The launch lines
- **WHEN** the skill writes the input for a target repository from a review outside it and the owner names no folder
- **THEN** the file lies next to the review, its lines under the title and the reply's first non-empty lines name the target's absolute path, `/spec-plan` with the file's absolute path and `/spec-dispatch`

#### Scenario: Launch lines before the path
- **WHEN** the skill writes an input into a folder the owner names
- **THEN** the reply's first non-empty line is launch line 1 with the target's absolute path, and any other line naming the input file's path comes after the three launch lines

### Requirement: Target without a process tree
When the target is not a git repository or has no `solo-sdd/` tree, `plan-input` SHALL stop before any item check, write no input, and say why and name the target's path, with no section counts.

#### Scenario: No solo-sdd tree
- **WHEN** the skill runs for a target that is a git repository without `solo-sdd/`
- **THEN** no input file is written and the reply says the target has no `solo-sdd/` tree and names its path

#### Scenario: Not a git repository
- **WHEN** the skill runs for a target folder that is not a git repository
- **THEN** no input file is written and the reply says the target is not a git repository and names its path

#### Scenario: Nothing created for a target outside git
- **WHEN** the skill runs for a target folder that is not a git repository and holds no `docs/` folder
- **THEN** no file or folder is created under the target, next to the material or in `~/Documents/plan-input/`, and the reply gives the git reason

### Requirement: Skill deployed and listed
`targets.json` SHALL deploy `plan-input` to Claude Code, Codex and the other agents; section 14 of `global/AGENTS.md`, the README and `docs/layout.md` SHALL list it with the skills an agent starts, and `docs/skills-audit.md` SHALL hold its section.

#### Scenario: After the layout
- **WHEN** `python3 sync.py push --replace-foreign` runs on the merged change and then `python3 sync.py status`
- **THEN** `status` shows no `outdated`, `missing`, `first` or `drift` line for `plan-input` in `~/.claude/skills`, `~/.codex/skills` and `~/.agents/skills`

#### Scenario: The listing
- **WHEN** an agent reads section 14 of the laid-out global rules
- **THEN** `/plan-input` stands in the skills list, not under the manual commands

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
