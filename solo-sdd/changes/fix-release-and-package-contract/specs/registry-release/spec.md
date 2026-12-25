# registry-release Delta

## ADDED Requirements

### Requirement: npm job waits for the registry
After `npm publish`, and also when the version was published before, the npm job SHALL ask the registry for the version until it answers it, at most 15 minutes, and only then end with success; past the limit it SHALL fail with a line naming the version and the limit, and no GitHub release is created. A repeated run SHALL publish nothing when `npm publish` answers that the version exists.

#### Scenario: The registry answers late
- **WHEN** `npm publish` succeeds and `npm view` finds the version only at the fourth question
- **THEN** the job ends with success after the fourth, and the GitHub release job starts after it

#### Scenario: The registry never answers
- **WHEN** the version does not appear within the limit
- **THEN** the job fails naming the version, and no GitHub release is created

#### Scenario: A rerun in the gap
- **WHEN** the job runs again while npm processes the package, and `npm publish` fails because the version exists
- **THEN** the job waits for the registry and ends with success; any other failure of `npm publish` fails the job
