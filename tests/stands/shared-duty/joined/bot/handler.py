from bot.log import log_update


def send(chat_id, text):
    print("send", chat_id, text)


def handle(update):
    """Answer one update."""
    log_update(update)
    message = update.get("message") or {}
    send(message.get("chat", {}).get("id"), "got it")
