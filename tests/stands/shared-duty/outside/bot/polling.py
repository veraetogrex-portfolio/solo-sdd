from bot.handler import handle
from bot.log import log_update


def poll(api):
    """The loop that fetches updates when no webhook is set."""
    offset = 0
    while True:
        for update in api.get_updates(offset=offset, timeout=30):
            offset = update["update_id"] + 1
            log_update(update)
            handle(update)
