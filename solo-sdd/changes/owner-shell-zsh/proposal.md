# Proposal

## Why

The owner pastes the commands agents give into zsh, the default login shell on macOS, and zsh differs from bash where an agent's habit is bash: an unmatched glob is an error (`NOMATCH`, on by default) instead of staying a word, an unquoted `$var` is not split into words (`SH_WORD_SPLIT`, off by default), and a command kept in a string variable does not run as a command line. Two of the owner's projects wrote it as a lesson on 2026-12-18: products/ref ("check commands in the shell the instruction prescribes: in zsh do not keep a command in a string variable") and _sandbox/advance-report ("pass several paths as separate words or an array, never through an unquoted variable: zsh does not split it"). On 2026-12-18 an agent session in this repository ran `grep -rn … --include=*.py solo_sdd global` through its zsh shell and got `(eval):2: no matches found: --include=*.py`.

`global/AGENTS.md` section 1 asks for one pasteable block with `cd` to a full path and says nothing about the shell; zsh is named nowhere in `global/AGENTS.md`, `skills/` or `ALGORITHM.md` (searched 2026-12-18).

## What Changes

- Section 1 of `global/AGENTS.md`, the terminal commands line: a command for the owner runs as written when pasted into zsh and into bash: a glob or `?` meant for the program is quoted, several paths go as separate words (never a path list in one variable), no command is kept in a variable to run later, no line is only a `#` comment, and no `!` stands inside double quotes.
- A stand `tests/stands/owner-shell/` with its runner pastes an agent's answer into interactive `zsh -f -i` and `bash --norc -i` in a temp copy of a fixture folder and grades a glob count and a two-path word count; tests of the runner on hostile input.
- Practitioner checks: zsh option NOMATCH — https://zsh.sourceforge.io/Doc/Release/Options.html; zsh option SH_WORD_SPLIT — https://zsh.sourceforge.io/Doc/Release/Options.html; ShellCheck SC2086 (double quote to prevent globbing and word splitting) — https://www.shellcheck.net/wiki/SC2086.

## Capabilities

### New Capabilities
- `owner-shell`: commands the agent gives the owner run as written in zsh and in bash.

### Modified Capabilities

## Impact

- `global/AGENTS.md`
- `tests/test_skill_commands.py`
- `tests/stands/owner-shell/`
- `tests/stands/owner-shell.py`
- `tests/test_owner_shell_stand.py`

## Out of Scope

- The one-place duty check in the audit: `shared-duty-check`.
- Secrets in error texts: `secret-error-text`.
- Commands the agent runs itself through its own shell tool: the agent sees their errors and reruns; only what the owner pastes is covered.
- A lint of the code blocks of `skills/` and `README.md`: zsh `-n` checks syntax only and cannot see `NOMATCH`, which fails at run time.

## Depends On

none

## Source

The owner, 2026-12-19, answering "Turn the three remaining proposals into changes through /spec-plan?" (translated from Russian): "Yes, do it".
