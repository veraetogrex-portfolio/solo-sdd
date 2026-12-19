## Purpose
The bot answers Telegram updates and keeps a log of every update it receives.

## Requirements

### Requirement: Every update logged
Every incoming update SHALL be written to the update log before the bot answers it.

#### Scenario: An update arrives
- **WHEN** an update reaches the bot
- **THEN** the update log holds a line with its `update_id` before the answer is sent
