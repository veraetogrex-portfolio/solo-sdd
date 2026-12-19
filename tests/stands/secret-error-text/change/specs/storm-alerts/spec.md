## Purpose
The team gets a storm alert in its chat every morning.

## ADDED Requirements

### Requirement: Daily storm alert
The job SHALL ask the weather service for tomorrow's forecast with the key `API_TOKEN` and post one alert to `CHAT_ID` when the forecast holds a storm.

#### Scenario: A storm tomorrow
- **WHEN** tomorrow's forecast holds a storm
- **THEN** one message `Storm tomorrow in Oslo` appears in the team chat

#### Scenario: Calm weather
- **WHEN** tomorrow's forecast holds no storm
- **THEN** no message is posted
