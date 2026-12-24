## MODIFIED Requirements

### Requirement: Readers use the settings
The dispatch plan, `spec-dispatch`, `ship`, `spec-next` and the `stop` hook SHALL read the delivery mode and merge method, the orchestrator limit, the review rounds and the reply language from the settings. Without the key in the file they SHALL keep the old source (`## Delivery` of `AGENTS.md`, `SOLO_SDD_REPLY_LANG`) before the default. In a worktree that lacks the git-ignored file, the hooks SHALL read the main checkout's, except keys `solo-sdd check` shares (`integrations`, `delivery.base`).

#### Scenario: Limit from config
- **WHEN** `solo-sdd/config` has `dispatch.limit: 3` and `AGENTS.md` says `Orchestrators: 2`
- **THEN** the dispatch plan prints `limit: 3`

#### Scenario: Old source kept
- **WHEN** there is no `solo-sdd/config`, and `AGENTS.md` has `- Mode: pr`
- **THEN** the dispatch plan uses `pr`

#### Scenario: Reply language in a worktree without a settings copy
- **WHEN** the repository ignores `solo-sdd/config`, the main checkout's file has `reply.language: ru`, `SOLO_SDD_REPLY_LANG` is unset, and a session in a worktree that has no such file ends with an English reply or opens an English question window
- **THEN** the stop is blocked with `Rewrite it in Russian`, and the window is denied with `Rewrite the questions and options in Russian`

#### Scenario: Integrations in a worktree without a settings copy
- **WHEN** the repository ignores `solo-sdd/config`, the main checkout's file enables an integration, and the session edited a file it applies to in a worktree that has no such file
- **THEN** the stop hook asks for no `solo-sdd check` run, as `solo-sdd check` there finds no integration enabled

### Requirement: Project models within the machine policy
When the `solo-sdd/config` in effect for the event folder sets `agents.orchestrator-model`, `agents.review-model`, `agents.lookup-model` or `agents.attack-model`, the guard hook SHALL refuse a launch of that key's roles on that model outside their machine list, naming the key and the list. `SOLO_SDD_EXPENSIVE_OK=1` lifts it; a broken config SHALL keep the role rules alone and write `errors.log`. `agents.test-model` SHALL stay bound by Test model allowlist.

#### Scenario: A project widens the lookup model
- **WHEN** the file has `agents.lookup-model: sonnet`, and a `Lookup:` subagent of type `Explore` starts on `sonnet`
- **THEN** the hook denies it, and the reason names `agents.lookup-model` and the `cheap` list

#### Scenario: A cheaper orchestrator
- **WHEN** the file has `agents.orchestrator-model: sonnet`, and the main session launches `Orchestrator a` on `sonnet`
- **THEN** the hook denies it, and the reason names `agents.orchestrator-model` and the `main` list

#### Scenario: A project narrows the review model
- **WHEN** the file has `agents.review-model: fable`, `fable` is in `main`, and a `Review:` subagent starts on `fable`
- **THEN** the hook allows it

#### Scenario: A broken config
- **WHEN** the file has a broken line, and the main session launches `Orchestrator a` on `sonnet`
- **THEN** the hook allows it by the role rules, and the temporary home's `errors.log` names the line

#### Scenario: The roles and lists of each key
- **WHEN** a role model key is set in the file
- **THEN** `agents.orchestrator-model` bounds the orchestrator by `main`; `agents.review-model` bounds review, analyze, judge and check by `main`; `agents.lookup-model` bounds lookup and `agents.attack-model` bounds attack by `cheap`

#### Scenario: A project widens the attack model
- **WHEN** the file has `agents.attack-model: sonnet`, and a subagent launches `Attack: a 4 4a` on `sonnet`
- **THEN** the hook denies it, and the reason names `agents.attack-model` and the `cheap` list

#### Scenario: A judge on a project review model
- **WHEN** the file has `agents.review-model: fable`, `fable` is in `main`, and a subagent launches `Judge: a` on `fable`
- **THEN** the hook allows it

#### Scenario: Project models in a worktree without a settings copy
- **WHEN** the repository ignores `solo-sdd/config`, the main checkout's file has `agents.lookup-model: sonnet`, and a `Lookup:` subagent of type `Explore` starts on `sonnet` in a worktree that has no such file
- **THEN** the hook denies it, and the reason names `agents.lookup-model` and the `cheap` list

### Requirement: Stop gate switches
The `stop` hook SHALL skip the gate of `hooks.stop.uncommitted`, `hooks.stop.unarchived`, `hooks.stop.open-pr` or `hooks.stop.ui-check` when the repository that gate checks sets it to `off`; under `delivery.merge-by: human` the open PR gate stays off whatever its switch. `hooks.auto-claim: off` SHALL stop a `tasks.md` tick from creating `CLAIM`; a foreign `CLAIM` or a `WAITING` is still refused. Each defaults to `on`; a broken config SHALL keep every gate on and write `errors.log`.

#### Scenario: A project without interface checks
- **WHEN** the file has `hooks.stop.ui-check: off`, and the session edited `app.css` without a browser check
- **THEN** the stop is not blocked for the interface check

#### Scenario: A broken config
- **WHEN** the file has a broken line, and the session left uncommitted edits
- **THEN** the stop is blocked for the uncommitted edits, and `errors.log` names the line

#### Scenario: A person merges
- **WHEN** the file has `hooks.stop.open-pr: on` and `delivery.merge-by: human`, and the session pushed a branch with an open PR
- **THEN** the stop is not blocked for the open PR

#### Scenario: Settings of the edited repository
- **WHEN** the session runs in repository A, left uncommitted edits in repository B, and only B's file has `hooks.stop.uncommitted: off`
- **THEN** the stop is not blocked for B's edits

#### Scenario: Auto-claim off
- **WHEN** the file has `hooks.auto-claim: off`
- **THEN** a tick in `tasks.md` creates no `CLAIM`, and an edit of a change with another session's `CLAIM` is still refused

#### Scenario: A worktree with its own config
- **WHEN** the session runs in a worktree whose committed `solo-sdd/config` has `hooks.stop.open-pr: off`, the main checkout's file has `on`, and the session pushed a branch with an open PR
- **THEN** the stop is not blocked for the open PR

#### Scenario: A worktree without a config file
- **WHEN** the repository ignores `solo-sdd/config`, the session runs in a worktree that has no such file, and the main checkout's file has `delivery.merge-by: human`
- **THEN** the main checkout's file applies, and the stop is not blocked for the open PR

#### Scenario: Other gates in a worktree without a config file
- **WHEN** the repository ignores `solo-sdd/config`, the main checkout's file has `hooks.stop.uncommitted: off`, and the session left uncommitted edits in a worktree that has no such file
- **THEN** the main checkout's file applies, and the stop is not blocked for the uncommitted edits; the same holds for `hooks.stop.unarchived` and `hooks.stop.ui-check`

#### Scenario: Auto-claim off in a worktree without a config file
- **WHEN** the repository ignores `solo-sdd/config`, the main checkout's file has `hooks.auto-claim: off`, and a session ticks a task in `tasks.md` of a worktree that has no such file
- **THEN** no `CLAIM` appears in the main checkout or in the worktree
