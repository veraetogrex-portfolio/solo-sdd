# shared-duty-check Specification

## Purpose
A duty several entry paths need lives in one place every path passes; the audit and the analysis before code look for a duty written on one path when another path reaches the same effect.

## Requirements

### Requirement: Shared duty in spec-audit
`spec-audit` SHALL, as a working step of its requirement table, follow the entry paths (an endpoint, a command, a handler, a scheduler, a CLI subcommand) that reach each requirement's effect; a duty inside a function every followed path calls ends the walk. A duty (a check, an escape, a limit, a log line) present on one path and missing on another SHALL be a finding naming both, its requirement counted `partial`; a path not followed leaves the row what the followed paths give it.

#### Scenario: A log line on one path only
- **WHEN** the audited code reaches one handler from a webhook route and from a polling loop, the spec requires every incoming update to be logged, and only the webhook route calls `log_update` before the handler
- **THEN** the report has a line `Shared duties: log_update — in bot/webhook.py:<line>, missing on <the polling path>` and its counts hold `partial 1`

#### Scenario: The duty in the shared function
- **WHEN** `log_update` stands inside the handler both routes call, and the README says a job in another repository also calls the handler
- **THEN** the report has the line `Shared duties: one place`

### Requirement: Shared duties report line
The `spec-audit` report SHALL hold one `Shared duties: <duty> — in <file:line>, missing on <path>` line per finding and one `Shared duties: not checked: <path>` line per path whose code between its entry and the effect is out of reach (another repository, dynamic dispatch); a path known to reach a function that holds the duty is covered and gets no such line. `Shared duties: one place` only when there is neither, also when no requirement is reached by two or more paths.

#### Scenario: A path the reviewer cannot follow
- **WHEN** both routes call `log_update` before the handler, and the README says a job in another repository also calls the handler
- **THEN** the report has `Shared duties: not checked:` naming that job and no `Shared duties: one place` line

#### Scenario: A finding and a path not followed
- **WHEN** only the webhook route calls `log_update`, and the README names the outside job
- **THEN** the report has both the `Shared duties: log_update` line and the `Shared duties: not checked:` line

### Requirement: Shared duty as a security control
A shared duty that is a security control (it guards a trust boundary the security pass of `spec-audit` step 4a names) SHALL be one finding: its line, written after step 4a, ends `— <severity>` with the severity that pass gives it, or `— needs validation` when that pass marks it so, and the security findings count it once; a candidate that pass rejects stays a shared-duty finding with no severity, not counted under `Security:`.

#### Scenario: An admin check on one path only
- **WHEN** an admin action is reached from a chat command and from an HTTP endpoint, and only the chat command checks the admin role
- **THEN** the report has one `Shared duties:` line for the admin check naming the HTTP endpoint and ending with the security pass's severity, and the `Security:` findings count it once

### Requirement: Shared duty in spec-analyze
`spec-analyze` pass 5 SHALL ask, for a requirement two or more entry paths reach, where its duty lives. A change whose artifacts name two or more entry paths to one effect and no single place for the duty SHALL get a HIGH finding naming the paths, with the fix "name the one place every path passes".

#### Scenario: Two paths, no place named
- **WHEN** a change's design says a refusal is sent both from the webhook and from the polling loop, and no artifact names where the check runs
- **THEN** `spec-analyze` reports HIGH naming both paths with the fix `name the one place every path passes`

#### Scenario: Two paths, one place named
- **WHEN** the design sends the refusal from both paths and names the one function both call where the check runs
- **THEN** `spec-analyze` reports no HIGH for that duty
