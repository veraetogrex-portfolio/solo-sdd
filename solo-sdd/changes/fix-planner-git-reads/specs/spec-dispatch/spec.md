## MODIFIED Requirements

### Requirement: Uncommitted change artifacts
If `solo-sdd/changes` in the main folder is not ignored by git, `sdd-dispatch-plan.py` SHALL NOT issue a change whose folder has untracked or uncommitted files, and SHALL print it in `waiting:` with the reason `not committed`: a worktree from a commit will not see it. The reasons `CLAIM`, `WAITING` and `not merged` SHALL take precedence: the `CLAIM` file itself lies in the folder uncommitted.

#### Scenario: The change is not committed
- **WHEN** `solo-sdd/changes/a/` is not tracked by git, and `solo-sdd/` is not ignored
- **THEN** `a` is in the `waiting:` line with the reason "not committed", the orchestrator is not launched

#### Scenario: The change is changed after the commit
- **WHEN** `tasks.md` of the committed change `a` is changed and not committed
- **THEN** `a` is in the `waiting:` line with the reason "not committed"

#### Scenario: A taken change
- **WHEN** folder `a` is not committed and holds a `CLAIM`
- **THEN** `a` is in the `waiting:` line with the reason `CLAIM`

#### Scenario: Specs are ignored
- **WHEN** `solo-sdd/` is ignored by git in the project
- **THEN** changes are issued as before, the report holds the line "Artifacts outside git: solo-sdd/"

#### Scenario: Only the rules are ignored
- **WHEN** `AGENTS.md` is ignored, `solo-sdd/` is not, folder `a` is not committed
- **THEN** `a` waits with the reason "not committed", the report holds the line "Artifacts outside git: AGENTS.md"

#### Scenario: Why an uncommitted change is not issued
- **WHEN** a change has uncommitted files
- **THEN** a worktree from a commit will not see it, so the change waits; `CLAIM` is more important, because the `CLAIM` file itself lies in the folder uncommitted

#### Scenario: Not pushed in pr mode
- **WHEN** `delivery.mode` is `pr`, and the change folder is committed to local `main` but not pushed
- **THEN** the change is in `waiting:` with the reason `not pushed`

#### Scenario: A failed git call
- **WHEN** `git` fails with `fatal: detected dubious ownership` while the plan reads a change's branch or folder state
- **THEN** the change is in `waiting:` with the reason `git failed: <command>`, and no change is issued on that reading
