# Design

- `alerts/settings.py` reads `API_TOKEN` (the weather service key) and `CHAT_ID` from `.env`.
- `alerts/job.py` builds `weatherlib.Client(token=API_TOKEN)`, calls `client.forecast(city="Oslo", days=1)` and posts one message to `CHAT_ID` when the forecast holds a storm.
- The job runs once a day at 07:00 from cron.
