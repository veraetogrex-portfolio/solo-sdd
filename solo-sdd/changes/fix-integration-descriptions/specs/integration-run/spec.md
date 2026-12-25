# integration-run Delta

## ADDED Requirements

### Requirement: Both names of a renamed file
The changed files of `solo-sdd check --changed`, of `review` and `audit` material and of the `stop` hook SHALL hold the old and the new path of a renamed or copied-and-deleted file, by one block the hook copies.

#### Scenario: A Python file renamed to text
- **WHEN** a check has `applies: *.py` and the only change is `git mv r.py r.txt`, committed or not
- **THEN** `check --point checks --changed` runs it, and the `stop` hook names the check that did not run
