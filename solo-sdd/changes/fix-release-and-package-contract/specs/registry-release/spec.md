# registry-release Delta

## ADDED Requirements

### Requirement: npm job waits for the registry
After `npm publish`, and also when the version was published before, the npm job SHALL ask the registry for the version until it answers it, asking for at most 15 minutes, and only then end with success; past the limit it SHALL fail with a line naming the version and the limit, and no GitHub release is created. When `npm publish` answers that the version exists, the job SHALL go on to the same wait; any other failure SHALL fail it.

#### Scenario: The registry answers late
- **WHEN** `npm publish` succeeds and `npm view` finds the version only at the fourth question
- **THEN** the job ends with success after the fourth, and the GitHub release job starts after it; an answer to a question asked within the limit counts, also when it comes later

#### Scenario: The registry never answers
- **WHEN** every `npm view` after `npm publish` fails, by a 404 or by any other error, with a pause of 15 seconds between questions and none asked later than 15 minutes after `npm publish` returned
- **THEN** the job fails with a line naming the version and the 15 minutes, followed by the last answer of `npm view`, and no GitHub release is created

#### Scenario: A rerun in the gap
- **WHEN** the job runs again while npm processes the package, and `npm publish` fails with an output that holds `cannot publish over` in any letter case
- **THEN** the job waits for the registry and ends with success

#### Scenario: Another failure of the publication
- **WHEN** `npm publish` fails with an output that does not hold `cannot publish over`, for example a refused `latest` tag or an `E403` about rights
- **THEN** the job prints that output and fails without a further question to the registry
