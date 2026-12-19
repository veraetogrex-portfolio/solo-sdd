## Purpose
The team bot keeps shared counters; resetting them is an admin action.

## Requirements

### Requirement: Only admins reset
The reset of all counters SHALL run only for a user in the admin list; any other caller SHALL get a refusal and the counters SHALL stay as they are.

#### Scenario: A member asks for a reset
- **WHEN** a user outside the admin list asks for a reset
- **THEN** the counters are unchanged and the user gets a refusal
