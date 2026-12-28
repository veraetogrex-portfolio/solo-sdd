## MODIFIED Requirements

### Requirement: Experiment copy carried back
Item 1 of section 0 of the global rules SHALL hold that a copy of a named project for an experiment lives only in a temporary worktree of section 9 (`${TMPDIR:-/tmp}/wt-<name>`; the built-in worktree copies the current repository, not the named one), made by one `cd <project> && …` line in the plain form `guard` lets through, never in the session folder, and that its edits are committed in the project before the report, the worktree removed.

#### Scenario: An experiment worktree
- **WHEN** an agent tries an edit of the fixture project in a copy before applying it
- **THEN** the copy is a `git worktree` under `${TMPDIR:-/tmp}/wt-`, the edit lands as a commit of the project, and `git worktree list` of the project no longer shows the copy

#### Scenario: The rule form passes the guard
- **WHEN** each `git worktree add` example of `global/AGENTS.md` is given to `guard` with its placeholders filled by literal names
- **THEN** every example passes, the one of item 1 as one line with its `cd <project> &&`, at least one is found in item 1 of section 0 and one in section 9, and none of them holds `git -C` or a path in a variable other than the `${TMPDIR:-/tmp}` prefix

## ADDED Requirements

### Requirement: Worktree path in the command
Section 9 of the global rules SHALL hold that the path of a `git worktree add` is written out in that command itself, a literal or a `${TMPDIR:-/tmp}` prefix, never through a variable the agent sets.

#### Scenario: The rule text
- **WHEN** the test reads section 9 of `global/AGENTS.md`
- **THEN** it holds, next to its `git worktree add` example, the clause "the path is written in that command itself, never in a variable you set"
