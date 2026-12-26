## Live Scenario

1. `/usr/bin/python3 tests/stands/blocked-paths.py`: the real `python3 -m solo_sdd init --yes` and `new add-x` with a temporary home in temporary git repositories, one per scenario; each check line has the exit code, the first output line and the files that appeared; the last line is `<n> of <n> checks passed`, exit 0. On 866ff28 the first scenarios give the halfway tree, the unread `AGENTS.md` and the traceback.

## Needs

none

## Fallback

none needed.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- analyze: `AGENTS.md -> CLAUDE.md`, both missing, against "Project rules block" (`CLAUDE.md` with `@AGENTS.md` when the project has none) → the requirement says the file with the block counts as the project's `CLAUDE.md` — the other reading would overwrite the block; no MODIFIED of `rules-scope`, since the texts agree.
- analyze: the refusal and the repeat had only example rows → one Hypothesis test of `init --yes` in task 1.1.
- analyze: `solo-sdd/specs` was not named in "A file in place of a folder" → added; the line of the cause in `new` corrected to 288.
- analyze: `AGENTS.md` leads to a missing path `init` creates itself (`docs`, `solo-sdd/config`) → refused before the first write, `CLAUDE.md` excepted — the block would land in the settings, or the run would stop halfway.
- analyze: `solo-sdd/changes` as a link to a missing folder in `init` → stays as it is, exit 0, as today; `new` creates its target.
- An `AGENTS.md` that is there and cannot be read (a folder, a link to one, not UTF-8) is still named after the tree is laid out, as on 866ff28 → left as is, the property test skips it — none of the three states of the proposal.
- Review round 1: a `solo-sdd/specs`, `solo-sdd/changes` or `docs` link to a missing file `init` writes ended in a tree the next `init` refuses → requirement "A link to a path init lays out", one check for every such link; the same check refuses `.gitignore -> docs`, which stopped halfway.
- Review round 1: a folder link through a file (`f/`) or in a loop passed → `folder_refusal` reads the error of the system, not only `exists`.
- Review Nit: the test that removes the folder check stays: it is the mutation proof task 1.1 asks for, in the form of `test_init_that_asks_nothing_fails_the_property`.
- Review Nit: `integrations enable` and `doctor` also read an `AGENTS.md` link to a new file as absent → kept, one reader for all; both say that the file has no block.
- Review round 2: `solo-sdd/specs -> ../CLAUDE.md/x` passed the first `init` and failed the second → a folder link of the layout follows the rules of a write through it, so one through a missing folder or outside is refused before the first write, also for `solo-sdd/specs` and `solo-sdd/changes`, which 866ff28 left alone; `new` could write nothing through such a link.
- Review round 2: `CLAUDE.md -> docs` was accepted → refused; under `rules.scope: global` an `AGENTS.md` link to a file of the layout stays, since `init` does not write it.
- Review Nit: two paths are compared without case on every file system → kept: on a case-sensitive disk a link that differs from a path of the layout only by case is refused, which loses nothing.
- Pre-existing, left: `.gitignore` and `solo-sdd/config` linked to each other, and a linked `solo-sdd/config` or `solo-sdd/rules-block`, are named after the tree is laid out.
- Review round 3: the text also demanded a refusal of a `solo-sdd/specs` link to an existing folder outside → the text is limited to a link that leads to no existing folder; a finished project whose specs lie in a linked folder keeps working, and a write through such a link is refused as before.
