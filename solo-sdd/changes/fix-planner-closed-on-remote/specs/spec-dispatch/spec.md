## ADDED Requirements

### Requirement: Change closed on the remote
In `pr` mode with a remote `origin`, `sdd-dispatch-plan.py` SHALL NOT issue a change whose folder the local commit has, `origin/<main>` lacks, and no local commit absent there touched: it SHALL print it in `waiting:` with the reason `closed on origin/<main>: update the local branch`, right after `not pushed`. `<main>` is that of Unpushed change artifacts. The dispatcher's report SHALL ask to pull it.

#### Scenario: Archived and merged, not pulled
- **WHEN** `origin/main` archived `add-x` and removed its folder, and the main folder has only fetched
- **THEN** `add-x` is in `waiting:` with that reason; after the pull it is in neither list

#### Scenario: An archive outside git
- **WHEN** the same, and git ignores `solo-sdd/changes/archive/`
- **THEN** the same reason: the removed folder decides, not the archive

#### Scenario: A dependant
- **WHEN** `add-y` depends on `add-x` of the first scenario
- **THEN** `add-y` waits with `depends on add-x`

#### Scenario: Edited here after the removal
- **WHEN** `origin/main` removed the folder, and the local branch has a new commit on it
- **THEN** the reason is `not pushed`

#### Scenario: Local mode or an ignored tree
- **WHEN** `delivery.mode` is `local`, there is no `origin`, or git ignores `solo-sdd/`
- **THEN** the change is issued as before

## MODIFIED Requirements

### Requirement: Unpushed change artifacts
In `pr` mode with a remote `origin`, `sdd-dispatch-plan.py` SHALL NOT issue a change whose folder has local commits `origin/<main>` lacks and a text other than there, and SHALL print it in `waiting:` with the reason `not pushed`, after `not committed` and before the dependency reasons. `<main>` is `delivery.base`, else the branch of `origin/HEAD`, else the current branch; a missing `origin/<main>` counts as not pushed.

#### Scenario: Committed but not pushed
- **WHEN** `delivery.mode` is `pr`, and the folder of change `a` is committed to local `main` but not pushed
- **THEN** `a` is in `waiting:` with the reason `not pushed`; after the push it is in `launch:`

#### Scenario: Pushed under another commit
- **WHEN** the folder reached `origin/main` by a squash merge, and local `main` holds the same folder text in its own commit
- **THEN** the change is issued

#### Scenario: The remote is ahead
- **WHEN** `origin/main` holds a newer commit of the folder and still has the folder, and local `main` has no commit of its own on it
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
