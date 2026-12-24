## ADDED Requirements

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
- **WHEN** the main folder's `AGENTS.md` cannot be read, and the PR changes `AGENTS.md`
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

### Requirement: Owner check right before the transfer
After the merge and before `sdd-worktree.py transport`, `land` and `land-local` SHALL check the files the transfer would now carry or conflict on against the owner-only patterns, `solo-sdd/config` and the "Owner only:" item. A match or a failed check carries nothing: `land` gives code 7 "merged, not finished: transport", `land-local` undoes the merge and gives code 8, or 1 for a failed check. `land --after-merge`, the step a person runs after merging, carries the files and names them.

#### Scenario: The change widens the transfer
- **WHEN** `delivery.owner-only` names `notes/**`, `notes/` is ignored, the branch adds "Paths: `notes`" to "Working copy" of a tracked `AGENTS.md`, and WORKTREE holds `notes/new.md`
- **THEN** `land-local` gives code 8 naming `notes/new.md`, the main branch on its previous commit; `land` gives code 7 naming it; the main folder has no `notes/new.md`

#### Scenario: The settings file ignored on one side only
- **WHEN** main holds no `solo-sdd/config` and does not ignore it, and WORKTREE ignores its own `solo-sdd/config`
- **THEN** `land-local` gives code 8 naming `solo-sdd/config`, nothing is carried: the check asks what the transfer carries, not what main ignores

#### Scenario: A settings file main tracks
- **WHEN** main tracks `solo-sdd/config`, and WORKTREE holds an ignored copy of it that the transfer would carry
- **THEN** the check before the merge leaves it out and this one decides: `land-local` gives code 8 with the merge undone (under `delivery.local-merge: rebase` code 1 by Rebase keeps worktree ignored files), `land` code 7

#### Scenario: land of a merged PR
- **WHEN** the PR is already merged, and WORKTREE changed the ignored `notes/plan.md` under `delivery.owner-only: notes/**`
- **THEN** `land` with a merge method gives code 7 "transport waits for the owner: notes/plan.md", nothing is carried; `land --after-merge` gives code 0, carries the file and prints "transport carries owner paths: notes/plan.md"
