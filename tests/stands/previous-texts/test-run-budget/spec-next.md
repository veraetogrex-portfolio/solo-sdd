
…
6. **Checks** from `AGENTS.md` and from `tasks.md`.
7. 
…
7a. **Independent acceptance.** A reviewer who did not write the code and did not see the author's reasoning: in Claude, an `Agent` subagent with the description `Review: <id>` without the `model` parameter: acceptance is judgement, the reviewer runs on the session's main model (the model hook recognises the reviewer only by this tag and rejects cheap models and Sonnet); in Codex, its own subagent without history (`fork_turns="none"`). Read-only mode, it does not change files.
   - Gets: the change's delta specs; from `verification.md`, the Live Scenario, Needs and Fallback; the change diff from the base branch (in a later round, what the "Rounds" item names); the check commands from `AGENTS.md`; for a change that changes the interface, the Hard Gate block of the antislop core (`<skills root>/ui-check/antislop/core.md`, the Delivery Gate section, Block 1): every interface finding refers to a rule R-XX (a form without a visible field label is R-39); `REVIEW.md` from the project root, if there is one.
   - Does not get: the reports of the author and of search, `Result`, the correspondence with them, the session history. Otherwise the reviewer repeats the author's conclusions.
   - Task: for every requirement and scenario, `done | partial | no`, the `file:line` of the implementation and the test that checks it; edits in the diff that no requirement requires; tests that check the shape ("the field exists"), not the behaviour.
   - Findings carry a label. `Important`: a requirement, behaviour or data is violated, plus every "no" and "partial"; blocks the archive. `Nit`: style, names, minor cleanup; at most five, the rest as a count. `Pre-existing`: the error is also on the base branch; does not block the archive, a line in the report. A finding names the error class and all its places in the diff, not one line.
   - Every finding is closed: fixed or dropped with a reason in `Decisions Without Owner`; `Nit` above five goes as one line into `Decisions Without Owner`. Only `Important` gives rework by step 5 and a new round. An unneeded edit is rolled back or gets a line in `Decisions Without Owner`.
   - Rounds. The first is the whole change diff. Every later one is only the diff since the last round and the places of open findings, plus the list of findings already given: the reviewer does not repeat them. The round limit is `solo-sdd config get process.review-rounds` in the project (default 3; no `solo-sdd` command: 3): an open `Important` after the last round means the findings and "reconsider the approach" in `Not Verified`, and by step 9 the change is not archived.
   - A reviewer failure (an error, an empty answer, no verdict on some requirement) means acceptance is not passed, not passed successfully. In each round one rerun with the same task, which does not count as a round; a second failure in the same round puts the requirements without a verdict into `Not Verified`, no archive, the report names the reviewer failure.
   - Acceptance is not skipped even when you made a one- or two-line edit yourself: in that case it is the only outside view.
8. 
…
