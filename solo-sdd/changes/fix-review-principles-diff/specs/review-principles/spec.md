## MODIFIED Requirements

### Requirement: Golden answers held out
The `REVIEW.md` of the variant with it SHALL be written from the sources without the measured changes' remarks and without the project's `REVIEW.md`, never over it. A change's diff SHALL be that of its commits whose subject names its id, outside `solo-sdd/`, its PR their latest `(#<n>)`; no such commit: the change is skipped and named. A finding SHALL match a remark when it names the remark's file and the same problem; the agent running the skill SHALL judge the match, never the reviewer.

#### Scenario: A held-out remark
- **WHEN** a measured change's owner line and an owner comment on its PR state a rule no other source states, and the project has a `REVIEW.md` holding that rule
- **THEN** the `REVIEW.md` of the measured variant has no rule from them, and the project's `REVIEW.md` is unchanged

#### Scenario: Plan, code and archive commits
- **WHEN** a change has `change: x (#1)`, `x (#2)` and `x: archived (#3)`, and only `x (#2)` touches code outside `solo-sdd/`
- **THEN** the reviewer's diff holds the code of `x (#2)`, not an empty diff
