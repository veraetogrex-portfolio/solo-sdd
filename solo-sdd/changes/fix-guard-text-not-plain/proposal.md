# Proposal

## Why

The secret checks of `guard` refuse commands that read no secret. Reproduction, 2026-12-25: `echo "$(date)"; cat > f <<'E'` with the body `see .env` is refused as a read of `.env`, while the same heredoc without `echo "$(date)"; ` passes; `grep -n "\.env" docs/hooks.md` is refused for the backslash of its own pattern. Expected: text that a command writes or searches for is no read.

Of the refusals of these two checks in the local session logs, 520 repeat on the current code (counted 2026-12-25, confirmed); about 200 of them come only from a heredoc body for `cat` or `python3`. A part of the 520 are true refusals.

Cause: `global/work_hooks.py:2489` (`guard_secrets_bash`) takes the heredoc bodies out only to decide whether the command is plain. When it is not, `global/work_hooks.py:2493` hands the whole raw command to `dump_text`, which cuts nothing beside a heredoc, `global/work_hooks.py:2510` searches the whole raw command for a `.env` name, and the text spans of `dump_text` are used for dump words only, never for a `.env` name.

## What Changes

- In a command that is not plain, a heredoc body with a quoted marker that only text readers get no longer counts as a read of `.env` or an environment dump.
- In such a command a quoted search pattern of `grep` or `rg` that names `.env` no longer counts as a read; the files `grep` is given still do.
- Text that a command of the same call may run (a pipe into a shell, a file written and then run by `sh`, `source` or its path) and a command whose heredocs or quotes the guard cannot read as the shell does stay refused, as today.
- `docs/hooks.md` names the two kinds of text, the forms that stay refused (an alias or a function definition in the same command included) and the known limits.

## Capabilities

### New Capabilities

### Modified Capabilities
- `secret-guard`: Text in a command that is not plain (new requirement), Secret file reads in Bash, Environment dumps refused, Known bypasses of the Bash guard
- `command-guards`: Shell forms the text cut cannot read

## Impact

`global/work_hooks.py`, `docs/hooks.md`, `tests/test_work_hooks.py`, `tests/stands/guard-text-not-plain.py`

## Out of Scope

- Other text that names `.env`: a commit message, a comment, `echo` and `printf` words, a `sed`, `awk` or `python3 -c` script, a heredoc with an unquoted marker, a heredoc or a search inside `$(…)`, a pattern glued to its option (`-e"…"`). They stay refused in a command that is not plain.
- `env | grep proxy` and other filtered dumps: they print the environment and stay refused.
- A heredoc body for an interpreter that opens `.env` itself: it passes in a plain command today and is a documented limit; the same limit now holds in a command that is not plain.
- The base swap cases left after `fix-review-base-self-set`: a separate change.

## Depends On

none

## Source

"Yes, fix it" (2026-12-25, translated from Russian), answering the agent's question "Shall we take on the false positives of the secret guard?"
