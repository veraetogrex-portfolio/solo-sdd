## ADDED Requirements

### Requirement: Land passes the kept line
`sdd-pr.py land` SHALL print the stdout of `sdd-worktree.py remove`, which holds its `kept: <folder>: <files>` line, the way it prints the stdout of `transport`, also when `remove` then fails; the code 7 reason of a failed `remove` SHALL come from its stderr.

#### Scenario: The kept line in land
- **WHEN** the PR is merged, `transport` prints `not transported: notes.md`, and `remove` prints `kept: /r/.git/sdd-kept/wt-a-0123456789ab: notes.md`
- **THEN** the `land` stdout has both lines as is, before the `PR #<n> <url> land: done` line, code 0

#### Scenario: Kept, then remove failed
- **WHEN** the worktree is locked (`git worktree lock --reason locked`), so `remove` prints `kept: /r/.git/sdd-kept/wt-a-0123456789ab: notes.md` and ends with code 1
- **THEN** the `land` stdout has the `kept:` line as is, stderr has `merged, not finished: remove: error: git worktree remove: fatal: cannot remove a locked working tree, lock reason: locked`, code 7
