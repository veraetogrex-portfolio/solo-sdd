## Live Scenario

1. `/usr/bin/python3 tests/stands/writes-through-links.py`: in temporary repositories with links to a file outside, `archive`, `init`, `integrations enable` and `ignore --write` leave the outside file byte for byte the same; on the pinned base 430a8ad the same stand shows it changed. The last line is `<n> of <n> checks passed`.

## Needs

none

## Fallback

none

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- An `AGENTS.md` linked to a rules file outside the project is refused too: nothing tells the owner's link from a planted one, and the message names the link; `rules.scope: global` serves such an owner.
- analyze: "a folder on its path" of `archive` could be read as `/tmp` itself → only the folders between the project root and the file — a project under a linked folder works as before.
- analyze: task 1.2 left out `solo_sdd/integration_run.py`, the exit code of `check` was open, no function was named → `settings.write_file` with `settings.link_out`, `check` exits 1 before it runs an integration — one place holds the duty.
- analyze: `config set` and the settings screen write through a linked `solo-sdd/` → added to the requirement and to `solo_sdd/settings.py`.
- analyze: no property test for the invariant → a Hypothesis test in task 1.1.
- analyze: the outcome of a link loop, the linked change and archive folders and the rollback's fixed name were open → scenarios.
- A link into `.git` is refused too, though it lies in the project: `.gitignore` linked to `.git/config` would put lines the repository picks into the git configuration, which can name commands git runs.
- A linked file the command does not write (an owner's `CLAUDE.md`, a rules block already current) is no reason to refuse; `init` checks `.gitignore` always, since git reads no linked one.
- `solo-sdd/config` as a link stays refused wherever it leads, as before this change.
- analyze (repeat): the exit code on the settings screen, `.GIT` on a disk that ignores case, folders `init` creates, and "would write it" in the scenarios → added to the requirement and the scenarios.
- `archive` opens its new file itself (a random name, exclusive creation) instead of through `write_file`: every link on its path is refused, and a write-protected main spec is replaced as before.
- Review round 1: a broken or looped `solo-sdd/rules-block` or a looped `solo-sdd/config` was named as a read error after `init` had written files → the link is named before the first write, and the other commands name it with its target too.
- A broken link at `solo-sdd/changes/archive/<date>-<id>` is refused by `archive` with the other links (review, Nit).
- Review round 2: `init --reconfigure` and the settings screen gave a looped `solo-sdd/config` as a read error → `settings.read_error`, one function every writer's failed read passes.
- Review round 2, two Nits dropped: after a failed read of one of `AGENTS.md`, `rules-block` or `config`, a refusal may name the link of another first; both faults end in exit 1 and the second is named once the first is gone.
