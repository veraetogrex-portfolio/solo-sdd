# How solo-sdd stops

Two words place solo-sdd. The **harness** is what one agent run sees, may touch and how its result is checked: here it is the project's `AGENTS.md` and the global rules (`global/AGENTS.md`), the change artifacts (`proposal.md`, delta specs, `verification.md`, `tasks.md`), the `CLAIM` and `WAITING` markers, the worktree of a dispatched change, the hooks (`global/work_hooks.py`, `global/process-guard.py`) and the check commands from `AGENTS.md`.

The **loop** is what repeats runs until the goal is met: `spec-next` for one change (task, check, review round, live scenario, archive) and `spec-dispatch` for a wave of changes, one orchestrator per change.

The goal of the loop is not "tests green": a change is done when it is accepted by its spec, an agent that did not write it reviewed it, and its live scenario passed (`ALGORITHM.md`, Principles 4, 7 and 10). A run that does not reach the goal stops by rounds or by proof:

| Stop condition | What happens | Where it is enforced |
|---|---|---|
| One run, one change | The next change is not started | `skills/spec-next/SKILL.md`, step 11 |
| Review: at most `process.review-rounds`, default 5 | An open `Important` after the last round: the findings and "reconsider the approach" go to `Not Verified`, no archive; one extra round runs without asking when the last round is the second or later and every open `Important` has all its places in the lines of the last rework, never a second one | `skills/spec-next/acceptance.md`, "Rounds" and "Extra round"; `ALGORITHM.md`, step 5 |
| Reviewer failure | One rerun per round; a second failure in the round: the requirements without a verdict go to `Not Verified`, no archive | `skills/spec-next/acceptance.md`, "A reviewer failure"; `ALGORITHM.md`, step 5 |
| The same edit did not help twice | Stop and find the cause; no third attempt the same way | `global/AGENTS.md`, section 3; `skills/relay/SKILL.md` |
| A running service: the second edit did not help | Stop and analyse; a third edit the same way is forbidden | `skills/debug-profile/SKILL.md`, "Two failures in a row"; `ALGORITHM.md`, step 6 |
| The live scenario failed, no allowed Fallback | No archive, the status is "not done" | `ALGORITHM.md`, step 7; `skills/spec-next/closing.md` |
| Open CRITICAL or HIGH findings of `spec-analyze`, or a dependency from `Depends On` not archived | The change is not ready, `spec-next` takes another; under the dispatcher an unarchived dependency gives `not_ready` | `ALGORITHM.md`, gate G2; `skills/spec-analyze/SKILL.md`; `skills/spec-next/SKILL.md`, step 4a and "Under the dispatcher" |
| The change has another agent's `CLAIM` or a `WAITING` | The change is not taken; the hook refuses edits to it | `ALGORITHM.md`, step 5; `skills/spec-next/SKILL.md`, step 2; `global/AGENTS.md`, section 9; `global/work_hooks.py`, `guard` |
| The dispatcher's worktree misses something | `blocked` with what is missing | `skills/spec-next/SKILL.md`, "Under the dispatcher" |
| The session ends with work left | The `stop` hook returns the agent once while there are uncommitted edits, a ready change not archived, an open unmerged PR, an interface not checked in a browser, a reply in the wrong language or an enabled `checks` integration with no run recorded for the current tree (a project switches the first four off by `hooks.stop.uncommitted`, `hooks.stop.unarchived`, `hooks.stop.open-pr` and `hooks.stop.ui-check` in `solo-sdd/config`); the `guard` hook refuses an `archived` status whose commit, archive or `CLAIM` do not match | `global/work_hooks.py`, `stop` and `guard` |
| Interface Hard Gate FAIL | One fix and one repeat of the check; a FAIL after it stays in the report, the interface is not ready | `skills/ui-check/SKILL.md`, step 8 and "Gate" |
| A codebase map file missing or empty | Its subagent runs once more; then the file is reported as not written | `skills/project-init/SKILL.md`, step 4a |
| A change grows past 10 tasks | It becomes several changes linked through `Depends On` | `ALGORITHM.md`, Principle 2 |
| Orchestrators at once | At most the "Orchestrators:" limit, 2 by default | `global/sdd_dispatch_plan.py` |
| Subagent depth below 2 | The dispatcher launches nobody | `skills/spec-dispatch/SKILL.md`, step 1 |
| An orchestrator status does not match the checks | One return to the orchestrator, a repeat means "not ready"; `not_ready` and `blocked` continue only by the owner's decision | `skills/spec-dispatch/SKILL.md`, step 6 |
| The dispatcher's returns | One return for a conflict (another for a conflict in other files), a red check, CodeQL alerts or a build failure after update, one CI rerun for `infra`, one repeat of `land`; a repeat ends as "not merged" with the reason, a repeated cleanup failure after the merge goes to the owner | `skills/spec-dispatch/merge.md` |
| Main is red after a merge, the main folder is not clean, or the branch touches an owner-only path | No new launches or merges and a question to the owner; "not merged"; the change waits for the owner | `skills/spec-dispatch/merge.md` |
| The CI wait | A failed check that is not a test, no checks at all for `delivery.ci-no-checks` seconds (180; `CI: none` under `delivery.require-ci: off` while the base branch requires no check), a required check that has not started for `delivery.ci-stuck` seconds (300), or the whole wait over `delivery.ci-timeout` seconds (1200) gives `infra` | `global/sdd_pr.py` |
| A paid call, deleting or overwriting data, an action on prod | Stop and ask, naming what happens, how many calls and the amount | `ALGORITHM.md`, Principle 5; `global/AGENTS.md`, section 2; `skills/ship/SKILL.md`, step 2 |
| A secret in the diff | Stop and say so | `skills/ship/SKILL.md`, step 4 |
| An enabled `gate` integration FAILs | Before a commit: no commit, "not done" with the integration named; after the tests: the step is held as by a red test until the fix | `skills/ship/SKILL.md`, step 3; `skills/spec-next/SKILL.md`, step 6; `ALGORITHM.md`, step 8 |
| A project with `openspec/` and no `solo-sdd/` | No change work and no file changed; the next step is `solo-sdd import openspec`, never run by the agent itself | `skills/spec-next/SKILL.md`, step 0; `skills/spec-plan/SKILL.md`, step 0; `skills/spec-analyze/SKILL.md`; `skills/spec-dispatch/preparation.md`; `ALGORITHM.md`, step 5 |
| The outside fact check: two passes | The second `Check:` pass gets only the fixed lines, there is no third; what stays unconfirmed goes under `Not confirmed:` | `global/AGENTS.md`, section 3; `skills/evidence-research/SKILL.md` |
| The dispatcher cannot start: a needed loopback is blocked, or `solo-sdd/config` is broken | Nobody is launched; the report names the error and the fix | `skills/spec-dispatch/SKILL.md`, steps 1 and 2 |
| `solo-sdd config get` fails for a reason other than no command or no tree | The step stops and the report quotes the command's error; no default is used | `skills/spec-plan/SKILL.md`, step 1; `skills/spec-plan/creation.md`; `skills/ui-check/SKILL.md`; `skills/project-init/SKILL.md` |
| The count of light commits of `spec-plan` fails | Planning stops: the report quotes the error, no change is created | `skills/spec-plan/SKILL.md`, step 1a |
| A change is not issued by the plan, or its worktree cannot be made or prepared | Its orchestrator is not launched and the report names the reason; the other changes go on | `skills/spec-dispatch/SKILL.md`, steps 3 and 4 |
| `delivery.mode` `pr`: the main branch changed a planned change folder since the fork | No plan commit until the main branch is pulled | `skills/spec-plan/plan-commit.md` |
| The target of `plan-input` is no git repository or has no `solo-sdd/` tree | No input is written; the reply says which of the two is missing | `skills/plan-input/SKILL.md`, step 2 |
| A PR waits for a person, or its checks cannot be read twice | The PR stays open for the owner; unread checks end as "not done" ("not merged: PR" under the dispatcher) with the gh error | `skills/ship/SKILL.md`, step 7; `skills/spec-dispatch/merge.md` |
| The merge or PR tool refuses or fails (code 1), or a merge would overwrite ignored files | "Not done", or "not merged" (after the merge "merged, not cleaned") with the step under the dispatcher, and the printed reason; an orchestrator updating its branch hands back `not_ready` | `skills/ship/SKILL.md`, step 7; `skills/spec-dispatch/merge.md` |
| GitHub lists fewer files of a PR than the PR changed, or their count cannot be read | Code 1 before any path is matched, nothing is merged; a PR over the 3,000 listed files is merged by a person on GitHub | `global/sdd_pr.py`, `pr_files` |
| A symlink in the main folder lies on the path of an artifact the worktree changed | Nothing is transported and the paths are named: code 1 and no merge, or code 7 when the PR is already merged | `global/sdd_worktree.py`, `plan`; `global/sdd_pr.py`, `land` |
| A write of a `solo-sdd` command would go through a link out of the project, into its `.git` or in a loop; an archive or a write of `solo-sdd/config` through any link | Refused before the first write, the link is named: code 1, on the settings screen a message | `solo_sdd/settings.py`, `link_out`; `solo_sdd/process_cli.py`, `links` |
| A new branch prefix would hide an open change's branch from the dispatcher, equal the plan prefix or start no valid branch name; a `git.ignore` value would hide a file of the process; `solo-sdd/changes` cannot be listed to check it | `config set`, `config unset` and `init` refuse with the reason and code 1 before any file is written, the settings screen with a message | `solo_sdd/settings.py`, `project_refusal` |
| `solo-sdd validate` fails at closing | No archive; an error left in `validate --all` after the archive means "not done" | `ALGORITHM.md`, gate G5; `skills/spec-next/closing.md` |
| Any other gate G0-G7 is not passed | The column "On failure" of the gate table says what happens | `ALGORITHM.md`, "Gates" |
| A blocker without a workaround | What is unchecked goes to `verification.md` and `docs/waiting.md`, the rest gets closed | `ALGORITHM.md`, Principle 6; `global/AGENTS.md`, section 4 |
| `agent-quality` | Names the stop condition and the cost before a paid run | `skills/agent-quality/SKILL.md`, step 6 |

The other side of the same rules: the agent does not stop while there are unfinished items and no real blocker (`global/AGENTS.md`, section 2), and an orchestrator does not end its turn while its subagent or background command runs (`skills/spec-next/SKILL.md`, "Under the dispatcher").

There is no token budget, on purpose: the limits are counted in rounds and proofs, and the cost is held by the cheapest models in tests and by consent before every paid run (`ALGORITHM.md`, Principle 9).
