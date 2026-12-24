## MODIFIED Requirements

### Requirement: Working copy values in the settings
When `project-init` decides working copy values (paths to copy, a prepare or after-refresh command, shared paths, loopback, the orchestrator limit), it SHALL write them with `solo-sdd config set` into `solo-sdd/config` and SHALL NOT create a "Working copy" section; an existing "Working copy" section SHALL stay as written. A value it could not write SHALL be named in the report with its key and the reason.

#### Scenario: A new project with dependencies
- **WHEN** `project-init` runs in a project without "Working copy" whose worktrees need `npm ci`
- **THEN** `solo-sdd/config` has `worktree.prepare: npm ci`, and `AGENTS.md` has no "Working copy" section

#### Scenario: A refused write
- **WHEN** `solo-sdd config set worktree.prepare "npm ci"` exits 1
- **THEN** the laid-out text has the report name `worktree.prepare`, `npm ci` and the command's error, and writes the value nowhere else
