## Live Scenario

1. `/usr/bin/python3 tests/stands/config-broken-values.py`: in temporary git projects the real `python3 -m solo_sdd`, its settings screen on a pseudo-terminal, `global/sdd_pr.py` and the `stop` command of `global/work_hooks.py` read each config of the scenarios; the stand prints one line per check with the exit code and the first output line, and ends with `<n> of <n> checks passed`, exit 0. The commit 866ff28 in place of the tree gives the traceback, the timeout and the bare codec line.
2. `solo-sdd config list` in this repository prints the same lines as the code of 866ff28 does there.

## Needs

none

## Fallback

none needed.

## Result

2026-12-26, macOS, /usr/bin/python3 3.9.

- Step 1: `/usr/bin/python3 tests/stands/config-broken-values.py`: 29 of 29 checks passed, exit 0. The same stand on the code of 866ff28: 5 of 29, with the traceback of `review-rules` and of the checklist gate, the timeouts of 30 s and the bare codec line.
- Step 2: `config list` in this repository: the same 60 lines from this code and from the code of 866ff28.
- `tests/stands/refused-text.py`: 17 of 17; `tests/stands/settings-tui.py`: all rows passed; `tests/stands/settings-edges.py`: 4 of 4.
- `/usr/bin/python3 tests/run.py --jobs 3 --tier slow`: exit 0, on a computer shared with three more orchestrators.
- Independent acceptance: two rounds, the first with 2 Important (both in tests, reworked), the second with none.

Suite: 480.5 (review-changed-test-assertions) -> PENDING

## Not Verified

nothing

## Decisions Without Owner

- analyze: the main spec prints a `delivery.base` with ESC, the delta refuses it → MODIFIED "Escaped setting output", its scenario takes a `PR title:` item, which is read as written — a branch name with ESC is no name git takes
- analyze: what a hook does with a config that is not UTF-8 → the defaults and a log line — hooks are fail-open
- analyze: `config set` with a line separator had two required messages → the refusal names both reasons
- analyze: the unprintable rule had only example rows → a property test in task 1.1
- analyze: `init --yes` created the missing tree files before it named a config that is not UTF-8 → it refuses before the first write
- analyze: a save of the settings screen did not catch the new error → a scenario and `solo_sdd/settings_ui.py` in Impact
- analyze: one broken input for "not UTF-8", ff fe, kept by the judge, not fixed → the strict decoder decides, there is no logic of our own
- analyze: branch lists and prefixes not named in the requirement, kept by the judge, not fixed → they are branch name keys and share `bad_name`
- `test_two_values_of_one_key_of_init` fed `delivery.base` with ESC, which is now refused before the comparison → the scenario went into the MODIFIED "A refused value is shown short and escaped", the test checks both messages
- the matcher of a `git.ignore` name walks positions in place of a regular expression → `*?` 10 times and `x` against a folder name of 40 letters took 19 s of CPU on 866ff28, one matcher ends both
- the entry of the settings screen takes no ESC from the keyboard (Esc leaves it) → the scenario of the screen takes the value of an `Owner only:` item, which the entry opens with
- analyze: `sdd-worktree.py remove` goes on with a config it cannot read (`worktree-env`) → the requirement names it as the exception
- analyze: `str.isprintable` refuses U+200C, U+200D and U+00A0 in a path too → kept: a character nobody sees in a path of the config is what the requirement is about; the scenario is named "Accented letters"
- review: `check_value` trims a value first, so an unprintable whitespace character at its end is dropped, not refused → kept: the value that is written or used holds none
- review: the save message of the settings screen names the file twice → kept: the prefix is the message of every failed read there
- review: `sdd-pr.py promote` prints a branch argument with an ESC raw in its refusal → not in this change: an argument, not a value of the config, and the code is outside the settings block
- review, on the base too: a POSIX class (`[[:upper:]]GENTS.md`) in `git.ignore` passes the check, though git hides `AGENTS.md` by it → not in this change
