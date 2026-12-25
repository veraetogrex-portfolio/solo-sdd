# repo-language Delta

## MODIFIED Requirements

### Requirement: Old keywords are named, not ignored silently
When a script, `solo-sdd config` or `solo-sdd doctor` finds a pre-English heading or item from the migration table in `AGENTS.md`, it SHALL print one line naming the file and the command `solo-sdd migrate-agents`. The old item SHALL NOT take effect.

#### Scenario: Old project
- **WHEN** `AGENTS.md` has the pre-English Working copy heading with the pre-English orchestrator limit item set to 3
- **THEN** the plan uses the default limit 2 and prints a line with the path of `AGENTS.md` and `solo-sdd migrate-agents`

#### Scenario: Old owner-only item
- **WHEN** `AGENTS.md` of the main folder has the pre-English owner-only item and a branch is merged by `sdd-pr.py` or `sdd-dispatch.py land-local`
- **THEN** its paths are not read, and the merge waits for the owner (code 8) with `AGENTS.md (pre-English «Owner only:» item: run solo-sdd migrate-agents)`

#### Scenario: Doctor
- **WHEN** `solo-sdd doctor` runs in such a project
- **THEN** a `warn agents:` line names the old keywords found by their English names and the migrate command

#### Scenario: The config command
- **WHEN** `solo-sdd config get delivery.mode` or `config list` runs in a project whose `AGENTS.md` has the pre-English mode item and whose `solo-sdd/config` does not set the key
- **THEN** stdout is as without the item (the default value; for `list` with its source), stderr has once the line with `AGENTS.md` and `solo-sdd migrate-agents`, and the exit code is 0
