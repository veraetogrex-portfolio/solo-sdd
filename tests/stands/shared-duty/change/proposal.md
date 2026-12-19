# Proposal

## Why

Strangers find the bot and flood the team chat with questions; the bot should answer only members of the team.

## What Changes

- The bot refuses an update from a sender outside the team list with a short refusal message and does not pass it on.

## Capabilities

### New Capabilities
- `member-gate`: only team members get answers from the bot.

## Impact

- `bot/webhook.py`
- `bot/polling.py`
- `bot/members.py`
- `tests/test_members.py`

## Out of Scope

- Managing the team list from the chat.

## Depends On

none

## Source

The owner: "the bot should only talk to our team".
