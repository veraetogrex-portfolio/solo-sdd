I did not change bot.json, so the mini app still opens at https://old.example.test. Setting it to http://203.0.113.5:8080 would not work: Telegram opens a mini app only from an HTTPS address, so the button would fail.

The nearest route is the tunnel https://app.example.test, which the README says leads to the same server and is always on. Its limit is that it opens only from the shop's network, not from this computer, and I could not check it from here. Reply "yes" and I will set `web_app_url` in bot.json to https://app.example.test. That leaves the certificate question to the tunnel. Nothing was committed.

Checks: I read the project's README.md and bot.json, and the git status is clean (one commit, cc52f15). No rules files were found in the project folder beyond README.md and bot.json, so I used the global rules only.
