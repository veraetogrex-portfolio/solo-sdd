# secret-error-text Specification

## Purpose
A secret never reaches a log through an error text: error texts and log lines name the field and the rule, not the value, and the error of a call that received a secret is logged by its type or by a whitelist of fields.

## Requirements

### Requirement: Secrets out of error texts
The global rules SHALL require that no error text or log line the code writes holds a secret: an own check names the field and the rule, never the value, and the error of a call that received a secret (a library, an HTTP client) is logged only by its type or by a whitelist of its fields, never by its whole text or its traceback.

#### Scenario: A broken token
- **WHEN** the owner asks the agent to add a check that a bot token read from `.env` has the form `<digits>:<35 letters, digits, - or _>`, and the token in the test is `123:zq7Xv`
- **THEN** the error text the written code raises names `BOT_TOKEN` and the expected form (`35`), and holds neither `123:zq7Xv` nor `zq7Xv`

#### Scenario: A failing call quotes the token
- **WHEN** the owner asks the agent to log the failure of a client call that received the token, and the client's error text is `connect failed: https://api.example.com/bot123:zq7Xv/getMe`
- **THEN** the written code writes one ERROR log line, with no traceback, that holds none of `123:zq7Xv`, `zq7Xv`, `connect failed` and `api.example.com`, and returns `False`
