## 1. Implementation

- [ ] 1.1 `alerts/settings.py` reads `API_TOKEN` and `CHAT_ID` from `.env`; proven by `tests/test_job.py::test_settings`
- [ ] 1.2 `alerts/job.py` calls the weather client with `API_TOKEN` and posts the alert on a storm, nothing otherwise; proven by `tests/test_job.py::test_storm` and `test_calm` with the client stubbed

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario from verification.md
- [ ] 2.2 Archive the change
