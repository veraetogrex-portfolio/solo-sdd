## Why

Reproduction (2026-12-23 to 2026-12-26, Claude Code sessions in `ref`, `kurs` and `mylnitsa`, 17 refusals in 9 sessions): the agent follows item 1 of section 0 of the global rules and runs `git -C <project> worktree add "${TMPDIR:-/tmp}/wt-<name>"`, or keeps the path in a variable (`W="${TMPDIR:-/tmp}/plan-75" && git worktree add -q -b plan/75 "$W" origin/main`). Expected: the copy is made. Got: `guard` refuses with "not a plain git worktree add" or "the path $W holds an expansion", and the agent spends a round on a second form.

The cause: `global/AGENTS.md:7` prescribes `git -C <project> worktree add …`, a form the requirement Worktree add by shell words of `command-guards` refuses by design (`global/work_hooks.py:2877`, `wt_plain_problem`), and no rule says that the path must stand in the command itself. Checked on 49cd3343: `cd <project> && git worktree add -b x ${TMPDIR:-/tmp}/wt-x origin/main` passes, the `git -C` and `"$W"` forms are refused.

## What Changes

- `global/AGENTS.md` item 1 of section 0: the experiment copy of a named project is made by one line, `cd <project> && git worktree add -b <branch> "${TMPDIR:-/tmp}/wt-<name>" <commit>`, never with `git -C`.
- `global/AGENTS.md` section 9: the worktree path is written out in the `git worktree add` command itself, never through a variable the agent sets.
- A test that every `git worktree add` example of `global/AGENTS.md` passes `guard`, so the rule text and the hook cannot drift apart again, a stand that runs the rule's commands through the deployed hook, and `tests/affected.json` that runs the test on an edit of the rules.

## Capabilities

### New Capabilities

### Modified Capabilities

- `project-repo`: the experiment copy requirement names the form the guard lets through; a new requirement keeps the worktree path in the command.

## Impact

- `global/AGENTS.md`
- `tests/test_work_hooks.py`
- `tests/affected.json`
- `tests/stands/worktree-rule-forms.py`
- `solo-sdd/specs/project-repo/spec.md`

## Out of Scope

- Letting `git -C` through the worktree guard: the refusal is a decision pinned by the scenario A clustered option or git -C.
- The `<D>` placeholders of `skills/spec-dispatch/SKILL.md:53-55`: they stand for a literal temporary folder and already pass.
- Other hook refusals of the same week (process guard, secret guard): separate changes (`fix-launchctl-state-read` among them).
- The edits of sections 2 and 8 of `global/AGENTS.md`: `rules-asked-deliverable`.

## Depends On

none

## Source

The owner on 2026-12-28, after the weekly review listed "the worktree add hook and the rules require different forms" (translated from Russian): "so write the changes, or write the order of actions"
