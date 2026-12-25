## Live Scenario

1. `/usr/bin/python3 tests/stands/review-folder-rules.py`: the laid-out `solo-sdd` command in temporary repositories. Its steps 1-8 pass as before; step 9 runs the four cases of the proposal: the own base in the only checkout is refused, the ignored one is printed under `base not confirmed: only this checkout names delivery.base x`, the local `dev` beside a remote without it is refused with `origin has no dev`, and the emptied base of a worktree is refused. The last line is `<n> of <n> checks passed`.
2. In this repository's worktree of the change `python3 -m solo_sdd review-rules` prints `review rules: none` and exits 0.

## Needs

none

## Fallback

none

## Result

2026-12-25. Step 1: `/usr/bin/python3 tests/stands/review-folder-rules.py` printed `15 of 15 checks passed`, step 9 with the four cases among them; on `b0c140a` all four gave exit 0 with the wrong rules. Step 2: `review rules: none`, exit 0.

Fourteen broken variants of `solo_sdd/review_rules.py`, one rule removed or bent in each: every one fails a row of the review rules tests.

Whole suite on 38030b3: 43 files, 0 failed; after it only two test rows, the documents and this file changed. Lint without output. Independent acceptance: 3 rounds, 5 Important closed, the last round 0.

Suite: 860.1 (fix-guard-text-not-plain) -> 985.7

## Not Verified

- A real report of step 7a, or a status `REVIEW` field, that holds a `base not confirmed:` line: it takes a paid model run; a test checks the sentence of the skill.

## Decisions Without Owner

- A base nothing can confirm is named, not refused: a project that keeps its config out of git and works on `dev` has no second copy, and a refusal would stop every review there.
- The local default branch is `main`, then `master`; `init.defaultBranch` is not asked: a worktree can set it for the whole repository.
- analyze: one outside run on the main model with every pass instead of three attackers and a judge → its findings all count as kept: 1 CRITICAL and 11 HIGH, fixed in the artifacts or named in Out of Scope.
- analyze: a fork whose `dev` lives in `upstream`, or a local `dev` never pushed, is refused → kept: the way out is one push or fetch into `origin`, named in `docs/cli.md`, and step 7a goes on with the root rules.
- analyze: an ignored config that names the default branch, or is empty, gets no line → kept: the rules are then the default branch's, not the change's, and a line on every review of every such project would be read by nobody.
- analyze: `SKILL.md` of `spec-next` does not name the line → it does not name its sibling `skipped:` either and stands 5 bytes below its size limit; the duty is in `acceptance.md`, which step 7a reads each time.
- review: the first round found 3 Important: a branch name in another case, a base left by an uncommitted edit or in two commits, a false `origin has no` → fixed; the rule of the commits on the way asks now for a foreign value in the change's own history, not for the step that left it.
- review: a feature cut from a `dev` that was retired by a squash merge is refused until it is rebased → kept: its history holds a base the default branch never had.
- review: the second round found 2 Important: a base left after a release and a back-merge, a false refusal in a shallow clone → fixed: a commit that replaces a foreign value counts too, a commit at the shallow edge does not.
- review: a change of `main` that merges a release branch with its own `delivery.base` is refused → kept: its history sets a base that is not in effect; the reviewer gets the root rules, `docs/cli.md` says so.
- A change that set another base and took it back is refused too: the refusal costs one fallback of step 7a, a pass would need to tell the two apart.
- review: three rare false refusals after `main` changed its base while the change was open (a child of a squash-merged parent, an early cherry-pick of that commit, conflict markers committed in the sync) → kept: a rebase or a squash of the change clears them, `docs/cli.md` names the rebase.
