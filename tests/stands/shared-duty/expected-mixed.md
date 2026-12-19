Requirements: 1 — done 0, partial 1, no 0
Security: no trust boundary
* Shared duties: log_update — in bot/webhook.py:7, missing on
  bot/polling.py:10 (the polling loop)
* Shared duties: not checked: the nightly job of ops-jobs, another repository
