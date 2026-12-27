# settings Specification

## Purpose
Keeps every project setting of solo-sdd in one file with known keys and defaults per mode, and lets the user read and change them with one command.

## Requirements

### Requirement: Settings file
Project settings SHALL live in `solo-sdd/config`, one `key: value` per line, `#` starting a comment, list values separated by commas. A missing file SHALL mean all defaults. A line that is not `key: value` or names an unknown key SHALL make the `config` command and the scripts fail with the file, the line number and the reason; the hooks SHALL use the defaults and log it (fail-open).

#### Scenario: A list value
- **WHEN** a registered key takes a list and the file has it as `staging, main`
- **THEN** `solo-sdd config get` of that key prints `staging, main`

#### Scenario: A broken file in a hook
- **WHEN** the file has a broken line and the `stop` hook runs
- **THEN** the hook uses the defaults and writes the reason to `~/.claude/hook-state/errors.log`

#### Scenario: A broken line
- **WHEN** line 4 is `delivery.mode pr` without a colon
- **THEN** `solo-sdd config list` exits 1 and names `solo-sdd/config:4`

### Requirement: Defaults by mode
Every registered key SHALL have a type, its allowed values and a default; a key MAY have a different default for `mode: team`. The value in effect SHALL be the file value, else the key's old source: for `delivery.mode` and `delivery.merge` the first allowed `Mode:` or `Merge:` item of the `## Delivery` section of `AGENTS.md`, for another key the item its requirement names, source named after that file; else the mode default, else the built-in default.

#### Scenario: Team default
- **WHEN** the file has only `mode: team`, `AGENTS.md` has no `## Delivery` item, and `delivery.mode` defaults to `local` and to `pr` for a team
- **THEN** `config get delivery.mode` prints `pr`

#### Scenario: File wins
- **WHEN** the file has `mode: team` and `delivery.mode: local`
- **THEN** `config get delivery.mode` prints `local`

#### Scenario: Delivery section kept
- **WHEN** there is no `solo-sdd/config`, and `AGENTS.md` has `## Delivery` with `- Mode: pr` and `- Merge: cloud`
- **THEN** `config list` prints `delivery.mode pr AGENTS.md` and `delivery.merge squash default`

### Requirement: Config command
`solo-sdd config list` SHALL print every key, its value in effect and its source (`file`, `AGENTS.md`, `project.md`, `mode`, `default`). `get <key>` SHALL print the value on stdout and `source: <source>` on stderr. `set <key> <value>` and `unset <key>` SHALL change only that line of `solo-sdd/config` and keep comments and order. A wrong key or value SHALL be refused with exit 1 and the allowed keys or values.

#### Scenario: Set keeps the rest
- **WHEN** the file has a comment line and two keys, and `config set dispatch.limit 3` runs
- **THEN** only the `dispatch.limit` line changes; the comment and the other key keep their bytes

#### Scenario: A wrong value
- **WHEN** `config set delivery.mode cloud` runs
- **THEN** exit 1, the message lists `local, pr`, the file is unchanged

#### Scenario: Get names the source
- **WHEN** there is no `solo-sdd/config`, and `AGENTS.md` has `## Delivery` with `- Mode: pr`
- **THEN** `config get delivery.mode` prints `pr` on stdout and `source: AGENTS.md` on stderr

#### Scenario: A value the file cannot hold
- **WHEN** `config set delivery.base` runs with `main`, a vertical tab and `x`, or `config set delivery.owner-only` with `a`, a vertical tab and `delivery.mode:pr` (a second setting line once the file is read)
- **THEN** exit 1, the message names the key and `line separator` with no traceback, and the file is unchanged; the same for every other character the file's reader ends a line at (each break of `str.splitlines`), and with `not UTF-8` for a byte that is not UTF-8 text; `init --set` refuses the same values before it creates a file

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

### Requirement: Key descriptions
Every key of the settings registry and every pattern key SHALL have a group and a one-sentence description in the package. A key without them SHALL fail the test suite.

#### Scenario: A new key without a description
- **WHEN** a key is added to the registry without a description
- **THEN** the settings test fails and names the key

#### Scenario: A new pattern key without a description
- **WHEN** a pattern key is added without a group
- **THEN** the settings test fails and names the pattern

### Requirement: Describe a setting
`solo-sdd config describe [<key>]` SHALL print for each registered key, then each pattern and each pattern key set in the file, or for the one named, its group, description, type with allowed values, default, team default, value in effect and source; `config list --json` the same fields as a list of objects, plain `config list` unchanged. An unknown key, or a broken file as `config list` refuses it, SHALL give exit 1.

#### Scenario: One key
- **WHEN** `solo-sdd config describe delivery.mode` runs with no `solo-sdd/config` and no `## Delivery` in `AGENTS.md`
- **THEN** the output names the group `delivery`, its description, `local, pr`, default `local`, team default `pr`, value `local`, source `default`

#### Scenario: JSON list
- **WHEN** `solo-sdd config list --json` runs
- **THEN** a list with one object per registered key, each with `key`, `group`, `about`, `type`, `allowed`, `default`, `team_default`, `value` and `source`

#### Scenario: Unknown key
- **WHEN** `solo-sdd config describe delivery.color` runs
- **THEN** exit 1, the message lists the known keys

#### Scenario: Pattern keys
- **WHEN** the file has `checklist.money.paths: billing/**` and `config describe` runs
- **THEN** after the registered keys come `checklist.<name>.paths` and `checklist.<name>.file` with their descriptions, then `checklist.money.paths` with value `billing/**` and source `file`

#### Scenario: A broken file
- **WHEN** line 4 of `solo-sdd/config` is `delivery.mode pr` without a colon
- **THEN** `config describe` exits 1 and names `solo-sdd/config:4`, as `config list` does

### Requirement: Text settings
A registry key of kind `text` SHALL take one line of printable characters, at most 200, with the ends trimmed; a line break, a control character or a longer value SHALL be refused with exit 1 and the reason, the file unchanged. `config describe` SHALL name the kind as `text: one line, at most 200 characters`; `solo-sdd settings` SHALL edit it as a one-line input that Esc leaves unchanged.

#### Scenario: A title rule with spaces
- **WHEN** `solo-sdd config set delivery.pr-title "<id>: <summary>"` runs
- **THEN** `config get delivery.pr-title` prints `<id>: <summary>` with `source: file`

#### Scenario: A too long value
- **WHEN** `config set delivery.deploy` gets 201 characters
- **THEN** exit 1 names `at most 200 characters`, the file is unchanged

### Requirement: Delivery items in config
The keys `delivery.pr-title` (default `the change name`), `delivery.deploy` (default `no`) and `delivery.owner-only` (paths, default empty) SHALL take, without a file value, the text after the "PR title:" and "Deploy:" labels of the "Delivery" section of `AGENTS.md`, trimmed and as is, and the backquoted patterns of every "Owner only:" item there, source `AGENTS.md`. `ship`, `spec-dispatch` and `project-init` SHALL read the three through `solo-sdd config get`.

#### Scenario: The old item
- **WHEN** there is no `solo-sdd/config`, and "Delivery" has "Owner only: `global/work_hooks.py`, `docs/**`"
- **THEN** `config get delivery.owner-only` prints `global/work_hooks.py, docs/**` with `source: AGENTS.md`

#### Scenario: The file wins
- **WHEN** the file has `delivery.deploy: on merge into main, Cloudflare Pages` and "Delivery" has "Deploy: no"
- **THEN** `config get delivery.deploy` prints the file value with `source: file`

#### Scenario: A long old item
- **WHEN** there is no file value, and "Delivery" has a "Deploy:" item of 240 characters with backquotes
- **THEN** `config get delivery.deploy` prints the 240 characters as written with `source: AGENTS.md`: the 200-character limit holds for a value set in the file

### Requirement: CI wait settings
`sdd-pr.py wait` and `ship` SHALL take the whole time limit from `delivery.ci-timeout` (default 1200 s), the stuck check limit from `delivery.ci-stuck` (300 s) and the no-checks limit from `delivery.ci-no-checks` (180 s). A `--timeout` or `--stuck` flag of `wait` SHALL win over the setting; while one of the three keys is set, a line on stderr before the CI line SHALL name each limit with its source, stdout unchanged.

#### Scenario: A slow CI
- **WHEN** the file has `delivery.ci-timeout: 3600`, and `sdd-pr.py wait <url>` runs without `--timeout`
- **THEN** stderr names `timeout 3600 s (file)`, and the wait gives up only after 3600 s

#### Scenario: The flag wins
- **WHEN** the file has `delivery.ci-timeout: 3600`, and `wait <url> --timeout 60` runs
- **THEN** stderr names `timeout 60 s (flag)`

#### Scenario: The defaults
- **WHEN** none of the three keys is set, and `wait <url> --timeout 60` runs
- **THEN** stderr has no limits line

#### Scenario: A stuck limit above the timeout
- **WHEN** the file has `delivery.ci-stuck: 900` and `delivery.ci-timeout: 600`, and a required check never starts
- **THEN** `wait` gives `CI: infra` after 600 s: no limit extends the whole wait

### Requirement: Merge gate settings
With `delivery.require-ci: off` a PR whose checks stay empty past `delivery.ci-no-checks`, while the base branch requires no check, SHALL give `CI: none`, code 0 from `wait` and `ship`, and be merged by `merge` and `land`; a red, pending, stuck or missing required check SHALL still block. `delivery.code-scanning: warn` SHALL print the open alerts and merge, `off` SHALL not request them; `gate` (default) keeps code 8.

#### Scenario: A project without CI
- **WHEN** `delivery.require-ci` is `off` and the PR has no checks
- **THEN** `wait` prints `CI: none` with code 0, `merge` merges with code 0

#### Scenario: A red check with CI optional
- **WHEN** `delivery.require-ci` is `off` and one check is red
- **THEN** `wait` prints `CI: red`, `merge` refuses with code 1

#### Scenario: CI optional with unread branch rules
- **WHEN** `delivery.require-ci` is `off`, the PR has no checks, and the branch rules request failed
- **THEN** `wait` gives `CI: infra` "no checks", `merge` refuses with code 1: unread rules may hold a required check

#### Scenario: Scanning alerts as a warning
- **WHEN** `delivery.code-scanning` is `warn` and the PR has one open alert
- **THEN** `wait` prints `CI: green` and the alert line with code 0, and the PR is merged

### Requirement: PR shape settings
`delivery.delete-branch: off` SHALL keep the remote and the local branch after a PR merge by `merge` and `land`; `land-local` always deletes. `delivery.draft: on` SHALL make `sdd-pr.py open` and `ship` create a draft, and `merge`/`land` mark a draft PR ready for review after every gate, right before the merge request; a code 8 gate leaves it a draft, a failed ready request SHALL give code 1 without a merge.

#### Scenario: Keep the branch
- **WHEN** `delivery.delete-branch` is `off` and `land` merges `change/a`
- **THEN** the remote and the local `change/a` exist after the merge

#### Scenario: A draft PR
- **WHEN** `delivery.draft` is `on` and `sdd-pr.py open` runs
- **THEN** the fake `gh` log has `pr create --draft`, and `merge` later calls `pr ready` before the merge request

#### Scenario: A failed ready request
- **WHEN** `delivery.draft` is `on`, the checks passed, and `gh pr ready` fails
- **THEN** code 1 naming the ready step, no merge request, the PR stays a draft

### Requirement: Delivery settings from the main folder
`sdd-pr.py` SHALL read the keys of CI wait settings, Merge gate settings and PR shape settings from the main folder's `solo-sdd/config`, never from the PR or the WORKTREE; broken settings SHALL exit 1 before any merge request. Who may change them is the owner, by Owner-only paths gate of `pr-tool`: a PR that edits `solo-sdd/config` waits for the owner.

#### Scenario: A PR switches CI off for itself
- **WHEN** the WORKTREE `solo-sdd/config` has `delivery.require-ci: off`, the main folder's has none, and the PR has no checks
- **THEN** `wait` gives `CI: infra` "no checks", `merge` refuses with code 1

### Requirement: Local merge method
The key `delivery.local-merge` (`merge`, `squash`, `rebase`; default `merge`) SHALL choose how `sdd-dispatch.py land-local` merges the change branch; `delivery.merge` SHALL describe only pull requests. `config describe delivery.merge` SHALL name `delivery.local-merge` for local delivery.

#### Scenario: The default keeps today
- **WHEN** the file has no `delivery.local-merge`
- **THEN** `config get delivery.local-merge` prints `merge` with `source: default`

#### Scenario: The plan line in local mode
- **WHEN** `delivery.mode` is `local`, `delivery.merge` is `rebase` and `delivery.local-merge` is not set
- **THEN** the third line of `sdd-dispatch-plan.py` is `delivery: local (<source>), local merge: merge (default)`, and it names no PR merge method

#### Scenario: The plan line in pr mode
- **WHEN** `delivery.mode` is `pr` and `delivery.merge` is `squash` from `AGENTS.md`
- **THEN** the third line stays `delivery: pr (AGENTS.md), merge: squash (AGENTS.md)`

### Requirement: Subagent model settings
`agents.orchestrator-model` (default `opus`), `agents.review-model` (empty: the session's main model), `agents.lookup-model` and `agents.test-model` (`haiku`, the latter for paid product calls in tests) SHALL take one model name, `agents.dispatcher-effort` one of `low`, `medium`, `high` (default `low`). `spec-dispatch`, `spec-next`, `spec-audit` and the global rules SHALL read them; `opus`, `Opus` and `/effort low` in other requirements name these defaults.

#### Scenario: Another orchestrator model
- **WHEN** the file has `agents.orchestrator-model: fable`
- **THEN** the laid-out `spec-dispatch` text tells the dispatcher to read `agents.orchestrator-model` and launch each orchestrator with that model, `opus` when it is not set

#### Scenario: A model name with a space
- **WHEN** `config set agents.lookup-model "haiku 4"` runs
- **THEN** exit 1 names one model name of ASCII letters, digits, `.`, `-`, `_`, `[` and `]`, the file is unchanged

#### Scenario: The defaults
- **WHEN** the file has none of the six keys
- **THEN** `config list` prints `agents.orchestrator-model opus default` and `agents.dispatcher-effort low default`

### Requirement: Executor setting from the owner
`agents.executor` (`self`, `codex`; default `self`): `codex` SHALL count as the owner naming `codex-orchestration`. The global rules SHALL let an agent set or unset `agents.executor` only on the owner's words in the chat.

#### Scenario: Codex as the executor
- **WHEN** the file has `agents.executor: codex`, and the owner asks `spec-next` to take a change without naming Codex
- **THEN** Codex executors write the code by `codex-orchestration`, the lead agent accepts the result with its own commands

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

### Requirement: Branch and commit prefixes
The change branch SHALL be `<delivery.branch-prefix><id>` (default `change/`), the plan branch `<delivery.plan-prefix><first id>` (default `plan/`), and a light commit subject SHALL start with `commit.light-prefix` (text, default `light:`), matched as plain text. The dispatch scripts, `sdd-pr.py`, `sdd-eval.py`, `spec-dispatch`, `spec-plan`, `work-status`, `report` and the global rules SHALL take them; `change/<id>`, `plan/<first id>` and `light:` in other requirements name these defaults.

#### Scenario: A team prefix
- **WHEN** the file has `delivery.branch-prefix: feat/`, open changes `a` and `b` are ready, and the repository has branches `change/a` and `feat/b`
- **THEN** `sdd-dispatch-plan.py` prints `launch: a`, and `b` waits with `not merged: branch feat/b`

#### Scenario: Defaults keep the names
- **WHEN** the file has none of the three keys, and the repository has branch `change/a`
- **THEN** `a` waits with `not merged: branch change/a`, and `work-status` counts commits whose subject starts with `light:`

#### Scenario: A light prefix with pattern characters
- **WHEN** the file has `commit.light-prefix: [quick]`, and the log has `[quick] fix typo` and `q fix`
- **THEN** `work-status` counts one light commit

### Requirement: Prefix change guard
`config set` and `config unset` of `delivery.branch-prefix`, and the settings screen, SHALL refuse a value other than the one in effect, while a local branch `<prefix in effect><id>` of an open change exists, with exit 1, the branch names and the file unchanged. A prefix for which `<prefix>a` is not a valid git branch name, and equal branch and plan prefixes, SHALL be refused. Outside a git repository the branch check passes; a failed branch listing SHALL refuse with git's message.

#### Scenario: A leftover change branch
- **WHEN** the repository has branch `change/a`, `a` is an open change, and `config set delivery.branch-prefix feat/` runs
- **THEN** exit 1 names `change/a`, `config get delivery.branch-prefix` still prints `change/`

#### Scenario: A branch of an archived change
- **WHEN** the repository has branch `change/old`, `old` is archived, and `config set delivery.branch-prefix feat/` runs
- **THEN** code 0, `config get delivery.branch-prefix` prints `feat/`

#### Scenario: Equal prefixes
- **WHEN** `config set delivery.plan-prefix change/` runs while `delivery.branch-prefix` is `change/`
- **THEN** exit 1 names `delivery.branch-prefix`, the file is unchanged

#### Scenario: A prefix git refuses
- **WHEN** `config set delivery.branch-prefix "feat/*"` runs
- **THEN** exit 1 names a valid branch name, the file is unchanged

### Requirement: Change size limits
`solo-sdd validate` SHALL refuse more tasks in `tasks.md` than `process.max-tasks` (default 10) and a requirement longer than `process.requirement-max-chars` (default 500), naming the limit and its source. `spec-plan` and `spec-analyze` SHALL take these and `process.bugfix-max-tasks` (default 5) through `solo-sdd config get`; a bug fix takes the smaller task limit. `config set` SHALL refuse a task limit below 3 and a length below 100. 10, 5 and 500 in other requirements name these defaults.

#### Scenario: A project with larger units
- **WHEN** the file has `process.max-tasks: 14`, and a change has 12 tasks
- **THEN** `solo-sdd validate <id>` passes it

#### Scenario: The default limit
- **WHEN** the file has no `process.max-tasks`, and a change has 11 tasks
- **THEN** `validate` fails with `too many tasks: 11 > 10 (default)`

#### Scenario: A file limit on length
- **WHEN** the file has `process.requirement-max-chars: 300`, and a requirement text has 400 characters
- **THEN** `validate` fails naming `400 > 300 (file)`

#### Scenario: A limit no change can meet
- **WHEN** `config set process.max-tasks 2` runs
- **THEN** exit 1 names `3`: the `Acceptance` group alone holds two tasks; the file is unchanged

### Requirement: Process cadence settings
`spec-next` SHALL propose `spec-audit` when the archive count after its archive is a multiple of `process.audit-every` (default 5). With `process.analyze: off` `spec-plan` and `spec-next` SHALL skip the `spec-analyze` pass, and their report SHALL hold `Analyze: off (solo-sdd/config)`. `spec-plan`, `spec-next` and `ALGORITHM.md` SHALL let an agent change the six keys (with `process.analyze-attackers`) only on the owner's words in the chat.

#### Scenario: Analyze switched off
- **WHEN** the file has `process.analyze: off`
- **THEN** the laid-out `spec-next` text skips the analyze gate for this setting and names the report line `Analyze: off (solo-sdd/config)`

#### Scenario: Audit every three archives
- **WHEN** the file has `process.audit-every: 3`
- **THEN** the laid-out `spec-next` text reads `process.audit-every` and names `Time for: /spec-audit on the main specs` at a multiple of it

#### Scenario: The owner-only keys
- **WHEN** the laid-out `spec-plan`, `spec-next` and `ALGORITHM.md` are read
- **THEN** each names `process.analyze-attackers` among the keys an agent changes only on the owner's words in the chat

### Requirement: Ignore list setting
The key `git.ignore` (paths, default `.claude/worktrees/, .env, .env.*, !.env.example`) SHALL list what the project keeps out of git; an item starting with `!` re-includes the path after it, as in `.gitignore`. `config set git.ignore`, `config unset git.ignore` and the settings screen SHALL print `run: solo-sdd ignore --write`.

#### Scenario: Keep the archive private
- **WHEN** `config set git.ignore ".claude/worktrees/, .env, solo-sdd/changes/archive/"` runs
- **THEN** code 0 and the hint line `run: solo-sdd ignore --write`

#### Scenario: The example file stays in git
- **WHEN** the project has `.env.example`, `git.ignore` has its default, and `solo-sdd ignore --write` runs
- **THEN** `git check-ignore -q .env.example` exits 1 and `git check-ignore -q .env.local` exits 0

### Requirement: Process paths stay tracked
A `git.ignore` value SHALL be refused with exit 1 and the file unchanged (by `config set`, the settings screen, and as a broken line when the file is read) when one of its items, by git's matching, hides `AGENTS.md`, `CLAUDE.md`, `solo-sdd/` or a path under it other than `solo-sdd/changes/archive/`, or starts with `#`; the message names the item and the path it hides.

#### Scenario: Hiding the specs
- **WHEN** `config set git.ignore solo-sdd/` runs
- **THEN** exit 1 names `solo-sdd/`, the file is unchanged

#### Scenario: A glob that hides the rules
- **WHEN** `config set git.ignore "*.md"` runs
- **THEN** exit 1 names `*.md` and `AGENTS.md`, the file is unchanged

### Requirement: Ignore command
`solo-sdd ignore` SHALL print each `!` item of `git.ignore` and each other item no rule of the repository's `.gitignore` files outside its block hides (not `.git/info/exclude` or global excludes); `--write` SHALL put them between `# solo-sdd:begin` and `# solo-sdd:end` of the project folder's `.gitignore` (no file or block: created; an empty list removes the block), other bytes kept. A tracked path of a hiding item SHALL be named by a shell-quoted `git rm --cached -r -- <path>` and stay tracked.

#### Scenario: A repeated write
- **WHEN** `solo-sdd ignore --write` runs twice
- **THEN** the second run prints `no change`, and every listed line occurs once

#### Scenario: A rule already hides it
- **WHEN** `.gitignore` has `.claude/` outside the block
- **THEN** the block has no `.claude/worktrees/` line

#### Scenario: A global rule does not count
- **WHEN** the global excludes file hides `.env` and the project's `.gitignore` does not
- **THEN** after `solo-sdd ignore --write` the block has `.env`

#### Scenario: A tracked file becomes ignored
- **WHEN** `git.ignore` names `docs/waiting.md` and git tracks it
- **THEN** the output names `git rm --cached -r -- docs/waiting.md`, `git ls-files docs/waiting.md` still lists it

### Requirement: Ignore command refusals
`solo-sdd ignore` SHALL exit 1 with every file unchanged when `.gitignore` has a begin marker without its end, an end marker without a begin, or two blocks (naming `.gitignore:<line>`), and outside a git repository (naming `not a git repository`). Without `solo-sdd/config` it SHALL use the defaults.

#### Scenario: An unclosed block
- **WHEN** line 3 of `.gitignore` is `# solo-sdd:begin` and no `# solo-sdd:end` follows
- **THEN** `solo-sdd ignore --write` exits 1 naming `.gitignore:3`, and `.gitignore` keeps its bytes

### Requirement: Project rules in config
`project.stage` (`demo`, `prod`; empty: decided by the task), `artifacts.language` (2 or 3 lowercase ASCII letters; `en`), `lessons.write` (`on`, `off`; `on`) and `lessons.max-lines` (20) SHALL be read by the global rules, `project-init` and `spec-plan`; 20 lines in other requirements name the last default. `spec-plan` SHALL write the artifacts' prose in `artifacts.language`. The global rules SHALL let an agent change the four keys only on the owner's words.

#### Scenario: A bad language code
- **WHEN** `config set artifacts.language "Russian language"` runs
- **THEN** exit 1 names 2 or 3 lowercase letters, the file is unchanged

#### Scenario: Artifacts in Russian
- **WHEN** the file has `artifacts.language: ru`
- **THEN** the laid-out `spec-plan` text writes the prose of the artifacts in that language, and keeps their headings, `SHALL`, `WHEN`, `THEN`, keys and paths in English, as `validate` reads them

#### Scenario: Lessons switched off
- **WHEN** the file has `lessons.write: off`
- **THEN** the laid-out global rules send a lesson to the report as `Lesson (not written): <sentence>` for this setting

#### Scenario: The mode of a plan
- **WHEN** `solo-sdd/config` has `project.stage: demo` and `solo-sdd/project.md` has `Mode: prod`
- **THEN** the laid-out `spec-plan` text takes the mode from `solo-sdd config get project.stage`, which prints `demo`; empty, or without the command or the tree, it takes the mode by section 11 of the global rules

### Requirement: Project lines as the old source
Without a file value `project.stage` and `artifacts.language` SHALL take the `Mode:` and `Language:` lines of `solo-sdd/project.md`, a final dot dropped, source `project.md`; a line value outside the allowed ones SHALL be left out, and `config get`, `list` and `describe` SHALL name it on stderr. A file value SHALL win over the line, and the global rules SHALL say so; `config set` SHALL leave `project.md` unchanged.

#### Scenario: The old line
- **WHEN** there is no file value and `solo-sdd/project.md` has `Mode: demo`
- **THEN** `config get project.stage` prints `demo` with `source: project.md`

#### Scenario: The file wins
- **WHEN** `solo-sdd/project.md` has `Mode: demo`, and `config set project.stage prod` runs
- **THEN** `config get project.stage` prints `prod` with `source: file`, `project.md` keeps its bytes

#### Scenario: A line value outside the list
- **WHEN** there is no file value and `solo-sdd/project.md` has `Mode: staging`
- **THEN** `config get project.stage` prints an empty line with `source: default`, and stderr names `Mode: staging`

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

### Requirement: Interface settings
`ui.extensions` (default `.html, .htm, .css, .scss, .sass, .less, .tsx, .jsx, .vue, .svelte`) SHALL decide which edited files count as interface for the `stop` hook and `project-init`, and `ui.widths` (default `1280, 390`) SHALL be the widths `ui-check` and `spec-plan` name for a check. An extension other than `.` and letters or digits, or a width other than a whole number from 1, SHALL be refused with exit 1, the file unchanged.

#### Scenario: Templates count as interface
- **WHEN** the file has `ui.extensions: .html, .jinja`, and the session edited `page.jinja` without a browser check
- **THEN** the stop is blocked for the interface check

#### Scenario: A width that is not a number
- **WHEN** `config set ui.widths "1280, wide"` runs
- **THEN** exit 1 names `wide` and whole numbers, the file is unchanged

### Requirement: Working copy settings
`worktree.paths`, `worktree.prepare` and `worktree.after-refresh` (text), `worktree.links` (default `node_modules, .venv`), `dispatch.shared`, `dispatch.loopback` (`off`) and `dispatch.check-timeout` (600) SHALL be read by `sdd-worktree.py`, `sdd-dispatch-plan.py` and `sdd-dispatch.py`. A `node_modules` item SHALL be linked as today (up to three levels deep), another `worktree.links` item at its path from the root. A valid `SDD_DISPATCH_TIMEOUT` SHALL win over `dispatch.check-timeout`.

#### Scenario: A prepare command from the config
- **WHEN** the file has `worktree.prepare: npm ci` and `AGENTS.md` has no "Working copy" section
- **THEN** `sdd-worktree.py setup` runs `npm ci` in the worktree and its summary line names it

#### Scenario: Another linked folder
- **WHEN** the file has `worktree.links: node_modules, vendor/bundle`, and the main folder has `vendor/bundle/` and `.venv/`
- **THEN** after `sdd-worktree.py setup` the worktree's `vendor/bundle` is a link to the main folder's, and `.venv` is not a link

#### Scenario: The variable wins
- **WHEN** the file has `dispatch.check-timeout: 900` and `SDD_DISPATCH_TIMEOUT=5`
- **THEN** a hanging check in `land-local` names `timeout after 5 s`

#### Scenario: An invalid variable
- **WHEN** the file has `dispatch.check-timeout: 2` and `SDD_DISPATCH_TIMEOUT=abc`
- **THEN** a hanging check in `land-local` names `timeout after 2 s`

### Requirement: Working copy items as the old source
Without a file value, `dispatch.limit` and each key of Working copy settings except `worktree.links` and `dispatch.check-timeout` SHALL take its `AGENTS.md` item, source `AGENTS.md`: "Paths:", "Prepare:", "After refresh:", "Shared:" (backquoted values) and "Orchestrators:" (the first number) of "Working copy"; "Loopback: needed" of "Working copy" or "Commands" as `on`. A value the key refuses SHALL not be taken and SHALL be named on stderr with `AGENTS.md:<line>`.

#### Scenario: The old item
- **WHEN** there is no file value and "Working copy" has "Shared: `CHANGELOG.md`"
- **THEN** `config get dispatch.shared` prints `CHANGELOG.md` with `source: AGENTS.md`

#### Scenario: The old limit
- **WHEN** there is no file value and "Working copy" has "Orchestrators: 4"
- **THEN** `config get dispatch.limit` prints `4` with `source: AGENTS.md`

#### Scenario: Loopback declared under Commands
- **WHEN** there is no file value and "Commands" has the item "Loopback: needed"
- **THEN** `config get dispatch.loopback` prints `on` with `source: AGENTS.md`

#### Scenario: A refused old value
- **WHEN** there is no file value and "Working copy" has "Paths: `/etc/hosts`, `docs/a.md`"
- **THEN** `config get worktree.paths` prints `docs/a.md`, and stderr names `AGENTS.md:<line>` and `/etc/hosts`

### Requirement: Attack model setting
`agents.attack-model` (default `haiku`) SHALL take one model name; the guard hook SHALL read it as the key of the `attack` role (Project models within the machine policy).

#### Scenario: The default attack model
- **WHEN** the file has no `agents.attack-model`
- **THEN** `config list` prints `agents.attack-model haiku default`

### Requirement: Analyze attackers setting
`process.analyze-attackers` SHALL take an integer of at least 0 (default `3`): the number of `Attack:` subagents of the outside `spec-analyze` run, `0` for one `Analyze:` subagent. `spec-plan` and `spec-next` SHALL read it.

#### Scenario: The default
- **WHEN** the file has no `process.analyze-attackers`
- **THEN** `config list` prints `process.analyze-attackers 3 default`

#### Scenario: A negative value
- **WHEN** `config set process.analyze-attackers -1` runs
- **THEN** exit 1 with `process.analyze-attackers takes a whole number from 0`, the file is unchanged

### Requirement: Default only without the command or the tree
A skill or algorithm text that says when a setting read through `solo-sdd config get` takes its default SHALL name only a missing `solo-sdd` command or a missing `solo-sdd/` tree. After any other failed call the step SHALL stop and the report SHALL quote the command's error. This holds for `ui.widths` in `ui-check`, `spec-plan` and `ALGORITHM.md`, for `project.stage` in `spec-plan`, and for `ui.extensions` and `dispatch.limit` in `project-init`.

#### Scenario: A broken settings file
- **WHEN** `ui-check` reads `ui.widths` and `solo-sdd config get ui.widths` exits 1 with `solo-sdd/config:1: …`
- **THEN** the laid-out text stops the step and has the report quote that error, and does not use `1280, 390`

#### Scenario: No tree
- **WHEN** `ui-check` runs in a project without a `solo-sdd/` tree, or without the `solo-sdd` command
- **THEN** the laid-out text uses the default `1280, 390`

### Requirement: Light count after a failed call
The command by which `spec-plan`, `report` and `work-status` count light commits SHALL count by `light:` when the `solo-sdd` command or the `solo-sdd/` tree is missing. After any other failed read of `commit.light-prefix` it SHALL print `commit.light-prefix not read: <error>` on stderr, list no commit and exit with a code other than 0; `report` and `work-status` SHALL then give the error in place of the count, and `spec-plan` SHALL stop at its light path step, creating no change.

#### Scenario: A broken settings file in the count
- **WHEN** `solo-sdd/config` does not parse, the log has the commit `light: old`, and the count command of `report` runs
- **THEN** stdout is empty, stderr has `commit.light-prefix not read: solo-sdd/config:1:` with the reason, and the exit code is not 0

#### Scenario: A plan after a failed count
- **WHEN** the count command of `spec-plan` exits with a code other than 0
- **THEN** the laid-out text stops the step with the error quoted in the report and creates no change, so an item a light commit already closed gets no second change

#### Scenario: The count without a tree
- **WHEN** the project has no `solo-sdd/` tree and the log has the commit `light: old`
- **THEN** the count command lists `light: old`

### Requirement: Project folder of the ignore command
The project folder of `solo-sdd ignore` SHALL be the folder of the nearest `solo-sdd/` tree upward from where it runs, as for `solo-sdd config`; the repository root when there is no tree or the tree lies outside the repository. `git.ignore` SHALL be read there; its items and the printed tracked paths count from that folder, printed `.gitignore` names from the repository root. Run from another folder, it SHALL also print, with a tracked path, the folder to run `git rm` in.

#### Scenario: A tree in a subfolder
- **WHEN** the tree sits in `app/` of the repository, `app/solo-sdd/config` has `git.ignore: docs/waiting.md`, git tracks `app/docs/waiting.md` and `docs/waiting.md`, and `solo-sdd ignore --write` runs in `app/`
- **THEN** the block of `app/.gitignore` has the one line `docs/waiting.md`, the output names `git rm --cached -r -- docs/waiting.md` once, the root `.gitignore` is unchanged

#### Scenario: A root rule already hides it
- **WHEN** the tree sits in `app/`, `app/solo-sdd/config` has `git.ignore: *.log, notes/`, the root `.gitignore` has `*.log`, and `solo-sdd ignore --write` runs in `app/`
- **THEN** the block of `app/.gitignore` has `notes/` and no `*.log`

#### Scenario: A tree outside the repository
- **WHEN** the repository `inner/` without a tree lies in a project whose `solo-sdd/config` has `git.ignore: notes/`, and `solo-sdd ignore` runs in `inner/`
- **THEN** it lists the default items, not `notes/`

#### Scenario: Run from another folder
- **WHEN** the tree sits in `app/` with `git.ignore: docs/waiting.md`, git tracks `app/docs/waiting.md`, and `solo-sdd ignore` runs in `app/docs/`
- **THEN** besides `git rm --cached -r -- docs/waiting.md` the output has `run git rm in` with the path of `app/`; run in `app/` it has no such line

### Requirement: Escaped setting output
`solo-sdd config` SHALL print no unprintable character raw, the ends of its own output lines aside: in what `list`, `get`, `describe`, `set` and `unset` print, errors included, it SHALL stand as an escape (`\x1b` for ESC), the form the settings screen uses; in `list --json` as the JSON escape, so the parsed value is the value of the file. A printable value SHALL be printed as it is, a refused one cut (A refused value is shown short and escaped).

#### Scenario: An escape character in a value
- **WHEN** `AGENTS.md` has the item `PR title: main`, directly followed by an ESC character and `x`, under `## Delivery`, and `solo-sdd/config` does not set `delivery.pr-title`
- **THEN** `config list`, `config get delivery.pr-title` and `config describe delivery.pr-title` print `main\x1bx`, `config list --json` has `main\u001bx`, and no output holds the ESC character

### Requirement: Settings file writes
A command about to change `solo-sdd/config` (`config set` and `unset`, `integrations enable` and `disable`, the settings screen, `init`) SHALL refuse one that is a symlink, wherever it leads, before it changes any file, naming the link: exit 1, on the screen a message. It SHALL replace the file atomically: a write that fails SHALL leave the old bytes and no temporary file.

#### Scenario: A symlinked settings file
- **WHEN** `solo-sdd/config` is a symlink, dangling or to a file, and `config set dispatch.limit 3`, `integrations disable antislop`, `init --reconfigure --team` or a save on the settings screen runs
- **THEN** the write is refused naming `solo-sdd/config is a symlink`, the link and its target are as before, a dangling target is not created, `AGENTS.md` is unchanged

#### Scenario: A symlink and nothing to change
- **WHEN** `solo-sdd/config` is a symlink to a valid file that is no other file `init` lays out or changes, and `init --yes` runs without `--reconfigure`, or it is a symlink to any valid file and `config set` gives the value the file has
- **THEN** exit 0, the link and its target are as before

#### Scenario: A failed write
- **WHEN** the replacement of `solo-sdd/config` fails in `config set`
- **THEN** exit 1 with `cannot write solo-sdd/config`, the file has its old bytes, `solo-sdd/` holds no other new file

### Requirement: A refused value is shown short and escaped
Every message about a refused line or value of `solo-sdd/config`, `AGENTS.md` or `solo-sdd/project.md`, of the package and of the scripts in `global/`, SHALL hold at most the first 200 characters of that text, counted before escaping, then `...` when it was cut, with every non-printable character escaped in the form of the settings screen. No refused line or value SHALL end a command with a traceback, nor an `AGENTS.md` that is not UTF-8 `migrate-agents`.

#### Scenario: A control character in a script's message
- **WHEN** `solo-sdd/config` has the line `bad<ESC>[31mline`, and `sdd-pr.py merge` reads the settings
- **THEN** it exits 1 and its output holds `bad\x1b[31mline` as text and no ESC character

#### Scenario: A long refused value
- **WHEN** `integrations:` holds a refused value of 40,000 characters
- **THEN** the message shows its first 200 characters and then `...`, and the SessionStart context of a session started after a hook logged that refusal holds the last line of the project's short `AGENTS.md`

#### Scenario: AGENTS.md that is not UTF-8
- **WHEN** `solo-sdd migrate-agents` runs where `AGENTS.md` holds the byte 0xFF
- **THEN** it prints one line that names `AGENTS.md` and `UTF-8`, exits 1, and the file keeps its bytes

#### Scenario: Two values of a branch name at init
- **WHEN** `solo-sdd init --yes` gets `--set delivery.base=` twice, first with `m` and 40,000 letters, then with `b`
- **THEN** it prints `delivery.base given twice`, the first 200 characters of the first value, `...` and `b`; with an ESC after the `m` the first value is refused by itself, cut and escaped

### Requirement: A long name with no folder in the session context
The session context SHALL show a name in `integrations` with no folder cut as a refused value is (A refused value is shown short and escaped).

#### Scenario: A long name with no folder
- **WHEN** `integrations:` holds an allowed name of 40,000 letters with no folder, and a session starts
- **THEN** the context names its first 200 characters and then `...`, and holds the last line of the project's short `AGENTS.md`

### Requirement: A long number is refused
A whole number of a setting, alone or an item of a list, with more than 9 digits, leading zeros not counted, SHALL be refused before it is converted, and the message SHALL name the limit of 9 digits.

#### Scenario: A number of 10 digits
- **WHEN** `solo-sdd config set dispatch.limit 1000000000` runs
- **THEN** it prints that the key takes a number, exits 1, the file is unchanged

#### Scenario: A number of 5,000 digits
- **WHEN** `solo-sdd config set dispatch.limit` gets 5,000 digits on Python 3.11 or later
- **THEN** it prints that the key takes a number, exits 1, no traceback

#### Scenario: A long number in a list
- **WHEN** `solo-sdd config set ui.widths` gets `390, 1000000000`, or `390,` and 5,000 digits
- **THEN** it prints that the key takes numbers, exits 1, no traceback, the file is unchanged

#### Scenario: Leading zeros
- **WHEN** `solo-sdd config set dispatch.limit` gets 5,000 zeros and then `3`, on any Python
- **THEN** it writes `dispatch.limit: 3`

### Requirement: Unprintable characters in names and paths
A value of a branch name, path or path list key that holds a character `str.isprintable` calls unprintable SHALL be refused as a wrong value: by `config set`, on the settings screen and, as a broken line with its number, by every reader of `solo-sdd/config`. The message shows the character as its escape; for a line separator or text that is not UTF-8 it names that reason too, as Config command requires.

#### Scenario: A NUL in the base branch
- **WHEN** `solo-sdd/config` holds `delivery.base: ma\x00in` with a real NUL, and `config get delivery.base`, `review-rules` or `sdd-pr.py merge` reads it
- **THEN** exit 1 with a line that has `solo-sdd/config:1:` and shows `ma\x00in`, no traceback, no merge request

#### Scenario: A NUL in a checklist file
- **WHEN** the config holds `checklist.x.file: a\x00b.md` with a real NUL
- **THEN** the same refusal names `checklist.x.file`

#### Scenario: An escape character in the ignore list
- **WHEN** the config holds `git.ignore: build\x1b[31mx` with a real ESC, and `solo-sdd ignore` runs
- **THEN** exit 1, the output has no ESC byte, `.gitignore` is unchanged

#### Scenario: An escape character on the way in
- **WHEN** `config set delivery.base` gets `main`, an ESC and `x`
- **THEN** exit 1, the value is shown as `main\x1bx`, and the file is unchanged

#### Scenario: An escape character on the settings screen
- **WHEN** the `Owner only:` item of `AGENTS.md` holds `a`, an ESC and `b`, and the person opens `delivery.owner-only` on the settings screen and presses Enter on that value
- **THEN** a message names the key and shows `a\x1bb`, and there is no unsaved edit

#### Scenario: A line separator in a branch name
- **WHEN** `config set delivery.base` gets `main`, a vertical tab and `x`
- **THEN** exit 1, the message names the key and `line separator` and shows `main\x0bx`, and the file is unchanged

#### Scenario: Accented letters
- **WHEN** `config set worktree.paths "docs/caf\u00e9.md, docs/cafe\u0301.md"` runs with the letters themselves
- **THEN** exit 0 and `config get worktree.paths` prints both paths

### Requirement: Long runs of asterisks in the ignore list
The check of a `git.ignore` item against the process paths SHALL take a run of asterisks inside a name as one and consecutive `**` parts as one, as git matches them, so its time does not grow with the length of the run, a run of `*?` pairs included. The item SHALL be kept and written as the owner spelled it.

#### Scenario: Forty asterisks
- **WHEN** the config holds `git.ignore: ` with 40 asterisks and an `x`, and `config get git.ignore` runs
- **THEN** it prints the item unchanged and exits 0 with at most 1 s more CPU time than the same command with `git.ignore: *x`

#### Scenario: Forty double-asterisk parts
- **WHEN** the item is `**/` 40 times and then `x`
- **THEN** the same

#### Scenario: Pairs against a long name
- **WHEN** an open change has a name of 40 letters `n`, and `config set git.ignore` gets `*?` 10 times and then `x`
- **THEN** exit 0 with at most 1 s more CPU time than the same command with `*x`

#### Scenario: A long run that hides the rules
- **WHEN** `config set git.ignore` gets 40 asterisks and `.md`
- **THEN** exit 1 names the item and `AGENTS.md`, as for `*.md`

### Requirement: A settings file that is not UTF-8
Every reader of `solo-sdd/config` SHALL refuse a file that is not UTF-8 with the message `solo-sdd/config: not UTF-8` in place of the decoder's text; a command exits 1 and writes nothing, the settings screen opens read-only as for a broken line, a hook uses the defaults and writes that message to `~/.claude/hook-state/errors.log`. Only `sdd-worktree.py remove` names it and goes on (Kept list without settings).

#### Scenario: Two wrong bytes
- **WHEN** the config holds `delivery.base: ` and the bytes ff fe, and `config list`, `config get delivery.base`, `config set mode team`, `ignore --write`, `validate --all`, `init --yes`, `review-rules` or `sdd-pr.py merge` runs
- **THEN** each exits 1 with a line that has `solo-sdd/config` and `not UTF-8` and no `codec`, and no file changes

#### Scenario: A project without its tree
- **WHEN** the same config is the only file of `solo-sdd/`, and `init --yes` runs
- **THEN** it exits 1 with one line, that message and `nothing written`, before the first write: no other file or folder appears

#### Scenario: The settings screen
- **WHEN** the settings screen opens on the same config
- **THEN** it shows `solo-sdd/config: not UTF-8`, and Enter edits nothing

#### Scenario: The file breaks while the screen is open
- **WHEN** the settings screen holds an unsaved edit, the config on disk gets the bytes ff fe, and the person saves
- **THEN** the message has `solo-sdd/config: not UTF-8` and `nothing written` in place of the change on disk, the edit stays, the file keeps its bytes

#### Scenario: A hook
- **WHEN** the same config lies in a project and the `stop` hook runs there
- **THEN** the hook uses the defaults, and `errors.log` gets a line with `solo-sdd/config: not UTF-8`

### Requirement: Named classes in the ignore list
The check of a `git.ignore` item against the process paths SHALL end a `[...]` class where git does: a `[:name:]` inside it (not one whose `[` ends a range, as in `[a-[:x:]`) and a `]` right after `[`, `[!` or `[^` do not close it, and a `/` inside it does not split the item. The class SHALL count as any one character, so the check refuses every item that hides a process path in git. A `[` that no `]` closes SHALL match nothing, as in git.

#### Scenario: A named class
- **WHEN** `config set git.ignore '[[:upper:]]GENTS.md'` runs, or the item is `[![:digit:]]GENTS.md`, `[a-c[:upper:]]GENTS.md`, `[A-[:x:]GENTS.md` or `solo[[:punct:]]sdd`
- **THEN** exit 1 names the item and the path it hides, the file is unchanged

#### Scenario: An escaped bracket in a class
- **WHEN** `config set git.ignore '[\]A]GENTS.md'` runs
- **THEN** exit 1 names the item among the paths that may not hold `\`, the file is unchanged

#### Scenario: A slash in a class
- **WHEN** `config set git.ignore 'solo[/-]sdd'` or `'[[:upper:]/]GENTS.md'` runs
- **THEN** exit 1 names the item and the path it hides

#### Scenario: Many brackets
- **WHEN** the item is 40 `[` and an `x`
- **THEN** exit 0 with at most 1 s more CPU time than the same command with `*x`

#### Scenario: A class in another name
- **WHEN** `config set git.ignore 'build[[:digit:]]'` runs
- **THEN** exit 0

#### Scenario: A class that never ends
- **WHEN** `config set git.ignore '[[:upper:GENTS.md'` runs, or the item is `*[`
- **THEN** exit 0, and `git check-ignore` with that line hides neither `AGENTS.md` nor `solo-sdd/config`
