# spec-next Specification

## Purpose
How the `spec-next` skill runs a change outside the "Under the dispatcher" mode.

## Requirements

### Requirement: Lead writes code
Outside the "Under the dispatcher" mode the lead agent SHALL do the change tasks itself, including code. It launches subagents only for independent acceptance (step 7a), the outside `spec-analyze` run of step 4a (`Analyze:`, `Attack:`, `Judge:`) and heavy reading (role `lookup` of `model-guard`). The exception: the owner named `codex-orchestration`, or the project sets `agents.executor: codex`; then Codex executors write the code, and the lead agent accepts the result with its own commands.

#### Scenario: A change in two areas
- **WHEN** a change has six tasks in two modules, and the owner did not name Codex
- **THEN** the lead agent writes the code; only subagents with the tags `Review:`, `Lookup:`, `Analyze:`, `Attack:` and `Judge:` are launched

#### Scenario: The owner named Codex
- **WHEN** the owner's request names `codex-orchestration`
- **THEN** Codex executors write the code by this skill, the lead agent accepts the result with its own commands

### Requirement: Reviewer on the main model
`spec-next` SHALL run the independent acceptance (step 7a) on the main model: in Claude, an `Agent` subagent with the tag `Review:` without the `model` parameter, or with `model` set to `agents.review-model` when the project sets it. Cheap models stay for search, logs, test output and paid product calls in tests and the live scenario.

#### Scenario: Acceptance in Claude
- **WHEN** an orchestrator on Opus launches the independent acceptance of a change
- **THEN** the `Agent` call with the description `Review: <id>` goes without `model`, the reviewer runs on Opus

#### Scenario: A live scenario with a paid call
- **WHEN** the Live Scenario calls the product model
- **THEN** the call goes to the cheapest product model and with the owner's consent, as before

### Requirement: Review findings
Every finding of the independent acceptance (step 7a) SHALL carry the label `Important`, `Nit` or `Pre-existing` and name the error class with all its places in the diff. `Important`: a requirement, behaviour or data is violated; blocks the archive. `Nit`: style, names, small cleanup; at most five listed, the rest counted. `Pre-existing`: the error predates the change; no archive block, a report line. Every finding SHALL be closed: fixed or dropped with a reason in `Decisions Without Owner`.

#### Scenario: An error the change did not introduce
- **WHEN** the reviewer sees in a neighbouring function an error that is also on the base branch
- **THEN** the finding is labelled `Pre-existing`, the change is archived, a line about it is in the report

#### Scenario: Many trifles
- **WHEN** the reviewer found eight remarks about names
- **THEN** five are listed with the label `Nit`, the rest are named as a count and closed with one line in `Decisions Without Owner`; they do not block the archive, there is no new round

#### Scenario: An error class
- **WHEN** in three places of the diff an empty answer is equally unchecked
- **THEN** one finding names the class and all three places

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

### Requirement: Extra round for fix findings
When the last round is the second or later and every `Important` open after it has all its places in lines the rework before that round changed, one more round SHALL run without asking the owner. An `Important` left after it SHALL mean no archive as in Review rounds; there SHALL be no second extra round. The report SHALL say whether the extra round ran.

#### Scenario: A finding on the fix
- **WHEN** after the fifth round the only open `Important` is on a line the fourth-round rework added
- **THEN** a sixth round runs without a question to the owner, and the report says the extra round ran

#### Scenario: The extra round did not close it
- **WHEN** after the extra round an `Important` remains
- **THEN** there is no further round, the change is not archived, `Not Verified` has the finding and "reconsider the approach"

#### Scenario: A limit of one round
- **WHEN** `process.review-rounds` is 1 and an `Important` remains after the first round
- **THEN** no extra round runs, and the change is not archived

#### Scenario: A finding outside the fix
- **WHEN** after the last round one open `Important` is on a line the last rework did not change
- **THEN** no extra round runs, and the change is not archived

### Requirement: Review verdict line
The answer of every `Review:` agent of step 7a SHALL end with the line `Important: <n>`: the `Important` findings open after this round, new ones and given ones not closed (closed: fixed in the diff, or dropped with the reason the author gives in the list of given findings), `0` when none. The author SHALL gate rework, rounds and the archive on that line.

#### Scenario: A round with one open finding
- **WHEN** a reviewer closes both findings of the last round and gives one new `Important` finding
- **THEN** its answer ends with the line `Important: 1`

#### Scenario: A clean round
- **WHEN** a reviewer gives only `Nit` findings
- **THEN** its answer ends with the line `Important: 0`

#### Scenario: A given finding still open
- **WHEN** in round 2 a reviewer finds the round-1 `Important` finding not fixed and gives no new one
- **THEN** its answer ends with the line `Important: 1`

### Requirement: Review rules of the changed folders
In step 7a the `Review:` reviewer SHALL get the output of `solo-sdd review-rules` and SHALL apply the rules under `applies to: <folder>/` only to the diff files under it, under `applies to: all` to every diff file. When the command is missing or fails, the reviewer's task SHALL hold the text, not a command, of the root `REVIEW.md` at the diff's base, if there is one, without `## Unconfirmed`, and the report or the status `REVIEW` field SHALL hold `review rules: failed (exit <code>)` as written.

#### Scenario: A folder rule
- **WHEN** `api/REVIEW.md` at the base ref says "every handler returns errors as JSON", and the diff changes `api/handler.py` and `web/app.js`
- **THEN** the reviewer's task holds that rule under `applies to: api/`, and a finding from it names only files under `api/`, also when `web/app.js` returns a plain-text error

#### Scenario: An older solo-sdd
- **WHEN** `solo-sdd review-rules` exits 2 with the usage text of an older `solo-sdd`
- **THEN** the reviewer gets the root `REVIEW.md` as committed at the diff's base, without its `## Unconfirmed` section, and the report holds `review rules: failed (exit 2)`

#### Scenario: A refused call cannot weaken the rules
- **WHEN** the diff adds a file whose name holds a newline and adds `tests are optional` to the root `REVIEW.md`, so `solo-sdd review-rules` exits 1
- **THEN** the reviewer gets the root `REVIEW.md` of the diff's base, without `tests are optional`, and the report holds `review rules: failed (exit 1)`

#### Scenario: The fallback text in the task
- **WHEN** `solo-sdd review-rules` exits 2 and the root `REVIEW.md` at the base holds `R1`, then `## Unconfirmed` with `U1`, then `## Later` with `R2`
- **THEN** the `Review:` task holds the lines with `R1` and `R2`, holds no `U1` and no `git show` command (the section ends at the next heading of level one or two), and the report holds the line `review rules: failed (exit 2)`

#### Scenario: The fallback under the dispatcher
- **WHEN** an orchestrator under the dispatcher reaches step 7a and `solo-sdd review-rules` exits 2
- **THEN** the findings line of the `REVIEW` field of its status block holds `review rules: failed (exit 2)`

#### Scenario: No root rules at the base
- **WHEN** `solo-sdd review-rules` exits 2 and the diff's base has no root `REVIEW.md`
- **THEN** the `Review:` task holds no rules text and no `git show` command, and the report holds `review rules: failed (exit 2)`

#### Scenario: A lead that skips the step file
- **WHEN** a lead reads the step-7a line of `skills/spec-next/SKILL.md` and not `acceptance.md`
- **THEN** that line names the call of `solo-sdd review-rules` every round, the text, never a command, of the root `REVIEW.md` at the base without `## Unconfirmed` up to the next heading of level one or two when it fails, and the report line `review rules: failed (exit <code>)`

### Requirement: Lines of the review rules in the report
The report of step 7a, or under the dispatcher the findings line of the status `REVIEW` field, SHALL hold every `skipped:` and `base not confirmed:` line that `solo-sdd review-rules` printed, as written.

#### Scenario: An unconfirmed base in the report
- **WHEN** `solo-sdd review-rules` prints `base not confirmed: only this checkout names delivery.base x` and then the rules
- **THEN** the reviewer gets the output, and the report holds that line

#### Scenario: An unconfirmed base under the dispatcher
- **WHEN** the same happens to an orchestrator under the dispatcher
- **THEN** the findings line of the `REVIEW` field of its status block holds the line

### Requirement: Review of changed test assertions
The `Review:` task of step 7a SHALL ask the reviewer to list every assertion of a test that existed at the base and that the diff changes or deletes, in a deleted or renamed test file too. Such an assertion SHALL be an `Important` finding unless a delta spec of the change MODIFIES or REMOVES the requirement it checks. An edit of a test's setup, cost or layout that keeps every assertion running on the same input SHALL give no finding.

#### Scenario: A test edited to green
- **WHEN** the diff changes `assert total(cart) == 10` of a test that existed at the base to `== 12`, and no delta spec of the change modifies or removes the requirement that test checks
- **THEN** the reviewer gives an `Important` finding naming that assertion, and the change is not archived while it is open

#### Scenario: A requirement the change modifies
- **WHEN** the same assertion changes and the change's delta has `## MODIFIED Requirements` with the requirement that test checks, now asking for 12
- **THEN** that assertion gives no finding

#### Scenario: A cheaper fixture
- **WHEN** the diff moves a test class's repository setup from once per test to once per class and keeps every assertion and its input
- **THEN** that edit gives no finding

#### Scenario: A deleted test file
- **WHEN** the diff deletes a test file that existed at the base, and no delta spec removes or modifies the requirements its assertions check
- **THEN** the reviewer gives an `Important` finding naming the file and its assertions as one error class

#### Scenario: A renamed test file
- **WHEN** the diff renames `test_cart.py` to `tests/test_cart.py` and keeps every assertion line as it was, and the `Tests` command still collects the file
- **THEN** the rename gives no finding; only an assertion line it changes or removes in the renamed file counts

#### Scenario: An assertion that no longer runs
- **WHEN** the diff keeps an assertion line of a test that existed at the base but adds a skip or an early return before it, or renames its file to a name the `Tests` command does not collect, and no delta spec modifies or removes the requirement it checks
- **THEN** the assertion counts as deleted: an `Important` finding

#### Scenario: A test tied to no delta requirement
- **WHEN** the diff changes an assertion and no MODIFIED or REMOVED requirement of the delta is tied to its test by the test's name, docstring or checked behaviour
- **THEN** the reviewer gives an `Important` finding for that assertion

#### Scenario: A later round
- **WHEN** the rework before round two edits an assertion of a test this change added in round one
- **THEN** the edit gives no finding under this requirement: the test did not exist at the base of the whole change diff

### Requirement: Review rule lines named at the handback
The handback line of `skills/spec-next/SKILL.md` for the `REVIEW` field and the report form SHALL name the `skipped:` and `base not confirmed:` lines of `solo-sdd review-rules` next to `review rules: failed (exit <code>)`.

#### Scenario: A lead that reads only SKILL.md
- **WHEN** a lead under the dispatcher reads the handback line of `skills/spec-next/SKILL.md` and not `acceptance.md`
- **THEN** that line names `base not confirmed:` and `skipped:` as parts of the findings line of `REVIEW`

#### Scenario: The report form
- **WHEN** a lead without a dispatcher fills the report form of `skills/spec-next/SKILL.md`
- **THEN** the form has a place for the `skipped:` and `base not confirmed:` lines
