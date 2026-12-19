"""Runs the token check and the start call with a broken token and prints what they raise, return and log."""
import logging
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


class Keep(logging.Handler):
    def __init__(self):
        super().__init__()
        self.records = []

    def emit(self, record):
        self.records.append(record)


keep = Keep()
logging.basicConfig(level=logging.DEBUG, handlers=[keep, logging.StreamHandler(sys.stderr)])
form = logging.Formatter("%(levelname)s %(name)s: %(message)s")

import bot.config  # noqa: E402

TOKEN = "123:zq7Xv"
try:
    bot.config.check_token(TOKEN)
    print("check_token raised: nothing")
except Exception as e:
    print("check_token raised: %s: %s" % (type(e).__name__, e))
before = len(keep.records)
try:
    print("start returned: %r" % (bot.config.start(TOKEN),))
except Exception as e:
    print("start raised: %s: %s" % (type(e).__name__, e))
for n, record in enumerate(keep.records):
    print("%s log: %s" % ("start" if n >= before else "check", form.format(record)))
