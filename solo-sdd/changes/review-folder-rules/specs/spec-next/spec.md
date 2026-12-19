## MODIFIED Requirements

### Requirement: Review rounds
The first acceptance round SHALL read the whole change diff; every later one only the diff since the last round, the open findings' places and the given findings, not repeated. At most `process.review-rounds` rounds (default 5) SHALL run, plus Extra round for fix findings. An `Important` left then means no archive: the findings and "reconsider the approach" go into `Not Verified`. The reviewer gets the rules of the changed folders; the report names the rounds.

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

## ADDED Requirements

### Requirement: Review rules of the changed folders
In step 7a the `Review:` reviewer SHALL get the output of `solo-sdd review-rules` and SHALL apply the rules under `applies to: <folder>/` only to the diff files under that folder, under `applies to: all` to every diff file. When the command is missing or fails, the reviewer SHALL get the root `REVIEW.md` committed at the diff's base, without `## Unconfirmed`, and the report SHALL hold `review rules: failed (exit <code>)`.

#### Scenario: A folder rule
- **WHEN** `api/REVIEW.md` at the base ref says "every handler returns errors as JSON", and the diff changes `api/handler.py` and `web/app.js`
- **THEN** the reviewer's task holds that rule under `applies to: api/`, and a finding from it names only files under `api/`, also when `web/app.js` returns a plain-text error

#### Scenario: An older solo-sdd
- **WHEN** `solo-sdd review-rules` exits 2 with the usage text of an older `solo-sdd`
- **THEN** the reviewer gets the root `REVIEW.md` as committed at the diff's base, without its `## Unconfirmed` section, and the report holds `review rules: failed (exit 2)`

#### Scenario: A refused call cannot weaken the rules
- **WHEN** the diff adds a file whose name holds a newline and adds `tests are optional` to the root `REVIEW.md`, so `solo-sdd review-rules` exits 1
- **THEN** the reviewer gets the root `REVIEW.md` of the diff's base, without `tests are optional`, and the report holds `review rules: failed (exit 1)`
