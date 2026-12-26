
…
5. **Implementation.** You do all items of `tasks.md` yourself, including code: you hold the plan, a handoff to a subagent loses precision. Subagents are only for independent acceptance (step 7a, tag `Review:`) and heavy reading (tag `Lookup:`, only `subagent_type: Explore`, the model set explicitly and not expensive).

   The exception: the user named Codex; then executors write the code by the skill `codex-orchestration`, and you lay out the tasks and accept the result with your own commands. A request to have one model plan and another write the code is not an exception: you write the code yourself. The same in Codex: its own subagents only for acceptance and search. Check `- [x]` only after checking the item.
6. 
…
7a. **Independent acceptance.** A reviewer who did not write the code and did not see the author's reasoning: in Claude, an `Agent` subagent with the description `Review: <id>` without the `model` parameter: acceptance is judgement, the reviewer runs on the session's main model (the model hook recognises the reviewer only by this tag and rejects cheap models and Sonnet); in Codex, its own subagent without history (`fork_turns="none"`). Read-only mode, it does not change files.
   - Gets: the change's delta specs; from `verification.md`, the Live Scenario, Needs and Fallback; the change diff from the base branch (in a later round, what the "Rounds" item names); the check commands from `AGENTS.md`; for a change that changes the interface, the Hard Gate block of the antislop core (`<skills root>/ui-check/antislop/core.md`, the Delivery Gate section, Block 1): every interface finding refers to a rule R-XX (a form without a visible field label is R-39); `REVIEW.md` from the project root, if there is one.
   - Also gets the `Tests` command with its result line: the reviewer does not rerun the suite and runs only the single tests it doubts, by `Tests (one)`.
   - Does not get: the reports of the author and of search, `Result`, the correspondence with them, the session history. Otherwise the reviewer repeats the author's conclusions.
   - Task: for every requirement and scenario, `done | partial | no`, the `file:line` of the implementation and the test that checks it; edits in the diff that no requirement requires; tests that check the shape ("the field exists"), not the behaviour.
   - Findings carry a label. `Important`: a requirement, behaviour or data is violated, plus every "no" and "partial"; blocks the archive. `Nit`: style, names, minor cleanup; at most five, the rest as a count. `Pre-existing`: the error is also on the base branch; does not block the archive, a line in the report. A finding names the error class and all its places in the diff, not one line.
   - Every finding is closed: fixed or dropped with a reason in `Decisions Without Owner`; `Nit` above five goes as one line into `Decisions Without Owner`. Only `Important` gives rework by step 5 and a new round; the rework runs the tests of the edited module first and the suite once more after the last edit (step 6). An unneeded edit is rolled back or gets a line in `Decisions Without Owner`.
   - Rounds. The first is the whole change diff. Every later one is only the diff since the last round and the places of open findings, plus the list of findings already given: the reviewer does not repeat them. The round limit is `solo-sdd config get process.review-rounds` in the project (default 3; no `solo-sdd` command: 3): an open `Important` after the last round means the findings and "reconsider the approach" in `Not Verified`, and by step 9 the change is not archived.
   - A reviewer failure (an error, an empty answer, no verdict on some requirement) means acceptance is not passed, not passed successfully. In each round one rerun with the same task, which does not count as a round; a second failure in the same round puts the requirements without a verdict into `Not Verified`, no archive, the report names the reviewer failure.
   - Acceptance is not skipped even when you made a one- or two-line edit yourself: in that case it is the only outside view.
8. 
…
9. **Closing.** Before archive check the mandatory items of `tasks.md`, the project requirements and that there are no open `Important` findings. If the mandatory live scenario or a fallback allowed by the rules did not pass, do not archive; the status is "not done". An entry in "Not Verified" by itself does not allow the archive.
   - External conditions may remain after the archive if the local rules explicitly allow an archive with an external remainder or an explicit decision of the user allows it, and the agent work provided for is done. Write the ground and the remainder into `verification.md` and `docs/waiting.md`; the report tells "archived" from "external acceptance not ready".
   - When the archive conditions hold, close through the CLI, without menus or a repeated confirmation: fill `verification.md` (result, what is not checked, decisions), `solo-sdd validate <id>`, `solo-sdd archive <id> --yes` (applies the deltas to the main specs itself; never pass `--force`: it is the owner's; in Claude Code the hook refuses it when the session, or the orchestrator subagent, edited code outside `solo-sdd/` and `docs/` and launched no `Review:` agent after its first code edit), then `solo-sdd validate --all`.

     For each `sibling: <change> MODIFIED <requirement>` line of the archive output, copy the scenarios your archive added to that requirement of the main spec and that change's MODIFIED block lacks into that block, change nothing else in it, write a line into `Decisions Without Owner` of its `verification.md` and repeat the check.

     A `sibling:` line for a requirement your archive removed or renamed, or a `REMOVED` or `RENAMED` sibling: copy nothing; its delta error in `validate --all`, like other errors of other changes, means the status "not done".
10. 
…
## Report (in the user's language, in this form)

```
Change: <id>
Status: closed and archived | archived, external acceptance not ready — <ground and remainder> | not done, not archived — <what is missing>
Checks: <command — result>
Live test: <what was run, what was got> | not done — <reason>
Independent acceptance: rounds <k>; done <n> of <m>; findings: <Important and Pre-existing as a list, Nit as a count>; reviewer failure: <round and what was not got> | no remarks
Decisions made without you: <list>
Moved to a new change: <id> | none
Lesson: <line written or refined in ## Lessons> -> <path of that AGENTS.md>, one line each | none
<extra lines, only when there are such lessons: Lesson for solo-sdd: <sentence> · Lesson (no AGENTS.md): <sentence> · Lesson (not written): <sentence>>
Not checked live: <what and why, recorded in verification.md and docs/waiting.md> | everything checked
Delivery: <commit, PR, whether merged> | waits for deploy consent: <what and where> | forbidden by the project rules
Needs from you: <action> | nothing
```
…
