# Proposal

## Why

The team misses storm warnings: nobody reads the forecast every morning.

## What Changes

- A daily job asks the weather service for tomorrow's forecast and posts a storm alert to the team chat.

## Capabilities

### New Capabilities
- `storm-alerts`: a daily storm alert in the team chat.

## Impact

- `alerts/job.py`
- `alerts/settings.py`
- `tests/test_job.py`

## Out of Scope

- Alerts for other kinds of weather.

## Depends On

none

## Source

The owner: "post a storm alert to the chat every morning".
