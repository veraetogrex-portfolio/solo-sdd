## Live Scenario

1. `/usr/bin/python3 tests/stands/link-through-missing.py` makes a temporary project per scenario, runs the real `python3 -m solo_sdd init --yes` with the links of each of the six scenarios of the delta (`.gitignore` or `docs` as the link), for the first one `ignore --write` too, and prints a line per check and `<n> of <n> checks passed`.

## Needs

none

## Fallback

none needed.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- analyze: "every writer" took in `archive`, which refuses every link by its own rule → the requirement is about the function of "Project files stay in the project" and stands in `project-setup`, not `settings` — one rule in one capability.
- analyze: a dangling link inside a target (`c -> a/x`, `a -> nowhere`) was undecided → refused, with a scenario; before, the write created the folder `nowhere`. A chain that lacks only its last part is written through. Rejected: creating the missing folders, because the system itself does not write such a path.
- analyze: the refusal names the link's own text (`a/../b`), as a loop does, not the resolved path, which is the wrong one here.
- analyze: `.gitignore -> new/` was undecided, and the write made a file `new` the link cannot reach → refused; `docs -> area/` is written through, its last part becomes a folder.
- analyze: `new demo` with `solo-sdd/changes` a link to a missing folder → out of scope, the requirement is about the write of a file — `new` creates that folder by its own `mkdir`, which fails today too.
- analyze: a link both outside and through a missing part → the message of "Project files stay in the project"; a folder that cannot be searched (EACCES) stays the system's error.
- analyze: the scenarios use `.gitignore`, which `init` and `ignore --write` do write through a link to a new file; `AGENTS.md` as such a link stops at the read.
