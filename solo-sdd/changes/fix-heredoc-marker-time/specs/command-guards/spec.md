## ADDED Requirements

### Requirement: Time of many heredoc markers
The time `strip_heredocs` of `global/work_hooks.py` and `global/process-guard.py` takes SHALL grow with the length of the command, not with the product of its length and the number of its heredoc markers, on one line or on many. Its answer SHALL be the one it gave before for every command.

#### Scenario: Many markers on one line
- **WHEN** a command is one `cat` with 8,000 markers `<<A<n>` and their bodies
- **THEN** `strip_heredocs` returns within 1 s of CPU time, and the text is that of the old reader

#### Scenario: Many quoted markers and parts
- **WHEN** the line holds 8,000 parts `cat <<'A<n>' |` or `echo "<<A" ;`
- **THEN** the same bound and the same text
