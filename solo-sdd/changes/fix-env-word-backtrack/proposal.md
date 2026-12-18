# Proposal

## Why

The secret check of the `guard` hook takes quadratic time on a long token without a space or a `/`, so such a command is now decided by the hook's 10-second timeout (refused since `guard-fails-closed`, PR #103) instead of by the check, and before PR #103 it passed.

Reproduction (2026-11-27, `/usr/bin/python3`, the module loaded from `global/work_hooks.py`): `guard_secrets_bash("echo " + "$(" * n, ".", same)` → expected: an answer in well under a second → got: 0.33 s at n = 4,000 and 1.06 s at n = 8,000 (four times the time for twice the input); the orchestrators of `guard-fails-closed` and `history-guard` measured about 75 s and 103 s at 50,000 `$(`.

Cause: `ENV_FILE` (`global/work_hooks.py:35`) opens with the optional folder prefix `(?:[^\s;&|'"<>]*/)?`; `ENV_WORD` (`global/work_hooks.py:1966`) puts only `(?<![\w/.-])` before it, so every `$` and `(` is a start position, and from each one the class run scans to the token's end and backtracks looking for a `/`. `guard_secrets_bash` searches it over the whole command twice (`ENV_WORD.search(raw) or ENV_WORD.search(flat(raw))`, at the end of `guard_secrets_bash`); a profile at n = 8,000 puts 1.06 s of the 1.06 s in those `search` calls.

## What Changes

- Every `.env` name search over Bash text (`ENV_WORD`, used by `env_read` and `guard_secrets_bash`, and the `git add` search of `guard_secrets_bash`) drops `ENV_FILE`'s folder part and starts a name only where a `[\w.-]` run starts (the lookbehind `(?<![\w.-])` in place of `(?<![\w/.-])` plus the folder part). The folder part never changes whether such a search matches: a name after a `/` starts a run too, and the folder part's start can always be put at the start of its run of non-delimiters. Without it each search starts at run starts only and scans each run a bounded number of times, so it runs in time linear in the text's length. Each caller keeps its own flags and tail (`ENV_WORD` case-insensitive with `(?!/)`, the `git add` one case-sensitive without it); the same verdicts are checked by a Hypothesis comparison with the old patterns. `ENV_FILE` and its other callers (the fullmatch ones of Read, Grep, Write and the folder scan, and the `>` overwrite search) do not change.
- At 20,000 repeats of `$(` or 40,000 of `$a` ( with or without a `.env` name at the end, after `echo ` or `git add `, and a 40,000-character run of `x.env.x`) the secret check decides within 2 seconds and the whole hook answers within 8 seconds, before its 10-second timeout; main does not answer `git add ` + 20,000 `$(` within 10 seconds.

## Capabilities

### New Capabilities

### Modified Capabilities
- `secret-guard`: requirement Secret file reads in Bash gains the scenarios A long token answered in time and Names kept by the faster search; the command-guards scenario A plain expansion is not plain for the secret guard keeps its verdict (a kept row).

## Impact

- `global/work_hooks.py`
- `tests/test_work_hooks.py`
- `tests/stands/env-word-backtrack.py`

## Out of Scope

- The 1-second timing assertion of `test_environment_dumps_refused_hostile_input` that failed under parallel load twice on 2026-11-26: its assertion stays; if this fix makes it pass under load, the report says so.
- The quadratic `shlex` word splitting of `split_words` (`global/work_hooks.py`, called by `env_dump` inside the secret check and by the hook's other guards): measured on the branch at `echo ` + 50,000 `$(` (2026-12-18, `/usr/bin/python3`) as 3.6 s of the secret check's 4.7 s and the whole hook at 11.3 s, past its timeout. The 50,000-repeat forms of the first plan wait for a change of its own; this change bounds the 20,000-repeat forms.
- Other quadratic patterns (`REDIRECT` matched per word, `CHANGE_FILE`).
- `fix-action-first-text-gaps` (same plan, PR #110) edits `global/AGENTS.md` and a stand, not this code. `fix-guard-spaced-assignment` also edits `global/work_hooks.py`; the dispatcher runs the two one at a time. `fix-pipe-walk-compound` is merged (#112) and is part of this change's base.

## Depends On

none

## Source

The owner, 2026-11-27: `/spec-plan`, given right after the dispatcher report that named this open item (translated from Russian): "the secret guard's regular expression slows down quadratically on long `$(` nesting, and such commands now run into the 10-second timeout".
