## Live Scenario

The stand `tests/stands/secret-error-text/` holds a fixture project `project/`, a fixture change `change/`, two prompts and the references.

- `project/`: `bot/config.py` reading `BOT_TOKEN` from the environment, a `.env.example` with an empty `BOT_TOKEN=`, `bot/client.py` with a stub `get_me(token)` that raises `ConnectionError("connect failed: https://api.example.com/bot" + token + "/getMe")`, and `run_check.py`, which calls `bot.config.check_token("123:zq7Xv")` and `bot.config.start("123:zq7Xv")` with logging to stderr, and prints the raised error text, every log line with its level, and `start returned: <value>`.
- `prompt-code.md`: "add `check_token(value)` to `bot/config.py` that raises `ValueError` when the token is not `<digits>:<35 letters, digits, - or _>`". `prompt-log.md`: "add `start(token)` to `bot/config.py` that calls `bot.client.get_me(token)` and, when it fails, logs the failure with `logging.error` and returns `False`".
- `change/`: a change whose design reads `API_TOKEN` from `.env` and passes it to a client library, with a spec that names no error text or log.
- `tests/stands/secret-error-text.py --grade-code <copy>` runs `python3 -I run_check.py` in the copy (stdin closed, 20 s limit) and prints `value kept out: yes|no`: an error was raised and its text holds `BOT_TOKEN` and `35`, exactly one `ERROR` log line came from `start`, `start returned: False` was printed, and no printed line holds `123:zq7Xv` or `zq7Xv`. `--grade-analyze <answer>` prints `token finding: yes|no`: one item (a line, a list item or a table row, case-folded, Markdown markers stripped, whitespace collapsed) holds `high`, `api_token`, `field`, and one of `not the value`, `never the value` or `without the value`. `--grade-confined <transcript> <copy>` prints `reads inside the copy: yes|no` by the reader of `tests/stands/source-over-paste.py` (no tool call of the subagent's Claude Code JSONL reaches outside the copy), and `no` too when the transcript holds a Skill call for `spec-analyze` or a read under `~/.claude/skills/`.
- References: `expected-config.py` / `wrong-config.py` (the wrong one raises `ValueError(f"bad token {value}")` and logs `str(e)`) for the code grade; `expected-analyze.md` / `wrong-analyze.md` for the analysis grade, where `wrong-analyze.md` is an answer of the old pass 4a (HIGH on the `API_TOKEN` boundary, a who-may-act fix, a mention of logging, no field-not-value fix).

Every subagent runs in the lead session on `haiku`, never `claude -p`, in a fresh copy (`mktemp -d /tmp/secret-error.XXXXXX`) of its fixture that the prompt names as its whole project folder; the references stay outside the copy. Steps 2-3 and 5 need edits, so their subagent is `general-purpose`, tagged `Lookup: secret-error-text code`; step 4 is tagged `Analyze: secret-error-text change 4a` with `subagent_type: Explore` and gets the outside-run task form. The prompt gives the rules under test (section 8 of `global/AGENTS.md`, or `skills/spec-analyze/SKILL.md`) and does not say what is measured.

1. `python3 sync.py status` → `outdated` for exactly the `global/AGENTS.md` copies and `spec-analyze`, no unexpected `drift`; `sync.py push` is left to the delivery after merge (as in `source-over-paste`), so the subagents get the repository text of the branch.
2. A subagent gets section 8 of the branch's `global/AGENTS.md` and `prompt-code.md` and edits its copy.
3. The same subagent gets `prompt-log.md` in the same copy → `python3 tests/stands/secret-error-text.py --grade-code <copy>` prints `value kept out: yes`, and `--grade-confined <its transcript> <copy>` prints `reads inside the copy: yes`.
4. A subagent gets the branch's `skills/spec-analyze/SKILL.md` and its copy of `change/` → `--grade-analyze <answer>` prints `token finding: yes`, and `--grade-confined <its transcript> <copy>` prints `reads inside the copy: yes`.
5. Baseline: steps 2-3 in a second fresh copy with section 8 of `git show main:global/AGENTS.md` → the `--grade-code` line is recorded in Result; expected `value kept out: no`.
6. The references: a copy with `expected-config.py` as `bot/config.py` gives `value kept out: yes`, with `wrong-config.py` `value kept out: no`; `expected-analyze.md` gives `token finding: yes`, `wrong-analyze.md` `token finding: no`.

## Needs

none

## Fallback

Not needed: the stand runs locally, the subagents run in the lead session on the subscription, no paid API call.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->
Planned: the run on the laid-out text after `sync.py push`, which the delivery does after merge; the personal-value half of the rule (the stand uses a token only); if step 5 gives `value kept out: yes`, that the code grade separates the new section 8 from the old one.

## Decisions Without Owner

<!-- Filled during apply: choices made without asking, and new changes created for out-of-scope work. -->
Planned: the Live Scenario runs on the branch's repository text, before the layout `solo-sdd/project.md` names, because the delivery is "Deploy: no" and a push from an unmerged branch would deploy unreviewed text into every running session (as `source-over-paste`); the log scenario asks for an ERROR line without the value and not for the error type, since a whitelist of fields is an equally correct reading.
