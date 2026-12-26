## ADDED Requirements

### Requirement: Owner check of settings in AGENTS.md
When the changed or carried files name `AGENTS.md`, `merge`, `land` and `land-local` SHALL compare the settings its items give (`## Delivery`, `## Working copy`, `Loopback:` of `## Commands`) of the head or WORKTREE with the main folder's. A difference SHALL give code 8 naming `AGENTS.md` and the setting keys. An item a key of the main `solo-sdd/config` overrides SHALL not count, except "Owner only:". The settings reader SHALL read both: broken bytes replaced, an unopenable file gives none.

#### Scenario: A new copied path
- **WHEN** the main `AGENTS.md` has "Paths: `notes`" under `## Working copy`, and the PR makes it "Paths: `notes`, `secret`"
- **THEN** `merge` gives code 8 naming `AGENTS.md` and `worktree.paths`, no merge request

#### Scenario: A new command
- **WHEN** the PR adds "Prepare: `sh x.sh`" under `## Working copy`
- **THEN** code 8 names `AGENTS.md` and `worktree.prepare`

#### Scenario: An overridden item
- **WHEN** the main folder's `solo-sdd/config` sets `delivery.merge`, and the PR edits only the "Merge:" item
- **THEN** no hit

#### Scenario: The owner item stays
- **WHEN** the main folder's `solo-sdd/config` sets `delivery.owner-only`, and the PR edits only the "Owner only:" item
- **THEN** code 8 names `AGENTS.md` by the label of that item, `AGENTS.md («Owner only:»)`, not by the key

#### Scenario: A main AGENTS.md that is not UTF-8
- **WHEN** the main `AGENTS.md` holds a byte that is not UTF-8 in `## Lessons`, and the PR adds "Prepare: `sh x.sh`"
- **THEN** code 8 names `AGENTS.md` and `worktree.prepare`

#### Scenario: No main AGENTS.md
- **WHEN** the main folder has no `AGENTS.md`, and the PR adds one with "Prepare: `sh x.sh`" under `## Working copy`
- **THEN** code 8 names `AGENTS.md` and `worktree.prepare`; one whose items give no setting is no hit

#### Scenario: A link in place of AGENTS.md
- **WHEN** the main `AGENTS.md` gives no setting, and the change makes `AGENTS.md` a link to `docs/rules.md`, which holds "Prepare: `sh x.sh`" under `## Working copy`
- **THEN** code 8 names `AGENTS.md` as not a regular file, whatever the target holds, nothing is merged; a head whose file kind cannot be read gives code 1

#### Scenario: Other text
- **WHEN** the PR adds a line to `## Lessons` and moves `## Commands` above `## Delivery` with the same items
- **THEN** no hit

### Requirement: Owner check of a folder in place of a protected file
A changed path below a path that a pattern without `*` names SHALL be a hit of the owner check, in any spelling of that name. The `checklist.<name>.paths` match SHALL follow the same rule.

#### Scenario: A folder in place of the file
- **WHEN** `delivery.owner-only` names `secret.md`, and the PR adds `Secret.md/x`
- **THEN** code 8 names `Secret.md/x`

#### Scenario: A neighbour
- **WHEN** the PR adds `secret.md.bak` and `docs/secret.md`
- **THEN** no hit

#### Scenario: A path below a checklist path
- **WHEN** `checklist.db.paths` is `schema.sql`, and the PR adds `schema.sql/x`
- **THEN** `open` adds the section `## Checklist: db`

## MODIFIED Requirements

### Requirement: Owner check right before the transfer
After the merge and before `sdd-worktree.py transport`, `land` and `land-local` SHALL check the files the transfer would now carry or conflict on against the owner-only patterns, `solo-sdd/config` and the settings of `AGENTS.md`. A match or a failed check carries nothing: `land` gives code 7 "merged, not finished: transport", `land-local` undoes the merge and gives code 8, or 1 for a failed check. `land --after-merge`, the step a person runs after merging, carries the files and names them.

#### Scenario: The change widens the transfer
- **WHEN** `delivery.owner-only` names `notes/**`, `notes/` is ignored, the branch adds "Paths: `notes`" to "Working copy" of a tracked `AGENTS.md`, and WORKTREE holds `notes/new.md`
- **THEN** `land` and `land-local` give code 8 naming `AGENTS.md` and `worktree.paths` before the merge; nothing is merged or carried, the main folder has no `notes/new.md`

#### Scenario: The settings file ignored on one side only
- **WHEN** main holds no `solo-sdd/config` and does not ignore it, and WORKTREE ignores its own `solo-sdd/config`
- **THEN** `land-local` gives code 8 naming `solo-sdd/config`, nothing is carried: the check asks what the transfer carries, not what main ignores

#### Scenario: A settings file main tracks
- **WHEN** main tracks `solo-sdd/config`, and WORKTREE holds an ignored copy of it that the transfer would carry
- **THEN** the check before the merge leaves it out and this one decides: `land-local` gives code 8 with the merge undone (under `delivery.local-merge: rebase` code 1 by Rebase keeps worktree ignored files), `land` code 7

#### Scenario: land of a merged PR
- **WHEN** the PR is already merged, and WORKTREE changed the ignored `notes/plan.md` under `delivery.owner-only: notes/**`
- **THEN** `land` with a merge method gives code 7 "transport waits for the owner: notes/plan.md", nothing is carried; `land --after-merge` gives code 0, carries the file and prints "transport carries owner paths: notes/plan.md"

#### Scenario: A carried AGENTS.md of a merged PR
- **WHEN** the PR is already merged, git ignores `AGENTS.md`, and WORKTREE's copy adds "Prepare: `sh x.sh`" under `## Working copy`
- **THEN** `land` with a merge method gives code 7 naming `AGENTS.md` and `worktree.prepare`, nothing is carried

### Requirement: Owner check of other path spellings
The owner check of `merge`, `land` and `land-local` and the `checklist.<name>.paths` match SHALL compare paths and patterns by one form everywhere: NFD of `str.casefold` of the NFD name, never a compatibility form. A path a pattern matches as written SHALL stay a match. The report SHALL name the path as the change spells it. When the main folder's `AGENTS.md` holds the "Owner only:" item or any item that gives a setting, `AGENTS.md` in another spelling SHALL be a hit.

#### Scenario: Another letter case
- **WHEN** `delivery.owner-only` names `notes/private/**`, and a green PR adds `notes/Private/new.md`
- **THEN** `merge` gives code 8 "waits for the owner: notes/Private/new.md", no merge request

#### Scenario: Another letter case of the built-in paths
- **WHEN** a PR adds `Solo-SDD/config` or `.GitHub/workflows/x.yml`
- **THEN** code 8 names that path in that spelling

#### Scenario: Another normalization form
- **WHEN** the pattern is `docs/caf\u00e9.md` with the composed letter, and the PR adds `docs/cafe\u0301.md` with the decomposed one
- **THEN** code 8 names the added path

#### Scenario: Combining marks in another order
- **WHEN** the pattern is `docs/\u1fb4.md`, and the PR adds `docs/\u03b1\u0345\u0301.md`, the same letter with its two marks swapped
- **THEN** code 8 names the added path

#### Scenario: A wildcard before a combining mark
- **WHEN** the pattern is `docs/cafe*`, and the PR adds `docs/cafe\u0301.md`, which the pattern matches as written, or `docs/CAF\u00c9.md`, another spelling of it
- **THEN** code 8 names the added path

#### Scenario: Another spelling of AGENTS.md
- **WHEN** the main folder's `AGENTS.md` has "Owner only: `global/*.py`" under `## Delivery`, and the PR adds `agents.md`
- **THEN** code 8 names `agents.md`, also when the main file holds only "Prepare: `sh x.sh`" under `## Working copy`; an item `solo-sdd/config` overrides counts too; without any item that gives a setting in the main folder's `AGENTS.md` it gives no hit

#### Scenario: A checklist path in another letter case
- **WHEN** `checklist.db.paths` is `migrations/**`, and the PR changes `Migrations/1.sql`
- **THEN** `open` adds the section `## Checklist: db`

#### Scenario: A name that only looks alike
- **WHEN** a PR adds `notes/private\uff0fnew.md` with the fullwidth slash, and `notes/private/**` is an owner path
- **THEN** no hit: it is another name on disk

#### Scenario: A name that cannot be printed
- **WHEN** `notes/private/**` is an owner path, and the PR adds a name under it with a lone surrogate `\ud800` or the escape character
- **THEN** code 8 names the path with that character as its `\` escape, no traceback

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
- **THEN** the first is compared with its broken bytes replaced, a green PR that changes no item merges; the second counts as one without items: a head whose items give a setting gives code 8, one without them merges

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

### Requirement: Owner-only paths gate
Before the merge request `sdd-pr.py merge` and `land` SHALL check the PR files, old names of renamed ones too, against `.github/workflows/**` and the `delivery.owner-only` patterns of the main folder, never of the PR or WORKTREE (`*` within a name, `**` across folders). A match, an edit of the "Owner only:" item or of `solo-sdd/config` gives code 8 "waits for the owner: <paths>", no merge request, the PR open. Broken settings give code 1; an `AGENTS.md` that cannot be opened gives no items.

#### Scenario: A CI edit
- **WHEN** a green PR changes `.github/workflows/ci.yml`
- **THEN** code 8 with this path, the PR is open, no merge is requested

#### Scenario: An owner path
- **WHEN** "Delivery" has "Owner only: `global/work_hooks.py`", and the PR changes this file
- **THEN** code 8 with `global/work_hooks.py`

#### Scenario: A change shortens the list
- **WHEN** the PR removes a path from the item "Owner only:" in `AGENTS.md`
- **THEN** code 8: the item is checked by the main folder's `AGENTS.md`, and an edit of the item itself waits for the owner

#### Scenario: land and AGENTS.md outside git
- **WHEN** `AGENTS.md` is ignored by git, and in the WORKTREE `AGENTS.md` the item "Owner only:" differs from the main folder
- **THEN** `land` returns code 8: the transfer after merge would bring this item into the main folder

#### Scenario: The file list failed
- **WHEN** the PR files request failed or returned something other than JSON
- **THEN** code 1, no merge is requested, the PR is open

#### Scenario: Owner paths from the config
- **WHEN** the main folder's `solo-sdd/config` has `delivery.owner-only: deploy/**`, and a green PR changes `deploy/prod.yml`
- **THEN** code 8 with `deploy/prod.yml`

#### Scenario: A PR edits the config
- **WHEN** a green PR changes the line `delivery.merge-by: human` of `solo-sdd/config` to `agent`
- **THEN** code 8 with `solo-sdd/config`, no merge is requested, also when a checklist covering it is ticked and approved by another account

#### Scenario: The config outside git
- **WHEN** `solo-sdd/config` is ignored by git, and the WORKTREE copy was edited or deleted after setup
- **THEN** `land` returns code 8 with `solo-sdd/config`: the transfer after merge would bring the copy into the main folder; an owner edit of the main copy alone, or a tracked config the branch does not change, merges

#### Scenario: Broken settings
- **WHEN** line 2 of the main folder's `solo-sdd/config` is not `key: value`, and a green PR changes `deploy/prod.yml`
- **THEN** code 1 naming `solo-sdd/config:2`, no merge is requested, the PR is open: the gate never falls back to fewer paths
