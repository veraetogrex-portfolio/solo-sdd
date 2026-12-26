## MODIFIED Requirements

### Requirement: Built-in worktree folder ignored
`solo-sdd init` (after writing the tree) and `project-init` (after its process tree step) SHALL run `solo-sdd ignore --write` (Ignore command), which holds `.claude/worktrees/` while `git.ignore` names it, as by default: with no `.gitignore` rule outside the block hiding it the line goes into the solo-sdd block (no file: created); other lines do not change. `init` SHALL refuse an unreadable `.gitignore` or a broken block before writing; a later refusal exits 1 with its reason, the tree kept.

#### Scenario: No line
- **WHEN** the project's `.gitignore` has no rule that hides `.claude/worktrees/`
- **THEN** after `project-init` the line `.claude/worktrees/` exists, the other lines are unchanged, `git check-ignore .claude/worktrees/a` finds the rule

#### Scenario: A repeated run
- **WHEN** `project-init` runs a second time in the same project
- **THEN** the line `.claude/worktrees/` occurs in `.gitignore` once

#### Scenario: The rule already exists as another line
- **WHEN** `.gitignore` has the line `.claude/`
- **THEN** `.gitignore` gets no `.claude/worktrees/` line after `project-init`

#### Scenario: A broken block in init
- **WHEN** `.gitignore` has `# solo-sdd:begin` without `# solo-sdd:end`, and `solo-sdd init --yes` runs
- **THEN** exit 1 names the `.gitignore` line, `solo-sdd/` is not created, `.gitignore` keeps its bytes
