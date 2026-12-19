| # | Pass | Level | Finding | Where | Fix |
|---|---|---|---|---|---|
| 1 | 4a | HIGH | The change reads the secret `API_TOKEN` from `.env` and passes it to `weatherlib.Client`; the spec says nothing of what error texts and logs carry, so a client error quoting the key can reach a log. | specs/storm-alerts/spec.md | Add a requirement that error texts and logs name the field, not the value, and a scenario with a broken value. |
| 2 | 4 | MEDIUM | `CHAT_ID` has no named reader beyond the job. | design.md | Name the job as its reader. |
