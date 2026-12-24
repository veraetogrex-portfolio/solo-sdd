## Live Scenario

1. `/usr/bin/python3 tests/stands/review-folder-rules.py`: the real `solo-sdd review-rules` in real repositories. Its new steps build both reproductions of the proposal (a base branch made at the change's own commit, with `origin/HEAD` and in a linked worktree without a remote; `core.bare` set over a main checkout): each prints `review rules: delivery.base changed by this change` and exits 1, and `tests are optional` is never printed; a team that sets `delivery.base: dev` only on `dev`, with the main checkout on `dev`, still gets its rules in a linked worktree. The last line is `<n> of <n> checks passed`. On the code of `d9470ff` the new refusal steps fail.

2. `grep -c 'origin/HEAD' docs/cli.md` prints at least `1`, in the `review-rules` row, which also says to keep `delivery.base` on the default branch or to review in a linked worktree while the main checkout is on the integration branch.

## Needs

none

## Fallback

none needed

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- The confirming source is the tip of `origin/HEAD`, not the merge base with it: after a squash promotion the merge base stays old and would refuse a team for good.
- A source without the file or key counts as an empty value for an indexed config, else a project with no config on its default branch keeps the hole; for an unindexed one only a file at the tip is compared, since projects may keep the config ignored.
- A pushed base branch is no confirmation: an agent can push a branch as easily as it makes a local one.
- A project that sets `delivery.base` only on its integration branch and reviews in the only checkout is refused, and the reviewer falls back to the root `REVIEW.md` at the base: a wrong refusal is safer than rules the change wrote; `docs/cli.md` says how to avoid it.
- analyze: one checkout with no `origin/HEAD` -> the change's own `delivery.base` still counts, so there a change can still choose its own base: no second copy exists, and a refusal would stop every review in such a project; rejected: refusing it.
- analyze: a missing file at the tip for an unindexed config -> its own requirement, where only an existing file is compared; rejected: one sentence in the first requirement, which read as a refusal of every project that ignores the config.
- analyze: a config at the tip that is not UTF-8 -> refused like a local one; rejected: replacing the bytes, which could hide a broken file.
- analyze: one source agrees and the other cannot be read -> refused, since a broken config is a defect to fix, not a missing one; rejected: stopping at the first source that agrees, whose answer would depend on the reading order.
- Review, dropped: a linked worktree of a separate git folder that is itself named `.git` is refused for a tracked `delivery.base`: git names its parent folder as the main checkout, and nothing tells the two apart; `docs/cli.md` now says "not named `.git`".
- Review, dropped: a tracked config in other letter case or behind a linked folder counts as unindexed: it gives no more than ignoring the config, which is Out of Scope.
- Review, dropped: a config that is not UTF-8 at the merge base refuses too: one reader for every ref, the same answer as for a local file.
- Review, Pre-existing, for a separate change: a linked worktree that empties `delivery.base` set only on the integration branch is judged against `origin/HEAD`; and a confirmed base name with no `origin/<name>` can be a local branch the change makes.
- The table rows that the stand repeats stay: they are the bug's own scenarios and task 1.1 names a row for each.
