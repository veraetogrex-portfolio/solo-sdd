# integration-run Delta

## ADDED Requirements

### Requirement: Both names of a renamed file
The changed files of `solo-sdd check` (the files on a command's stdin, the `--changed` choice of every point and the refusal of a newline) and of the `stop` hook SHALL hold the old and the new path of a renamed file, as they hold the path of a deleted one.

#### Scenario: A Python file renamed to text
- **WHEN** a check has `applies: *.py` and the only change is `git mv r.py r.txt`, committed on the branch or not
- **THEN** `check --point checks --changed` runs it with `r.py` and `r.txt` on stdin

#### Scenario: Review material of a renamed file
- **WHEN** an integration of the point `review` has `applies: *.py` and the only change is the same rename
- **THEN** `check --point review --changed` prints its `MATERIAL` line

#### Scenario: The stop hook after a rename
- **WHEN** the session edited `r.py` and then renamed it to `r.txt`, and no run is recorded for the tree
- **THEN** the `stop` hook names the check with `applies: *.py`
