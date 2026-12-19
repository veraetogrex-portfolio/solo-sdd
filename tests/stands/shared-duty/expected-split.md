| Requirement | Status | Place |
|---|---|---|
| Every update logged | partial | bot/webhook.py:7 |

Requirements: 1 — done 0, partial 1, no 0
P0: 0  P1: 1  P2: 0  P3: 0
Security: no trust boundary
- **Shared duties:** `log_update` — in `bot/webhook.py:7`, missing on the polling loop (`bot/polling.py:10`)
Main: an update fetched by polling is answered without a log line
Fixed: review only
End-to-end scenario: read both routes to the handler
File: not created, report in the chat
