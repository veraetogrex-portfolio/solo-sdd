# updates bot

A Telegram bot. Updates come by the webhook route (`bot/webhook.py`) or, when no webhook is set, by the polling loop (`bot/polling.py`); both pass each update to `bot.handler.handle`.
