## Live Scenario

1. `/usr/bin/python3 tests/stands/integration-reuse.py` runs the real `python3 -m solo_sdd check --point checks` in a temporary project with a temporary home and an owner integration through the scenarios An edited owner script, A linked owner folder and The tool is installed; it prints a line per check and `<n> of <n> checks passed`.

## Needs

none

## Fallback

none needed.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- analyze: subfolders and file names in the key were not stated → both count, with the executable bits — an edited helper or a rename changes what runs.
- analyze: a FIFO, a link loop, broken names had no rule or test → an entry that is not a file, a folder or a link gives no reuse and is never waited on, a loop inside the folder and a name that is not UTF-8 are hashed and reused; hostile rows in task 1.1 — five tasks is the limit of a bug fix, so no separate task.
- analyze: invariants had no property test → a Hypothesis test in task 1.1 with its mutations.
- analyze: a script linked from outside the folder stayed stale → a link that leads out gives no reuse; rejected: hashing the target, which would follow links out of the folder.
- analyze: the digest of a folder that cannot be hashed → `null`, matching nothing; the digest is taken before the run, so a cache the command writes into its folder gives one repeated run, and a file it changes on every run (a log) means no reuse.
- analyze: a PASS was reused after the `requires` program was removed → whether it is on `PATH` is in the key; rejected: Out of Scope, since it is the same cause, a result about the machine stored as one about the tree.
- analyze: `integration-points` Ship point said a recorded tree is reused without a condition → MODIFIED to name the Record reuse rule.
- analyze: "enabled" and "chosen" integrations named one thing → "chosen", as the key is built.
- review: a link through an outside link back into the folder was reused → a link is judged by its target text, each link on the way inside being an entry of its own; `..` after a name gives no reuse, since behind a link it is not the parent the text names; rejected: `realpath` per link, which hides the hops and recurses on a long chain.
- The limit of 1,000 counts folders and links too, so the walk is bounded; 20 MB is 20 MiB, as the 1 MB of the output limit.
