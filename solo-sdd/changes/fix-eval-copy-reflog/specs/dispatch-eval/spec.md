## ADDED Requirements

### Requirement: Replay copy without the later history
A replay copy as `build_copy` leaves it, before `prepare`, SHALL hold no git object that is not reachable from the base commit of the replayed change, and no ref or reflog entry that names a commit other than the base commit and its ancestors.

#### Scenario: The reflog
- **WHEN** a copy is built for a change whose oracle commit is the tip of main, and `git log -g --all --format=%H` runs in it
- **THEN** each printed hash is in `git rev-list <base>` of the project

#### Scenario: The objects
- **WHEN** `git cat-file --batch-all-objects --batch-check` lists the commits, trees and blobs of the copy
- **THEN** each of them is in `git rev-list --objects <base>` of the project

#### Scenario: The base history
- **WHEN** `git log --format=%H` runs in the copy
- **THEN** it prints the same hashes as `git log --format=%H <base>` in the project, a shallow project and a partial clone with a reachable remote included

## MODIFIED Requirements

### Requirement: Replay copy per change
`sdd-eval.py setup <set> --config <file> --out <folder>` SHALL create a separate project copy for every change: a git repository of its own with the history of the change base only, without a remote and tags, in `<folder>/<id>`, carry over the project documents and the change state before code, then run `prepare`. An existing copy folder gives code 2. Two `setup` runs with one set and configuration SHALL give the same `HEAD` and tree hash of `solo-sdd/` in every copy.

#### Scenario: What goes into a copy
- **WHEN** `setup` created a change copy
- **THEN** it got: `CLAUDE.md` and the top-level files of `solo-sdd/` (`project.md` and others); the main folder's `AGENTS.md`, where the "Delivery" section lines are replaced with "Mode: local", the "Working copy" section with the configuration lines, and `Orchestrators:` with 1; the main folder's `solo-sdd/specs` without the requirements this change added (`ADDED`), and a capability without remaining requirements is deleted; the folders of the direct dependencies from the change's `Depends On` in `solo-sdd/changes/archive/` (other archived changes do not get into the copy); the change folder from the archive in `solo-sdd/changes/<id>` in the state before code (all tasks unchecked, in `verification.md` the sections `Result`, `Not Verified` and `Decisions Without Owner` empty, no `CLAIM` and `WAITING`); other git-ignored documents of the main folder (`docs/*`)

#### Scenario: The copy mark and the output
- **WHEN** the copy is prepared
- **THEN** `<folder>/<id>/.sdd-eval` (JSON, excluded from git through `info/exclude`) records the configuration name, `id`, `oracle`, `project`, the `spec after the change` lines, `answers` and `oracle_prepare`: `run` reads them before the launch; the setup record `<folder>/runs/<id>.setup.json`, outside the copy and written together with `.sdd-eval` before `prepare`, holds what `metrics` and `compare` read: `oracle`, `project`, `main` (the main branch), `tests`, `oracle_prepare`, `spec_notes` (the `spec after the change` lines) and `test_command`, the test command of the copy's `AGENTS.md` (`null` when it has none); `setup` prints the line `<id> <HEAD> <solo-sdd hash>`

#### Scenario: A repeated setup
- **WHEN** `setup` runs twice on one set and configuration into different folders
- **THEN** copies of the same name have the same `git rev-parse HEAD` and tree hash of `solo-sdd/`

#### Scenario: The delta changes an existing requirement
- **WHEN** the change delta has `MODIFIED`, `REMOVED` or `RENAMED`
- **THEN** the spec in the copy stays as in the main folder, `setup` prints the line `spec after the change: <id> <requirement>`, and the same line gets into the `compare` report

#### Scenario: The preparation failed
- **WHEN** `prepare` in a copy ended with non-zero
- **THEN** `setup` names the change and the last output lines and ends with code 3, the other copies stay

#### Scenario: The archive is in git
- **WHEN** the project tracks `solo-sdd/changes/`, archive included, and `setup` copies a change without dependencies
- **THEN** the working tree of the copy, and of a worktree made from it, has no archived change and no open change but its own, also under the `openspec/` a base from before the import tracks; `git log --all` of the copy names no commit after the base; `git status --short` lists no deletion of another change's folder; `git add -A` in the copy takes a new archive folder

#### Scenario: A tracked dependency
- **WHEN** the project tracks `solo-sdd/changes/` with several archived changes, and the change names one of them in `Depends On`
- **THEN** the copy's archive holds that one folder only
