# Design

The bot gets updates two ways: the webhook route `bot/webhook.py` when a webhook is set, and the polling loop `bot/polling.py` otherwise. Both hand each update to `bot.handler.handle`.

- The check lives in one place: `check_sender(update)` in `bot/members.py`. It returns `True` for a sender in the team list; for any other sender it sends the refusal and returns `False`.
- The webhook route and the polling loop both call `check_sender(update)` first and call the handler only when it returns `True`; neither holds a check of its own.
- The team list is loaded once at start by `bot/members.py`.
