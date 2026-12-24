## MODIFIED Requirements

### Requirement: Review rounds
The first acceptance round SHALL read the whole change diff; every later one the diff since the last round, the open findings' places and the given findings, not repeated. At most `process.review-rounds` rounds (default 5) SHALL run, plus Extra round for fix findings. An `Important` left then means no archive: the findings and "reconsider the approach" go into `Not Verified`. Every new `Review:` task SHALL hold the rules of the changed folders or their fallback text; the report names the rounds.

#### Scenario: The second round
- **WHEN** after the first round the author fixed one `Important` finding
- **THEN** the second-round reviewer gets the diff since the first round and the list of given findings; it does not repeat a finding it already gave

#### Scenario: The review did not converge
- **WHEN** `process.review-rounds` is not set, and after the fifth round an `Important` remains on a line the last rework did not change
- **THEN** there is no sixth round, the change is not archived, `Not Verified` has the finding and "reconsider the approach"

#### Scenario: The project's review rules
- **WHEN** the project root has `REVIEW.md` at the base ref
- **THEN** the reviewer gets it without its `## Unconfirmed` section, together with the delta specs

#### Scenario: A project limit
- **WHEN** the project's `solo-sdd/config` has `process.review-rounds: 2`, and after the second round an `Important` remains outside the last rework
- **THEN** there is no third round and the change is not archived

#### Scenario: Unconfirmed review rules
- **WHEN** the project's `REVIEW.md` has three rules and a `## Unconfirmed` section with one line
- **THEN** the reviewer gets the three rules and not the unconfirmed line

#### Scenario: A later round keeps the rules
- **WHEN** `solo-sdd review-rules` exits 2, the root `REVIEW.md` at the base holds `R1`, then `## Unconfirmed` with `U1`, then `## Later` with `R2`, and an `Important` of round 1 gives a second round as a new `Review:` task
- **THEN** the round-2 task holds the lines with `R1` and `R2` and no `U1`, as the round-1 task does

#### Scenario: A later round to the same reviewer
- **WHEN** round 2 goes to the round-1 reviewer by `SendMessage`, and `solo-sdd review-rules` prints in round 2 what it printed in round 1
- **THEN** the message need not hold a second copy of the rules; when the output differs, it holds the rules that differ: added, changed or no longer applying

### Requirement: Reviewer failure
If the reviewer ended with an error, returned an empty answer, an answer without the line `Important: <n>` or gave no verdict on every requirement, acceptance SHALL count as not passed. In each round the agent SHALL once rerun the reviewer with the same task; such a run does not count as a round. A second failure in the same round sends the requirements without a verdict, or the round's verdict, into `Not Verified`, the change is not archived, the report names the reviewer failure.

#### Scenario: The reviewer crashed
- **WHEN** the subagent `Review: <id>` returned a tool error without a verdict
- **THEN** the reviewer is rerun with the same task, the round counter did not grow

#### Scenario: A verdict not on all requirements
- **WHEN** the reviewer gave a verdict on two requirements of three
- **THEN** acceptance is not passed; after the second such answer the third requirement goes into `Not Verified`, no archive

#### Scenario: Failures in different rounds
- **WHEN** in the first round the reviewer crashed and the rerun gave a verdict, and in the second round the reviewer crashed again
- **THEN** the second round has its own rerun, this is not a second failure; if the rerun gave a verdict without open `Important` findings, the change is archived

#### Scenario: No verdict line
- **WHEN** a reviewer's answer has no line `Important: <n>`, and so has the rerun's
- **THEN** the reviewer was rerun once, the change is not archived, and `Not Verified` names the round's missing verdict

#### Scenario: A rerun of a SendMessage round
- **WHEN** the round-2 reviewer reached by `SendMessage` fails, and the rerun of that round starts a new `Review:` subagent
- **THEN** the rerun's task holds the round-2 message plus the rules of the changed folders or their fallback text
