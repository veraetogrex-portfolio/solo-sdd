## ADDED Requirements

### Requirement: Unpushed change artifacts
In `pr` mode with a remote `origin`, `sdd-dispatch-plan.py` SHALL NOT issue a change whose folder has local commits `origin/<main>` lacks and a text other than there, and SHALL print it in `waiting:` with the reason `not pushed`, after `not committed` and before the dependency reasons. `<main>` is `delivery.base`, else the branch of `origin/HEAD`, else the current branch; a missing `origin/<main>` counts as not pushed.

#### Scenario: Committed but not pushed
- **WHEN** `delivery.mode` is `pr`, and the folder of change `a` is committed to local `main` but not pushed
- **THEN** `a` is in `waiting:` with the reason `not pushed`; after the push it is in `launch:`

#### Scenario: Pushed under another commit
- **WHEN** the folder reached `origin/main` by a squash merge, and local `main` holds the same folder text in its own commit
- **THEN** the change is issued

#### Scenario: The remote is ahead
- **WHEN** `origin/main` holds a newer commit of the folder, and local `main` has no commit of its own on it
- **THEN** the change is issued

#### Scenario: A delivery base
- **WHEN** `delivery.base` is `develop`, and the folder is on `origin/main` but not on `origin/develop`
- **THEN** the reason is `not pushed`

#### Scenario: The default branch of the remote
- **WHEN** `delivery.base` is not set, `origin/HEAD` names `main`, the main folder is on branch `work`, and the change is committed and pushed only on `work`
- **THEN** the reason is `not pushed`

#### Scenario: No main branch on the remote
- **WHEN** `origin/<main>` does not exist, or there is no `<main>` because `HEAD` is detached and `origin/HEAD` is missing
- **THEN** the reason is `not pushed`

#### Scenario: No remote or local mode
- **WHEN** the repository has no remote `origin`, or `delivery.mode` is `local`
- **THEN** no push check runs, and a committed change is issued

#### Scenario: Ignored artifacts in pr mode
- **WHEN** `solo-sdd/` is ignored by git, `delivery.mode` is `pr`, and `origin/<main>` exists
- **THEN** changes are issued, the report holds the line "Artifacts outside git: solo-sdd/"

#### Scenario: What the dispatcher tells the owner
- **WHEN** a change still waits as `not pushed` at the end of the run
- **THEN** the dispatcher's report asks to push the change folder to the main branch of `origin`, or, when the remote has a newer version of it, to update the local branch

#### Scenario: Refs before the plan
- **WHEN** the dispatcher recalculates the plan in `pr` mode
- **THEN** it runs `git fetch` in the main folder first, so a folder merged on the remote does not wait as `not pushed`; when the fetch fails, the plan still runs on the old refs and the report names the failed fetch with its error

### Requirement: Unreadable git state
When a git call `sdd-dispatch-plan.py` makes fails, a change whose state it was to give SHALL wait with the reason `git failed: git <subcommand>` and SHALL NOT be issued. This reason SHALL take precedence over every other waiting reason; of several failed calls it names the first in the order `branch`, `worktree`, `status`, the push check, `check-ignore`. An exit code git documents as a plain "no" (no ignored path, no such ref, a difference found) is not a failure.

#### Scenario: Dubious ownership
- **WHEN** every git call fails with `fatal: detected dubious ownership`
- **THEN** the plan exits 0 with `launch: none`, and every change that is not running or waiting for merge has the reason `git failed: git branch`

#### Scenario: One call fails
- **WHEN** only `git status` fails
- **THEN** the reason is `git failed: git status`, also for a change with a `CLAIM`

#### Scenario: The ignored paths cannot be read
- **WHEN** only `git check-ignore` exits 128
- **THEN** every change waits with the reason `git failed: git check-ignore`; exit 1 means that nothing is ignored, and the changes are issued

#### Scenario: The worktree list cannot be read
- **WHEN** only `git worktree list` fails
- **THEN** every change waits with the reason `git failed: git worktree`: any of them could have a worktree

#### Scenario: What the dispatcher tells the owner about git
- **WHEN** a change still waits as `git failed: git status` at the end of the run
- **THEN** the dispatcher's report names the command and asks to fix the repository
