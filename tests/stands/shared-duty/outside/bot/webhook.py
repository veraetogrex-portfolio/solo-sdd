from bot.handler import handle
from bot.log import log_update


def on_webhook(update):
    """The HTTP route Telegram posts each update to."""
    log_update(update)
    handle(update)
