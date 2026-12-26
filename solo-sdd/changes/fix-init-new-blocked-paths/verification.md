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
