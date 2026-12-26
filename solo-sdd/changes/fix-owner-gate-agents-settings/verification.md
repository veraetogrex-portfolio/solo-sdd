## Live Scenario

1. `/usr/bin/python3 tests/stands/owner-gate-items.py` runs the real `land-local` with real git in temporary repositories, once with the scripts of the pinned base 9240856 and once with this tree's: on the base the new "Prepare:" command is merged, on this tree it gives code 8 naming `worktree.prepare`, and a branch that adds only a lesson is merged; it prints a line per check and `<n> of <n> checks passed`.

## Needs

none

## Fallback

none needed.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

<!-- Filled during apply: choices made without asking, and new changes created for out-of-scope work. -->
- The gate asks the owner for any difference of a setting in `AGENTS.md`, since `solo-sdd/config` already asks for the same keys; the cost is one question for a change that edits such an item.
- analyze (3 `Attack:` and `Judge:`, 2026-12-26; 16 findings, kept 9): the clause on another spelling of `AGENTS.md`, the widened transfer and the path below a protected name had no task -> named in 1.1 and 1.2, with a scenario for a main file that holds only "Prepare:".
- analyze: a main `AGENTS.md` that is not UTF-8 skipped the comparison while the settings reader still takes its items -> it is compared with its broken bytes replaced, as the reader reads it; rejected: the skip, since one bad byte in a lesson would open the gate for every later "Prepare:".
- analyze: an absent main `AGENTS.md` was not decided -> it gives no settings, so a PR that adds one with items asks; an unopenable one is the same, since the reader takes nothing from it either.
- analyze: the text of Owner check right before the transfer named only the "Owner only:" item -> the settings of `AGENTS.md`, with a scenario for a merged PR, where it is the only check.
- analyze: no property test for "any spelling" of a path below -> added to 1.1 with its mutation.
- analyze: "code 8 or 1" for the hostile rows -> code 8, the "Prepare:" item is always read.
- analyze: whether `checklist.<name>.paths` follows the path below -> it does, one function and one rule, as for the folders above.
- analyze (repeat `Analyze:`, 2026-12-26): the scenario of an unreadable main file contradicted the settings check and the main requirement Owner-only paths gate -> both reworded, the gate requirement MODIFIED; `tests/stands/owner-paths.py` expected the old result of a widened "Paths:" -> in task 1.3.
- analyze: a branch cut before the main folder's item changed asks the owner when it edits `AGENTS.md` at all -> kept, "Owner only:" behaves so today and refreshing the branch from main ends it.
- Review, round 1, Important: `land-local` read a head `AGENTS.md` that is a link as the link's text, so a link to a file with "Prepare:" was merged -> a head `AGENTS.md` that is not a regular file is a hit; for GitHub its mode is read from the tree, since the contents answer does not tell a link. A scenario is added.
- Review, round 1, Important: no check was left of the merge `land-local` undoes with code 8 -> a test of the scenario A settings file main tracks.
- Review, round 1, Nit: a branch only behind a changed main item asks the owner when it edits `AGENTS.md` -> kept, the same decision as above.
- Review, round 1, Nit: two rows of the docs -> fixed.
- Review, Pre-existing, for the next batch: a main `AGENTS.md` that is a link and a change that edits its target; a merge of texts that gives a setting neither side gives (the item under a heading main renames to `## Working copy`), which a comparison of the settings before and after the merge would close; `agents.md` added where the main file is absent or gives no setting, and a path below it.
- Review, round 2, Nit 3: the scenario says a link is a hit whatever its target holds, `skills/spec-dispatch/merge.md` names the new hit, the test of an unread file kind asserts its cause -> fixed.
