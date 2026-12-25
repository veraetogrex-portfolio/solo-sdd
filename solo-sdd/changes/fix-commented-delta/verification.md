## Live Scenario

1. `python3 tests/stands/commented-delta.py` in a temporary project of its own, through the `solo-sdd` command: the change of the reproduction gives exit 1 in `solo-sdd validate` and `solo-sdd archive`; without the comment signs both exit 0 and `solo-sdd list --specs` counts one requirement more; a delta that modifies a requirement in a comment of the main spec gives exit 1 in both and changes no file.
2. `python3 -m solo_sdd validate --all` in this repository gives `0 errors`.

## Needs

none

## Fallback

none

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- analyze: `archive` read a main spec with its comments, so a delta could modify a requirement inside a comment and lose the closing sign → `archive` uses the same reader, keeps the comments and refuses a requirement they would hide; blanking the main spec on archive was rejected, it would delete the owner's comments.
- analyze: whose is a comment between two requirements → the requirement above it, so MODIFIED or REMOVED of that one takes the comment along — the block always ran to the next header; keeping such comments apart was rejected as a second notion of a block.
- analyze: what the refusal for a hidden requirement covers → the counted requirements of the written spec differ from the old ones with the delta applied — it catches a hidden and an uncovered requirement, and a commented or fenced example stays allowed.
- review round 1, Important: a comment from one requirement into the next header line was torn when either was removed → every delta to such a main spec is refused, naming the header; moving the cut was rejected, the comment belongs to both.
- review round 1, Nit: a rename with a comment inside the name got a misleading refusal → its own message.
- review round 1, Pre-existing 1: a fence right after `-->` was read by one half of the reader only → fixed here, the requirement asks for one reading. Pre-existing 2 is refused by the Important fix. Pre-existing 3 (an unclosed fence in a delta hides a following `##` section) and 4 (the comment pattern is slow on thousands of backticks in a row) stay: the behaviour is that of the base.
- review round 2, Important: a comment opened on the `## Requirements` line and closed under it was refused → it stays one part with the header and is kept; Nit: rows for a comment crossing from the purpose, the section header, the preamble and into the next `##` section.
- analyze (repeat): squeezed blank lines inside a comment and a comment on a renamed header line were lost → both kept, a scenario and a task for each.
