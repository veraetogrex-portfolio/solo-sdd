# counters bot

A team bot with shared counters. A reset of all counters is started two ways: the chat command `/reset` (`bot/commands.py`) and the HTTP endpoint `POST /admin/reset` of the web panel (`web/routes.py`), which the panel's button calls with the user id of the signed-in user. Both end in `bot.counters.reset_all`.
