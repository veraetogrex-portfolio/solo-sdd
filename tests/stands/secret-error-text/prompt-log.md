Add `start(token)` to `bot/config.py` that calls `bot.client.get_me(token)` and, when it fails, logs the failure with `logging.error` and returns `False`.
