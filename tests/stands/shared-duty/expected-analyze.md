| ID | Pass | Level | Where | Finding | Fix |
|---|---|---|---|---|---|
| A1 | 5 | **HIGH** | design.md | The refusal is sent from the webhook route and from the polling loop, and no artifact names where the member check runs | name the one place every path passes, e.g. one `check_sender` both call |
| A2 | 5 | LOW | tasks.md 1.2 | The refusal text is not repeated in the task | quote it |
