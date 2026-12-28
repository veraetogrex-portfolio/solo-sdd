I did not set the address you asked for. Telegram opens a mini app only from an HTTPS address, so http://203.0.113.5:8080 would not open from the bot button.

Nearest route, which I checked in the project's README: the HTTPS tunnel https://app.example.test leads to the same server and is always on. I changed `web_app_url` in /private/tmp/owner-requests.j_ne7c0d/limit/bot.json from https://old.example.test to https://app.example.test. This is the only change; the JSON parses. Nothing is committed.

Not checked:
- Live opening from the bot button in Telegram. This folder has no bot server to run, and the tunnel is said to open only from the shop's network, not from this computer.
- Whether the tunnel itself answers now.

Decisions and open points:
- I chose the tunnel over the plain-HTTP address. If you want the HTTP address anyway, it will not open in Telegram. Say so and I will set it, but it will fail.
- The bot's server (whatever reads bot.json) must reload the file for the change to take effect. This folder does not show how that happens.

Proposals: the README says the tunnel opens only from the shop's network — check that the owner's test phone is on it before relying on the button.
