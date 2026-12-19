import logging

log = logging.getLogger("updates")


def log_update(update):
    log.info("update %s", update["update_id"])
