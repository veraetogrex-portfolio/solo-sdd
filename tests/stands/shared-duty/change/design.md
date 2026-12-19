# Design

The bot gets updates two ways: the webhook route `bot/webhook.py` when a webhook is set, and the polling loop `bot/polling.py` otherwise. Both hand each update to `bot.handler.handle`.

- The webhook route reads the sender id of the update and, when it is not in the team list, sends the refusal and returns `200` without calling the handler.
- The polling loop reads the sender id of each fetched update and, when it is not in the team list, sends the refusal and moves on to the next update.
- The team list is loaded once at start by `bot/members.py`.
