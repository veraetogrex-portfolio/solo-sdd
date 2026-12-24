## MODIFIED Requirements

### Requirement: Golden answers held out
The `REVIEW.md` of the variant with it SHALL be written from the sources without the measured changes' owner lines, without the remarks on the PR of any commit of a measured change, and without the project's `REVIEW.md`, and SHALL never be written over it. A finding SHALL match a remark when it names the remark's file and the same problem; the agent running the skill SHALL judge the match, never the reviewer.

#### Scenario: A held-out remark
- **WHEN** a measured change's owner line and an owner comment on its PR state a rule no other source states, and the project has a `REVIEW.md` holding that rule
- **THEN** the `REVIEW.md` of the measured variant has no rule from them, and the project's `REVIEW.md` is unchanged

#### Scenario: Remarks on the plan and archive PRs
- **WHEN** a measured change has `change: x (#1)`, `x (#2)` and `x: archived (#3)`
- **THEN** the PRs left out of the held-out sources are #1, #2 and #3

### Requirement: Reviewer match measured
In the parallel mode the skill SHALL take the K (default 3) latest archived changes, by the archive folder's date prefix, with a diff left and golden answers; fewer found: those, with the count named. A passed-over change with owner remarks SHALL be named. It SHALL run `Review:` on each change's diff without `REVIEW.md` and with it as acceptance hands it, and report matched, missed and extra findings per variant and, per remark, the matching finding.

#### Scenario: The comparison table
- **WHEN** the set has 2 changes with 5 owner remarks
- **THEN** the report has one row per variant whose matched and missed counts add up to 5, with the extra count, and a matched remark names a finding on the remark's file

#### Scenario: No code commit
- **WHEN** an archived change `x` has an owner line, and only `change: x (#1)`, which touches only `solo-sdd/`, belongs to it
- **THEN** the change is skipped, the report names it on the `Skipped changes:` line, and the next archived change with a diff and golden answers takes its place

#### Scenario: A change without owner remarks
- **WHEN** an archived change's only owner line grants a step, and the owner left no remark on its PRs
- **THEN** it is passed over and the report does not name it

#### Scenario: Remarks on a PR without a diff left
- **WHEN** the owner commented on the plan PR #1 of a measured change
- **THEN** the comment is in neither the matched nor the missed count, and the report counts it as not scored

## ADDED Requirements

### Requirement: Commits of a measured change
A commit SHALL belong to a measured change when its subject opens, after an optional `change: `, with the change's id or with a comma-separated list of ids holding it, and the id is followed by a space, `:`, `,` or the end of the subject. A subject that names the id anywhere else SHALL NOT count.

#### Scenario: An id that starts with another id
- **WHEN** the log holds `x (#2)` and `x-home (#5)`, both with code
- **THEN** the diff of `x` holds nothing of `x-home (#5)`

#### Scenario: Several ids in one subject
- **WHEN** a commit `y, x (#6)` touches code
- **THEN** it is a commit of `x` and of `y`, and an owner remark on PR #6 counts once for each of them that is measured

#### Scenario: The id inside another subject
- **WHEN** `light: follow-up of x (#7)` touches code
- **THEN** it is no commit of `x`

### Requirement: Diff of a measured change
A measured change's diff SHALL join, oldest first, the diffs of all its commits, without `solo-sdd/` and the root `AGENTS.md`, `LESSONS.md` and `REVIEW.md`, and without commit messages: all may state golden answers. Its golden answers SHALL be the owner's review remarks, never a grant of a step, in its owner lines and on the PR, the last `(#<n>)` of the subject, of each of its commits with a diff left.

#### Scenario: Plan, code and archive commits
- **WHEN** a change has `change: x (#1)`, `x (#2)` and `x: archived (#3)`, and only `x (#2)` touches a file outside the left-out paths
- **THEN** the reviewer's diff holds the code of `x (#2)`, and the PR remarks among the golden answers come from PR #2

#### Scenario: Two code commits
- **WHEN** `x (#2)` and the later `x: second part (#4)` both touch code
- **THEN** the diff holds the code of both, that of `x (#2)` first, and the PRs are #2 and #4

#### Scenario: A merge commit
- **WHEN** the branch commit `x: part` is merged by the merge commit `x (#2)`, whether or not the main branch moved meanwhile
- **THEN** the diff holds the branch's code once, and the PR is #2

#### Scenario: A branch synced with the main branch
- **WHEN** `x (#2)` is on the main branch, the branch of `x` takes it in by `x: merge main` and is then merged by `x (#5)`
- **THEN** the diff holds the code of `x (#2)` and of the branch, each once, and the PRs are #2 and #5

#### Scenario: A merge commit that names no id
- **WHEN** the branch commit `x: part` is merged by `Merge pull request #2 from o/x`
- **THEN** the diff holds the code of `x: part`, which gives no PR, also when a later `x: follow-up (#3)` is on the main branch

#### Scenario: Left-out files and messages
- **WHEN** the commits of `x` write the owner's remark into the root `AGENTS.md`, `LESSONS.md` and `REVIEW.md` and into a commit message
- **THEN** the reviewer's diff holds the remark nowhere

#### Scenario: A commit without a PR number
- **WHEN** `x: typo` touches code
- **THEN** its code is in the diff and it gives no PR
