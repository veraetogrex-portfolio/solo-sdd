# command-guards Delta

## MODIFIED Requirements

### Requirement: Shell forms the text cut cannot read
The hooks SHALL cut no commit message and no search pattern on a line that holds `$'`, `=(`, a word starting with `#`, or a `${` that is not a plain parameter expansion, and SHALL check every word of that line; this comes before Messages and paths are not commands and Search pattern is not a command. A plain parameter expansion (`${`, only letters, digits and the signs `_ # : - = + ? % / . @ * ! , ^ ~`, `}`) SHALL NOT stop the cut.

#### Scenario: A plain expansion before a search
- **WHEN** the agent runs `T="${TMPDIR:-/tmp}"; grep -n "kill" docs/x.md`
- **THEN** `process-guard` lets it through

#### Scenario: A plain expansion before a message in a process tree
- **WHEN** the agent runs `T="${TMPDIR:-/tmp}"; git commit -m "a; gh pr merge 5"` in a project with a `solo-sdd/` tree
- **THEN** `guard` lets it through; `T=${X:-"a b"}; git commit -m "a; gh pr merge 5"` is refused

#### Scenario: A plain expansion is not plain for the secret guard
- **WHEN** the agent runs `T="${TMPDIR:-/tmp}"; echo "process.env"`
- **THEN** `guard` refuses it, as before: Secret file reads in Bash counts a `.env` name in a command holding `${` outside the text of its requirement Text in a command that is not plain

#### Scenario: A brace command substitution
- **WHEN** the agent runs `X=${ kill 1; }; git commit -m "done"`
- **THEN** the command is refused

#### Scenario: An expansion the cut cannot read
- **WHEN** the agent runs `echo ${X:-"a b"}; git commit -m "graceful shutdown"`, `echo ${X:-\}}; git commit -m "graceful shutdown"` or `T=${X; git commit -m "graceful shutdown"`
- **THEN** the command is refused: a quote, a backslash or a missing `}` can move quote boundaries, so the line is checked uncut, as before

#### Scenario: A zsh process substitution
- **WHEN** the agent runs `git commit -m =(kill 1)`, `T="${TMPDIR:-/tmp}"; git commit -m =(kill 1)` or `grep =(kill 1) x`
- **THEN** `process-guard` refuses each: zsh runs the command inside `=(…)`, so the line is checked uncut; `git commit -m =(gh pr merge 5)` in a project with a `solo-sdd/` tree is refused by `guard`

#### Scenario: A known false refusal of an array assignment
- **WHEN** the agent runs `A=(x y); git commit -m "graceful shutdown"`
- **THEN** the command is refused: `=(` anywhere on the line stops the cut, an array assignment included, and a test pins it
