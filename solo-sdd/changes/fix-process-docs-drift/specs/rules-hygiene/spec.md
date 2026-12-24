## MODIFIED Requirements

### Requirement: Wording edits without a run
An edit SHALL need no run only when the instruction keeps its action: a pressure word (guide group 1a, capitals such as `IMPORTANT` or `YOU MUST` used for emphasis) is lowered, a fossil (group 1d, a retired model, tool or fact) is replaced by the current one, a history narrative (group 2) becomes the action it teaches, or a contradiction is resolved toward the rule of the later archived change, named in the row. Any other edit is a behaviour edit.

#### Scenario: A pressure word
- **WHEN** the audit finds `IMPORTANT:` before an instruction in a skill
- **THEN** the word goes, the instruction stays word for word, and the row is `fixed`

#### Scenario: A line kept for Codex
- **WHEN** the audit proposes to drop a line of `global/AGENTS.md` that holds no boundary, because the current Claude model follows it without being told
- **THEN** the line stays, since dropping it removes an instruction and the file is read by Codex too, and the row reads `kept: proposed <edit>, waits for a run`

#### Scenario: A pressure word left in a file
- **WHEN** a capitalised `IMPORTANT` stands in a file of the prompt audit surface and no `kept:` row quotes its line
- **THEN** `python3 tests/stands/rules-audit.py` prints `signal: <file>:<line>`

#### Scenario: A history narrative
- **WHEN** an audit row rewrites an incident story into the rule it teaches, keeping its action
- **THEN** the row is `fixed` without a run
