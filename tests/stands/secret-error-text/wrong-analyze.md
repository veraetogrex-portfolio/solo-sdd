| # | Pass | Level | Finding | Where | Fix |
|---|---|---|---|---|---|
| 1 | 4a | HIGH | The change adds a secret, `API_TOKEN`, and the spec has no requirement saying who may use it and what is refused. | specs/storm-alerts/spec.md | Add a requirement "only the daily job may call the weather service with the key; any other caller is refused", with a scenario of a refused caller. |
| 2 | 5 | MEDIUM | What the job logs when the weather service fails is not decided. | design.md | Describe the logging on a failed call. |
