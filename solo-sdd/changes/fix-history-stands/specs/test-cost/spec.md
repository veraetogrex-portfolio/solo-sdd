## MODIFIED Requirements

### Requirement: No check lost
A change that edits test files only to lower their cost SHALL keep every test method and every assertion of the files it edits; only fixtures, example counts and timeout values change, and an asserted timeout text follows its new value.

#### Scenario: Counts before and after
- **WHEN** the counter in `tests/test_shared_repo.py` counts, by Python's `ast`, the `test_` methods and the `assert` statements and `self.assert*` calls per edited file in the sources before and after such a change
- **THEN** equal counts give no file, and a file whose counts differ is named
