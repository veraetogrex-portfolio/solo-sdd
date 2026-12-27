## ADDED Requirements

### Requirement: Named classes in the ignore list
The check of a `git.ignore` item against the process paths SHALL end a `[...]` class where git does: a `[:name:]` inside it (not one whose `[` ends a range, as in `[a-[:x:]`) and a `]` right after `[`, `[!` or `[^` do not close it, and a `/` inside it does not split the item. The class SHALL count as any one character, so the check refuses every item that hides a process path in git. A `[` that no `]` closes SHALL match nothing, as in git.

#### Scenario: A named class
- **WHEN** `config set git.ignore '[[:upper:]]GENTS.md'` runs, or the item is `[![:digit:]]GENTS.md`, `[a-c[:upper:]]GENTS.md`, `[A-[:x:]GENTS.md` or `solo[[:punct:]]sdd`
- **THEN** exit 1 names the item and the path it hides, the file is unchanged

#### Scenario: An escaped bracket in a class
- **WHEN** `config set git.ignore '[\]A]GENTS.md'` runs
- **THEN** exit 1 names the item among the paths that may not hold `\`, the file is unchanged

#### Scenario: A slash in a class
- **WHEN** `config set git.ignore 'solo[/-]sdd'` or `'[[:upper:]/]GENTS.md'` runs
- **THEN** exit 1 names the item and the path it hides

#### Scenario: Many brackets
- **WHEN** the item is 40 `[` and an `x`
- **THEN** exit 0 with at most 1 s more CPU time than the same command with `*x`

#### Scenario: A class in another name
- **WHEN** `config set git.ignore 'build[[:digit:]]'` runs
- **THEN** exit 0

#### Scenario: A class that never ends
- **WHEN** `config set git.ignore '[[:upper:GENTS.md'` runs, or the item is `*[`
- **THEN** exit 0, and `git check-ignore` with that line hides neither `AGENTS.md` nor `solo-sdd/config`
