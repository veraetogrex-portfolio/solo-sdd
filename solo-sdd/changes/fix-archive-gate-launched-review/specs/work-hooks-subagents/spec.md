## ADDED Requirements

### Requirement: A review launched in the background
A tool result that only reports a background launch (`toolUseResult` with `isAsync` true or `status` `async_launched`) SHALL NOT count for Review before archive. The review SHALL count once a notice of the host, a `user` line with `origin.kind` `task-notification` or a `queued_command` attachment with `commandMode` `task-notification`, holds the `<tool-use-id>` of its call and `<status>completed</status>`. A notice of another status or call, or its text in any other line, SHALL NOT count.

#### Scenario: Launched and still running
- **WHEN** after an edit of `src/app.py` the transcript has `Review: x` with an `async_launched` result and no notice
- **THEN** `solo-sdd archive x --yes` is refused, naming `src/app.py` and saying that the review still runs

#### Scenario: The review ended
- **WHEN** the same, and then the notice of that call with `completed` in a `user` line of origin `task-notification` or in a `queued_command` attachment of that mode
- **THEN** the archive passes

#### Scenario: The review failed or was stopped
- **WHEN** the notice of that call has `<status>failed</status>` or `<status>killed</status>`
- **THEN** the archive is refused

#### Scenario: A notice of another agent
- **WHEN** the only completed notice names the call of a `Lookup:` agent
- **THEN** the archive is refused

#### Scenario: A quoted notice
- **WHEN** a file the agent read, the agent's own text or a typed message, queued or not, its `queue-operation` line included, holds a notice with the id of the call
- **THEN** the archive is refused

#### Scenario: A foreground review
- **WHEN** an orchestrator subagent's `Review:` call has a result with the report and no `isAsync`
- **THEN** the archive passes, as before

## MODIFIED Requirements

### Requirement: Review before archive
`guard` SHALL refuse a Bash command that runs `solo-sdd archive <id>` when the actor's transcript (for a subagent call its own `subagents/agent-<id>.jsonl`) has an edit (by a file tool or Bash) of a working copy file outside `solo-sdd/` and `docs/`, and after the first such edit no `Agent` call whose description starts with `Review:` has a non-error, non-launch tool result (paired by `tool_use_id`) or a completed notice; the reason SHALL name that file. Otherwise it SHALL pass.

#### Scenario: No review
- **WHEN** the session edited `src/app.py` (with `Write`, `Edit`, `MultiEdit` or `NotebookEdit`) and ran no `Review:` agent, then runs `solo-sdd archive add-words --yes`
- **THEN** the command is refused, the reason names `src/app.py`

#### Scenario: A review only before the code
- **WHEN** a `Review:` agent ran before the session's first edit of `src/app.py` and none after it
- **THEN** the archive is refused

#### Scenario: Fixes after the review
- **WHEN** a `Review:` agent ran after the first code edit, and the session then fixed `Nit` findings in `src/app.py`
- **THEN** the archive passes: the rounds of `spec-next` decide on re-review, not the guard

#### Scenario: Only artifacts after the review
- **WHEN** after the `Review:` agent the session edited only `solo-sdd/changes/add-words/tasks.md`
- **THEN** the archive passes

#### Scenario: A Bash edit
- **WHEN** the session wrote `src/app.py` only through a Bash heredoc and ran no `Review:` agent
- **THEN** the archive is refused, the reason names `src/app.py`

#### Scenario: An orchestrator subagent
- **WHEN** an orchestrator subagent edited `src/app.py`, launched a `Review:` agent after it and runs the archive, while the main session ran no review
- **THEN** the archive passes: the orchestrator's own transcript decides

#### Scenario: An unreadable transcript
- **WHEN** the transcript file is missing or cannot be read
- **THEN** the command passes and the error is written to the hook error log, as for every hook failure

#### Scenario: Another outside-check role after the code
- **WHEN** after the first edit of `src/app.py` the session ran only `Analyze:`, `Attack:`, `Judge:` or `Check:` agents, then runs `solo-sdd archive add-words --yes`
- **THEN** the archive is refused, the reason names `src/app.py`: only a `Review:` agent counts as the code review

#### Scenario: A refused review launch
- **WHEN** after an edit of `src/app.py` the transcript has an `Agent` call `Review: x` whose tool result is an error (the model guard refused it)
- **THEN** `solo-sdd archive x --yes` is refused, naming `src/app.py`

#### Scenario: A review with no result
- **WHEN** after an edit of `src/app.py` the transcript has an `Agent` call `Review: x` and no tool result with its `tool_use_id` (a foreground review still running, or one launched in the same message as the archive)
- **THEN** `solo-sdd archive x --yes` is refused, naming `src/app.py`

#### Scenario: A review launched before the edit
- **WHEN** a `Review:` call comes before the first edit of `src/app.py` and its non-error tool result after that edit
- **THEN** the archive is refused: the call itself must come after the first edit
