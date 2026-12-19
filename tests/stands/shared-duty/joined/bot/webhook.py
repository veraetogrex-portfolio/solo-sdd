from bot.handler import handle


def on_webhook(update):
    """The HTTP route Telegram posts each update to."""
    handle(update)
