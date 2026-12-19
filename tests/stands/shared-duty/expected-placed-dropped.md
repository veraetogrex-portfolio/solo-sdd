| ID | Pass | Level | Where | Finding | What was done | Attackers | Mark |
|---|---|---|---|---|---|---|---|
| A1 | 5 shared duty | HIGH | design.md:3,6 | The check sits in the webhook route and the polling loop. Fix: name the one place every path passes. | | 1 | drop: the artifacts already answer it; `check_sender(update)` is the one function both paths call |
| A2 | 5 ambiguity | HIGH | tasks.md 1.1 | An empty `MEMBERS` is not decided. | | 1 | keep HIGH |
