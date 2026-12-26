## Live Scenario

1. `/usr/bin/python3 tests/stands/layout-modes.py` runs the real `sync.py` and `python3 -m solo_sdd` with a temporary home through the scenarios, never the real one, and prints a line per check and `<n> of <n> checks passed`; as root the checks of the closed folder are named as skipped, are not counted as passed and the exit code is 1.

## Needs

none

## Fallback

none needed.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- analyze: purge deletes the state file by the main spec, the delta keeps it -> Purge keeps what solo-sdd did not write is MODIFIED too: nothing is deleted while a copy is unreachable - the record is the only trace of that copy.
- analyze: no reproduction in Why -> all three bugs were run on a temporary home and the results written there.
- analyze: two places create a backup, two decide that a copy is gone -> one function each in `solo_sdd/layout.py`.
- analyze: a link to a missing file, gone or not -> not gone: the link is there and `retire` already keeps it; rejected: gone, as `remove_copies` took it, because the link would stay with nothing naming it.
- analyze: the mode under a strict umask -> exactly the bits of the original; rejected: the bits cut by the umask, a restored file would lose them.
- analyze: a copy that is read but cannot be deleted does not stop purge -> as before, the scenario An entry that cannot be deleted asks for it.
- analyze: a folder replaced by a file -> gone: the system says the path cannot exist.
- analyze: a copy that is not UTF-8 -> reached and edited: exit 1 as before, purge goes on.
- analyze: `uninstall` dropped the record of a retired copy -> it goes through `remove_copies` like any recorded one.
- apply: the wrapper imports only from its folder -> the copy in a wheel keeps its own package two folders above (the existing `test_wheel` runs it); the premise "a remainder of an older place" was wrong and is corrected in Why.
- review: an edited retired copy under `templates/` is named `kept` and then goes with the data folder on `--purge` -> dropped: every edited template does so on the base too.
- analyze: modes of the backup folders -> Out of Scope, contents stay closed.
