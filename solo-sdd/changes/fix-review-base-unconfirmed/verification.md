## Live Scenario

1. `/usr/bin/python3 tests/stands/review-folder-rules.py`: the laid-out `solo-sdd` command in temporary repositories. Its steps 1-8 pass as before; step 9 runs the four cases of the proposal: the own base in the only checkout is refused, the ignored one is printed under `base not confirmed: only this checkout names delivery.base x`, the local `dev` beside a remote without it is refused with `origin has no dev`, and the emptied base of a worktree is refused. The last line is `<n> of <n> checks passed`.
2. In this repository's worktree of the change `python3 -m solo_sdd review-rules` prints `review rules: none` and exits 0.

## Needs

none

## Fallback

none

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- A base nothing can confirm is named, not refused: a project that keeps its config out of git and works on `dev` has no second copy, and a refusal would stop every review there.
- The local default branch is `main`, then `master`; `init.defaultBranch` is not asked: a worktree can set it for the whole repository.
- A change that set another base and took it back is refused too: the refusal costs one fallback of step 7a, a pass would need to tell the two apart.
