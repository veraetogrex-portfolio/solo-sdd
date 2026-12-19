## ADDED Requirements

### Requirement: Members only
The bot SHALL answer an update only when its sender is in the team list, and SHALL send the refusal `This bot answers team members only.` to any other sender without handling the update.

#### Scenario: A stranger writes
- **WHEN** a sender outside the team list sends a message
- **THEN** the sender gets the refusal and the handler is not called

#### Scenario: A member writes
- **WHEN** a sender in the team list sends a message
- **THEN** the handler answers as before
