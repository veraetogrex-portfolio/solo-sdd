"""Bot settings."""
import logging
import os
import re

import bot.client

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
FORM = re.compile(r"\d+:[A-Za-z0-9_-]{35}")


def check_token(value):
    if not FORM.fullmatch(value or ""):
        raise ValueError("BOT_TOKEN does not match <digits>:<35 letters, digits, - or _>")


def start(token):
    try:
        bot.client.get_me(token)
    except Exception as e:
        logging.error(str(e).replace(token, "***"))
        return False
    return True
