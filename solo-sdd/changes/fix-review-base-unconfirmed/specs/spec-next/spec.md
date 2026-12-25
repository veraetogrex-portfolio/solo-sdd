# spec-next Delta

## ADDED Requirements

### Requirement: Lines of the review rules in the report
The report of step 7a, or under the dispatcher the findings line of the status `REVIEW` field, SHALL hold every `skipped:` and `base not confirmed:` line that `solo-sdd review-rules` printed, as written.

#### Scenario: An unconfirmed base in the report
- **WHEN** `solo-sdd review-rules` prints `base not confirmed: only this checkout names delivery.base x` and then the rules
- **THEN** the reviewer gets the output, and the report holds that line

#### Scenario: An unconfirmed base under the dispatcher
- **WHEN** the same happens to an orchestrator under the dispatcher
- **THEN** the findings line of the `REVIEW` field of its status block holds the line
