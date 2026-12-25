# project-init Delta

## MODIFIED Requirements

### Requirement: Hidden process artifacts
If `.gitignore` already exists and git ignores (a `!` rule that shows a path again is no hiding) one of the paths `solo-sdd/`, `AGENTS.md` or `CLAUDE.md`, the `project-init` skill SHALL change nothing in `.gitignore` except the solo-sdd block by the requirement Built-in worktree folder ignored, not commit the artifacts, and write into the report the path, the `.gitignore` line that hides it, and that such artifacts reach a worktree only through `sdd-worktree.py`.

#### Scenario: Only CLAUDE.md is hidden
- **WHEN** the existing `.gitignore` has the line `CLAUDE.md`, and no solo-sdd block
- **THEN** only the solo-sdd block is appended to `.gitignore` and committed in a separate commit of `.gitignore` alone, the artifacts are not committed, the report names `CLAUDE.md`, the line `CLAUDE.md` and the transfer only through `sdd-worktree.py`

#### Scenario: A rule that shows the files again
- **WHEN** the existing `.gitignore` has `*.md`, `!AGENTS.md` and `!CLAUDE.md`, or `/*`, `!/AGENTS.md`, `!/CLAUDE.md` and `!/solo-sdd/`
- **THEN** none of the paths counts as hidden, the artifacts are committed by the requirement Process artifacts in git, and the report names no hiding rule
