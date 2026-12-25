## Live Scenario

The stand `python3 tests/stands/init-refusals.py` runs both steps through the command in temporary folders it removes itself, first on the files of the base commit 6fbc3bd to show the defect, then on this tree.

1. In a temporary repository with a branch `change/a` and an open change `a`: `solo-sdd init --yes --set delivery.branch-prefix=feat/` exits 1 with the text of `config set`, and `git status --short` is as before; the same for `--set git.ignore=notes/` with `solo-sdd/specs/notes/`, for `--set delivery.plan-prefix=change/`, and for all three with `--reconfigure` and an existing `solo-sdd/config`.
2. In a copy of the demo project whose `solo-sdd/config` does not set `delivery.mode` and whose `AGENTS.md` has the pre-English Delivery heading and mode item with `pr`: `solo-sdd config get delivery.mode` prints `local` on stdout and the migration line on stderr; after `solo-sdd migrate-agents --write` it prints `pr` and no such line.

## Needs

none

## Fallback

none

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- step 4a: the code moved by #194 and #198 → the line references, `Impact`, tasks and the `config unset` and settings screen paths follow the present code — the two defects still reproduce at 6fbc3bd.
- analyze: `init --set` with an existing config and no `--reconfigure` → stays "kept, the flags are not applied", exit 0 (requirement Repeat and reconfigure) — nothing is written, so there is nothing to refuse; the scenario of the hidden folder now names `--reconfigure`.
- analyze: a refused answer on a terminal → refused after the questions, exit 1, nothing written — the refusal depends on the final pair of prefixes, not on one answer.
- analyze: one value at a time or the final pair of prefixes → the resulting settings together, with a scenario of the swap — `init` writes all values in one file; the option to refuse a value `config set` alone would refuse was rejected, it would forbid a valid swap.
- analyze: `solo-sdd/changes` that cannot be listed gave a traceback of `config set` → a refusal with the reason in the shared function, which `init` now asks too.
- analyze: `--reconfigure --set git.ignore=notes/` over a config that already holds that value → refused like `config set` does, before any file; a `git.ignore` no flag or answer names (`--yes --reconfigure --set dispatch.limit=3`) is not judged here, as `config set dispatch.limit 3` does not judge it; `ignore --write` still names it at the end (Pre-existing of the review, its words "nothing written" speak of `.gitignore`).
- the property test found that `init --reconfigure --set git.ignore=` dropped the empty value and then judged the old one → fixed in this change, with its scenario — without it `init` refuses a value `config set` takes.
- review round 1, Important: a hiding `git.ignore` typed again or kept with Enter in `init --reconfigure` was refused only after the files were created → every answer for `git.ignore` is judged.
- review round 1, Nit: the property's mutant knows its caller by the code of `init.run` → kept: `config set` and `init` ask one function, and only one of them may lose it; a moved call fails the test loudly.
- the migration line is printed by every `solo-sdd config` command, not only `get` and `list` → one place in `run` next to the other notes of `AGENTS.md`.
