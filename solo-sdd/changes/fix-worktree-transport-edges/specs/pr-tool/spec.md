## ADDED Requirements

### Requirement: Worktree script messages
When `sdd-worktree.py refresh`, run by `sdd-pr.py ship`, or `transport` or `remove`, run by `land`, ends with code 0, `sdd-pr.py` SHALL print the script's stderr to its own stderr, where the caller of `ship` and `land` reads it.

#### Scenario: A symlink skipped in land
- **WHEN** `transport` in `land` skips a symlinked artifact and ends with code 0
- **THEN** `land` ends with code 0, its stderr names the artifact, its stdout has the `not transported:` line

#### Scenario: A symlink skipped in ship
- **WHEN** `refresh` in `ship` skips a symlinked artifact and ends with code 0
- **THEN** stderr of `ship` names the artifact

## MODIFIED Requirements

### Requirement: Owner check of the head item and carried files
One function of `global/sdd_pr.py` SHALL hold the owner check of `merge`, `land` and `land-local`. When the changed files name `AGENTS.md`, old names too, it compares the head commit's "Owner only:" item (none if renamed away) with the main folder's; with WORKTREE it checks the files `transport` would carry or conflict on. A difference or a match gives code 8; an unfetchable head copy, a failed transport plan or a path with a `..` part or a line break gives code 1.

#### Scenario: A renamed Delivery heading
- **WHEN** the main folder's `AGENTS.md` sets "Owner only:" under `## Delivery`, and the PR renames that heading
- **THEN** `merge` gives code 8 naming `AGENTS.md`, no merge request

#### Scenario: A heading added above the item
- **WHEN** the PR adds a `## Notes` heading between `## Delivery` and its "Owner only:" item
- **THEN** `merge` gives code 8 naming `AGENTS.md`, no merge request

#### Scenario: A renamed AGENTS.md
- **WHEN** the main folder's `AGENTS.md` sets "Owner only:" under `## Delivery`, and the PR renames `AGENTS.md` to `old/AGENTS.md`
- **THEN** `merge` gives code 8 naming `AGENTS.md`, no merge request

#### Scenario: The head AGENTS.md cannot be fetched
- **WHEN** the PR changes `AGENTS.md`, and reading it at the head commit fails with anything but "not found" (for `land-local`: `git ls-tree` of the branch fails)
- **THEN** code 1, no merge request, the PR open

#### Scenario: The main AGENTS.md is unreadable
- **WHEN** the main folder's `AGENTS.md` is not UTF-8, or cannot be opened while `merge` runs without a WORKTREE, and the PR changes `AGENTS.md`
- **THEN** the item comparison is skipped (the main item is dropped), the other paths are still checked: a green PR without other owner paths merges

#### Scenario: A head AGENTS.md that is not UTF-8
- **WHEN** the main folder's `AGENTS.md` sets "Owner only:", and the head's `AGENTS.md` holds bytes that are not UTF-8 in that item
- **THEN** the copy is read with replacement characters, the item differs and `merge` gives code 8 naming `AGENTS.md`

#### Scenario: A hostile path in the file list
- **WHEN** the PR file list holds `docs/../global/x.py` or a name with a line break
- **THEN** code 1 naming the unsafe path, no merge request, the PR open

#### Scenario: A transported owner-only path
- **WHEN** `delivery.owner-only` names `notes/**`, `notes/` is ignored and in `worktree.paths`, and WORKTREE changed `notes/plan.md`
- **THEN** `land` gives code 8 naming `notes/plan.md`, nothing is merged or carried

#### Scenario: The transport plan fails
- **WHEN** computing what `transport` would carry raises (a failing `git check-ignore` in WORKTREE)
- **THEN** `land` gives code 1, no merge request, the PR open

#### Scenario: An unopenable main AGENTS.md with a WORKTREE
- **WHEN** the main folder's `AGENTS.md` is ignored by git, exists but cannot be opened, `delivery.merge-by` is `agent`, and `land` of an open PR or `land-local` runs
- **THEN** the transport plan fails: code 1 naming `AGENTS.md`, no merge request, nothing is merged or carried
