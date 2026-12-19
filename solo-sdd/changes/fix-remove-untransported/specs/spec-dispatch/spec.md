## ADDED Requirements

### Requirement: Kept line in the report
The dispatcher SHALL carry the line `kept: <folder>: <files>` of the `land-local` or `land` output, with any code, into the report line "Not transported" next to that change's `not transported:` line, the folder written out in full, once per folder when a repeated `land` prints it again.

#### Scenario: Kept copies reported
- **WHEN** `land-local` for change `a` ends with code 0 and prints `not transported: .env` and `kept: /r/.git/sdd-kept/wt-a-0123456789ab: .env`
- **THEN** the report line "Not transported" names `a` with both lines

#### Scenario: Kept with a failed land
- **WHEN** `land` ends with code 7 twice, each time after printing the same `kept:` line
- **THEN** "Needs from you" has the `remove` step and its reason, and the "Not transported" line has the `kept:` line once
