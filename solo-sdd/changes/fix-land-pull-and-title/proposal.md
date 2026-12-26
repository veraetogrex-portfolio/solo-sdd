# Proposal

## Why

Three faults of `global/sdd_pr.py`, on 38d53aac (2026-12-27):

1. After the merge `land` pulls the main folder; an untracked file there with the very bytes the merge brings stops it with code 7 ("untracked working tree files would be overwritten"). It happened on 2026-12-25 with `solo-sdd/config` after PR 192. The cause: `global/sdd_pr.py:1499` runs `git merge --ff-only`, which refuses every untracked file git does not ignore, equal or not (an ignored one it overwrites silently).
2. The commit of a merged PR gets the subject of the branch's last own commit, not the PR title: PR 195 went into main as "tests: the step 7a test names the agent it lays out for", PRs 193 and 198 likewise, since a CI fix was the last commit. The cause: `global/sdd_pr.py:1481`. A title that already ends with its number gets it twice: "… (#228) (#228)" (`global/sdd_pr.py:1357`).
3. `sdd-pr.py promote` prints a refused branch name raw, an ESC included (`global/sdd_pr.py:1572`), past the shared `refused()`.

## What Changes

- `land` pulls over an untracked file whose bytes and mode equal the incoming ones; any other stops it with code 7, an ignored one too.
- `land` names the commit by the PR title; the number is added once.
- `promote` shows a refused name short and escaped, as every other refused value.

## Capabilities

### New Capabilities

### Modified Capabilities
- `pr-tool`: ADDED An identical untracked file in the pull, Refused promotion name; MODIFIED Land after green, PR merge commit title.

## Impact

`global/sdd_pr.py`, `tests/test_sdd_pr.py`, `tests/stands/land-pull.py`, `tests/stands/ship-land.py`

## Out of Scope

- `land-local`: its commit title and its own check of untracked files stay.
- Pulling over a file that differs: the owner decides.
- `open` and `ship`: an open PR keeps the title it has.
- The other leftovers of this plan: fix-owner-gate-config-link, fix-transfer-merged-settings, fix-init-late-refusals, fix-ignore-class-names, fix-archive-gate-launched-review, fix-heredoc-marker-time, fix-planner-closed-on-remote, fix-step-file-references.

## Depends On

none

## Source

The user on 2026-12-27, asked whether to release 0.4.2, chose the button "leftovers first" (translated from Russian). The leftover as the report listed it (translated): "--after-merge stops on an identical untracked file; the land title; sdd-pr.py promote prints a branch name without escaping control characters"
