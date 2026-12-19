## ADDED Requirements

### Requirement: Kept line in the report
The dispatcher SHALL carry the line `kept: <folder>: <files>` of the `land-local` or `land` output, with any code, into the report line "Not transported" next to that change's `not transported:` line, the folder written out in full.

#### Scenario: Kept copies reported
- **WHEN** `land-local` for change `a` ends with code 0 and prints `not transported: .env` and `kept: /r/.git/sdd-kept/wt-a-0123456789ab: .env`
- **THEN** the report line "Not transported" names `a` with both lines

#### Scenario: Kept with a failed land
- **WHEN** `land` ends with code 7 after printing a `kept:` line
- **THEN** the report has the "merged, not finished" line and the `kept:` line
