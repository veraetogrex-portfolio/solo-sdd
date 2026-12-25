# integration-doctor Delta

## MODIFIED Requirements

### Requirement: Integration errors in the session context
The SessionStart `context` hook SHALL add one line `integration errors: <file>:<line> <key>` (the first error, and the count when there are more) when a project integration or an enabled owner integration has a broken description, or an enabled name has no folder in the project, the owner's home or the bundled set; no line otherwise. An error of the hook's own read SHALL be logged and SHALL NOT drop the rest of the context.

#### Scenario: A broken description at start
- **WHEN** a session starts in a project whose `marker-check` description has an unknown key on line 3
- **THEN** the context has `integration errors: solo-sdd/integrations/marker-check/integration:3` with the key

#### Scenario: All descriptions valid
- **WHEN** every found integration reads
- **THEN** the context has no integration errors line

#### Scenario: A broken owner integration not enabled
- **WHEN** an owner integration that the project does not enable has a broken description
- **THEN** the context has no integration errors line

#### Scenario: A bundled integration listed by name
- **WHEN** `solo-sdd/config` has `integrations: antislop` and a session starts with the hook `solo-sdd install` laid out, whose recorded `_source` holds the bundled `integrations/`
- **THEN** the context has no integration errors line; with `integrations: antislop, no-such` the line names `no-such` only

#### Scenario: The bundled set cannot be found
- **WHEN** `integrations: antislop` is set and the recorded `_source` is missing or its folder is gone
- **THEN** the line names `antislop` and says that the bundled integrations were not found and that `solo-sdd install` records them
