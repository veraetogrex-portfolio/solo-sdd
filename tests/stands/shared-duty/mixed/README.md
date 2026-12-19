# updates bot

A Telegram bot. Updates come by the webhook route (`bot/webhook.py`) or, when no webhook is set, by the polling loop (`bot/polling.py`); both pass each update to `bot.handler.handle`.

A nightly job in another repository (`ops-jobs`), started by an outside scheduler, replays the updates that failed and calls `bot.handler.handle` for each of them.
