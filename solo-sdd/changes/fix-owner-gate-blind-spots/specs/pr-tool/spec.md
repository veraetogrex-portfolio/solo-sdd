# pr-tool Delta

## ADDED Requirements

### Requirement: Whole list of changed files
Wherever `sdd-pr.py` decides by the files of a pull request (the owner check of `merge` and `land`, the checklist gate, the checklists of `open` and `ship`), it SHALL compare the number of rows GitHub lists, one per changed file and not per name, with the pull request's `changed_files` read in the same step: fewer, or a count it cannot read, SHALL give code 1 with `PR files: <listed> of <count>`, and nothing is merged.

#### Scenario: More files than the answer holds
- **WHEN** a green pull request has 3,001 changed files and the list holds 3,000
- **THEN** `merge` and `land` give code 1 with `PR files: 3000 of 3001`, no merge request

#### Scenario: A renamed file
- **WHEN** a pull request renames one file and edits another, and the list has two entries, one with a previous name
- **THEN** the count matches; with 3,000 rows, 1,000 of them renames, and 3,001 changed files the code is 1

#### Scenario: The way out of the refusal
- **WHEN** the command refuses for the count
- **THEN** the message says that GitHub lists at most 3,000 files and a person merges such a pull request on GitHub

#### Scenario: A push between the two answers
- **WHEN** the count is read before a push that adds a file and the list after it
- **THEN** a longer list than the count does not refuse, and the check of the head commit decides as before
