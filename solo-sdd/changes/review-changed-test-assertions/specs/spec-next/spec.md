## ADDED Requirements

### Requirement: Review of changed test assertions
The `Review:` task of step 7a SHALL ask the reviewer to list every assertion of a test that existed at the base and that the diff changes or deletes, in a deleted or renamed test file too. Such an assertion SHALL be an `Important` finding unless a delta spec of the change MODIFIES or REMOVES the requirement it checks. An edit of a test's setup, cost or layout that keeps every assertion SHALL give no finding.

#### Scenario: A test edited to green
- **WHEN** the diff changes `assert total(cart) == 10` of a test that existed at the base to `== 12`, and no delta spec of the change modifies or removes the requirement that test checks
- **THEN** the reviewer gives an `Important` finding naming that assertion, and the change is not archived while it is open

#### Scenario: A requirement the change modifies
- **WHEN** the same assertion changes and the change's delta has `## MODIFIED Requirements` with the requirement that test checks, now asking for 12
- **THEN** that assertion gives no finding

#### Scenario: A cheaper fixture
- **WHEN** the diff moves a test class's repository setup from once per test to once per class and keeps every assertion
- **THEN** that edit gives no finding

#### Scenario: A deleted test file
- **WHEN** the diff deletes a test file that existed at the base, and no delta spec removes or modifies the requirements its assertions check
- **THEN** the reviewer gives an `Important` finding naming the file and its assertions as one error class

#### Scenario: A renamed test file
- **WHEN** the diff renames `test_cart.py` to `tests/test_cart.py` and keeps every assertion line as it was
- **THEN** the rename gives no finding; only an assertion line it changes or removes in the renamed file counts
