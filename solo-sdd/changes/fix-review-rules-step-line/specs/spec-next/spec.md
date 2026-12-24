## MODIFIED Requirements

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
