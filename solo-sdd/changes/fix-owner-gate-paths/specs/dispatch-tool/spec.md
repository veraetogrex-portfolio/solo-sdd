## MODIFIED Requirements

### Requirement: Owner-only paths in local land
Before the merge `sdd-dispatch.py land-local` SHALL check the files of the branch `change/<id>` against the main branch with the "owner only" paths by the same rules as the requirement Owner-only paths gate of the capability `pr-tool`. The WORKTREE `AGENTS.md` item and the files `transport` would carry or conflict on are checked too: the transfer brings them into main. A match gives code 8 "waits for the owner: <paths>", the merge does not start, the worktree and branch are in place.

#### Scenario: A hook in local mode
- **WHEN** "Delivery" has "Owner only: `global/*.py`", and the change branch changes `global/work_hooks.py`
- **THEN** code 8 with this path, the main branch is unchanged

#### Scenario: The item in AGENTS.md outside git
- **WHEN** `AGENTS.md` is ignored by git, and in WORKTREE a path is removed from the "Owner only:" item
- **THEN** code 8, the merge and the transfer do not start

#### Scenario: A transported owner-only path
- **WHEN** `delivery.owner-only` names `notes/**`, `notes/` is ignored and in `worktree.paths`, and WORKTREE changed `notes/plan.md`
- **THEN** `land-local` gives code 8 naming `notes/plan.md`, the merge does not start
