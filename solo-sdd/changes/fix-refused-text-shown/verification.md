## Live Scenario

1. `/usr/bin/python3 tests/stands/refused-text.py` lays the repository out with `sync.py push` into a temporary home, runs the real `python3 -m solo_sdd`, the laid-out `sdd-pr.py` and the `context` command of the laid-out `work_hooks.py` on temporary projects with the inputs of the scenarios, opens `solo-sdd settings` on a pseudo-terminal on a project with a NUL in `AGENTS.md`, and prints a line per check and `<n> of <n> checks passed`; the check of 5,000 digits runs on a Python 3.11 or later when `PATH` has one and is named as skipped otherwise.

## Needs

none

## Fallback

none needed.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- analyze: the live scenario ran the repository copies of `global/` -> the stand lays them out into a temporary home with `sync.py push` and runs those; the owner's folders are not touched.
- analyze: the number rule named only `dispatch.limit` -> it covers the kinds `int` and `ints` (`ui.widths`) and is a requirement of its own.
- analyze: the settings screen had no live step -> the stand opens it on a pseudo-terminal.
- analyze: the context scenario could pass before the fix -> it names a session started after the refusal was logged, with a short `AGENTS.md`.
- analyze: the MODIFIED text dropped "so the parsed value is the value of the file" -> restored.
- analyze: leading zeros were undecided -> not counted, as `timeout` and `output` of an integration read them: `0000000003` stays 3.
- analyze: the escape form -> `shown()` as it is (`\x..` below 256, `\u....` above), applied once; the quotes around a value stay single quotes. A code point above U+FFFF keeps its five hex digits, as on the settings screen: not changed here.
- analyze (judge's note): an allowed name of 40,000 letters with no folder still pushed the project text out of the context -> included, one place in the integration reader block, since the finding is the same.
- analyze: a long name with no folder is printed in five more places -> the requirement is narrowed to the session context, the one place where the length does harm; the rest is in Out of Scope.
- analyze: "an `AGENTS.md` that is not UTF-8" read as every command -> narrowed to `migrate-agents`, the reproduced one; `sdd-eval.py` is in Out of Scope.
- analyze: a refused line of `solo-sdd/project.md` goes through the same function -> named in the requirement.
- analyze: a hook's log line holds the message as Python's `repr`, so its escapes have a doubled backslash there and in the session context -> kept: nothing raw reaches the terminal, and the log format is not this change's.
- review: `init` names a refused `agents` value, `sdd-pr.py` a checklist without its second key or its file, the settings screen a refused checklist name -> all three go through the same function; the first ended with a traceback on a byte that is not UTF-8.
- review, Nit: the type texts of `config describe` do not name the limit of 9 digits -> dropped: the refusal and `docs/settings.md` name it, and the texts belong to other requirements.
- review: a `delivery.base` that names no branch is refused by `sdd-worktree.py setup` and `solo-sdd review-rules`, not by the settings check -> counts as a refused value, both through the same function.
- review, not this change: an accepted value with a NUL in it (`delivery.base`, a checklist file) ends `review-rules` and `sdd-pr.py` with `embedded null byte`; a `git.ignore` item with a long run of `*` makes `config` hang; a `solo-sdd/config` that is not UTF-8 is refused without its name. All three are on main too.
