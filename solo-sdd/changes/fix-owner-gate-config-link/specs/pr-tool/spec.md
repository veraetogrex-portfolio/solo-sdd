## ADDED Requirements

### Requirement: Settings file reached through a link
When `solo-sdd/config` of the main folder is a link or lies under one, the owner checks of `merge`, `land` and `land-local`, the one right before the transfer included, SHALL take each path inside the main folder it is read through (every link of the chain, a linked folder and the file at the end) for the settings file: a changed or carried file of that path gives code 8 naming it (code 7 for the transfer of a merged PR). A path outside the main folder SHALL give no hit and no traceback.

#### Scenario: The target of a linked config
- **WHEN** the main `solo-sdd/config` is a link to `../docs/settings`, and the change edits `docs/settings`
- **THEN** `merge`, `land` and `land-local` give code 8 naming `docs/settings`, nothing is merged

#### Scenario: A target that does not exist yet
- **WHEN** the main `solo-sdd/config` is a link to `../docs/settings`, no such file exists, and the change adds it
- **THEN** code 8 names `docs/settings`

#### Scenario: A chain and a linked folder
- **WHEN** `solo-sdd/config` leads to `docs/a`, `docs/a` is a link to `../set/b`, or the folder `solo-sdd` is a link to `process`, and the change edits a link of the way, `set/b` or `process/config`, also in another letter case
- **THEN** code 8 names the changed path

#### Scenario: The way replaced or removed
- **WHEN** the same links, and the change deletes `set/b`, makes it a folder, or puts a link in place of the folder `set`
- **THEN** code 8 names the changed path

#### Scenario: A folder the link leaves
- **WHEN** the main `solo-sdd/config` is a link to `../docs/../settings`, and the change puts a link in place of the folder `docs`, removes its last file or adds its first one
- **THEN** code 8 names the changed path; another edit inside `docs` is no hit

#### Scenario: A carried target
- **WHEN** git ignores `docs/settings`, `worktree.paths` names `docs/`, and WORKTREE changed `docs/settings`
- **THEN** `land` and `land-local` give code 8 naming `docs/settings` before the merge, `land` of a merged PR with a merge method code 7, nothing is carried; `land --after-merge` carries and names it

#### Scenario: A link out of the folder
- **WHEN** the main `solo-sdd/config` is a link to a file outside the main folder, and the change edits `README.md`
- **THEN** the change merges, no traceback

#### Scenario: A link to itself
- **WHEN** the main `solo-sdd/config` is a link to itself, and the change edits `README.md`
- **THEN** code 1 as for broken settings, nothing is merged, no traceback

#### Scenario: Another file next to the target
- **WHEN** the main `solo-sdd/config` is a link to `../docs/settings`, and the change edits `docs/other.md`
- **THEN** no hit
