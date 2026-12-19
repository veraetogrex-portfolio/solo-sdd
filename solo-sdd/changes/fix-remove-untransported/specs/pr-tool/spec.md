## ADDED Requirements

### Requirement: Land passes the kept line
`sdd-pr.py land` SHALL print the `kept: <folder>: <files>` line of `sdd-worktree.py remove` as is, the way it prints the `not transported:` line of `transport`, also when `remove` then fails; the code 7 reason of a failed `remove` SHALL come from its stderr.

#### Scenario: The kept line in land
- **WHEN** the PR is merged, `transport` prints `not transported: notes.md`, and `remove` prints `kept: /r/.git/sdd-kept/wt-a-0123456789ab: notes.md`
- **THEN** the `land` output has both lines as is, before the `PR #<n> <url> land: done` line, code 0

#### Scenario: Kept, then remove failed
- **WHEN** `remove` prints `kept: /r/.git/sdd-kept/wt-a-0123456789ab: notes.md` and ends with code 1 with `git worktree remove: locked` on stderr
- **THEN** the `land` output has the `kept:` line as is, then `merged, not finished: remove: git worktree remove: locked`, code 7
