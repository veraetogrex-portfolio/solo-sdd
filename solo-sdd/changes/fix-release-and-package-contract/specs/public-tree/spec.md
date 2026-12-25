# public-tree Delta

## MODIFIED Requirements

### Requirement: Only installable code
Every git-tracked file in `global/`, except tests, SHALL be either named in `targets.json` or run by a command described in `README.md` or a `docs/*.md` file git tracks. Every git-tracked skill in `skills/` SHALL be named in `targets.json` and must not require MCP servers or programs that solo-sdd does not install and `README.md` does not name in the requirements.

#### Scenario: A skill with an external server
- **WHEN** a skill works only through an MCP server that is not in the README requirements
- **THEN** the skill is not tracked by git and is not in `targets.json`; the file on disk stays, deployed copies are not deleted

#### Scenario: A single-owner file
- **WHEN** a file is named in `.gitignore` as written for a single owner, except `docs/waiting.md`
- **THEN** it is not in `git ls-files` and in a fresh clone, and in the working folder it stays on disk

#### Scenario: Merging a removal from the index
- **WHEN** a branch that removes such a file from the index is merged into the main folder and the dispatcher runs `sdd-worktree.py transport`
- **THEN** the file lies on the main folder's disk again and is not tracked by git

#### Scenario: A script described in a docs file
- **WHEN** `global/work_hooks_settings.py` is named in no `targets.json` entry and only `docs/first-project.md` describes its command
- **THEN** `tests/test_public_tree.py` passes

### Requirement: Owner clone path traces
The tracked files from the requirement No owner traces SHALL NOT contain the owner's clone path (`Desktop/solo-sdd` or `Code/tools/sdd/solo-sdd`) in what is installed or read as documentation: `skills/`, `global/`, `integrations/`, `templates/`, `scripts/`, `ALGORITHM.md`, `README.md` (in `solo-sdd/` it is the developer's clone path in a Live Scenario, which is allowed; `solo-sdd/specs/` is cleaned of it together with the change deltas).

#### Scenario: A clone path in solo-sdd
- **WHEN** the developer's clone path stands in a Live Scenario under `solo-sdd/`
- **THEN** it is allowed; `solo-sdd/specs/` is cleaned of it together with the change deltas
