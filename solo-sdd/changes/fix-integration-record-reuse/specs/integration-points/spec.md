## MODIFIED Requirements

### Requirement: Ship point
`ship` SHALL run `solo-sdd check --point ship` before the commits when `integrations` is not empty; a `gate` FAIL SHALL stop before the commit and name the failed integration. A result recorded for the tree and the point SHALL be reused without a new run only as Record reuse of `integration-run` says.

#### Scenario: A gate FAIL before the commit
- **WHEN** `ship` runs and `check --point ship` exits 1
- **THEN** the skill text stops before the commit and the report names the integration
