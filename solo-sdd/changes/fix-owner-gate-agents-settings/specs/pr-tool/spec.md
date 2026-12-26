## ADDED Requirements

### Requirement: Owner check of settings in AGENTS.md
When the changed or carried files name `AGENTS.md`, `merge`, `land` and `land-local` SHALL compare the settings its items give (`## Delivery`, `## Working copy`, `Loopback:` of `## Commands`) in the head commit or WORKTREE with those of the main folder. A difference SHALL give code 8 naming `AGENTS.md` and the setting keys. An item other than "Owner only:" that a key of the main folder's `solo-sdd/config` overrides SHALL not count. A main `AGENTS.md` that is not UTF-8 skips this comparison.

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
- **THEN** code 8 names `AGENTS.md`

#### Scenario: Other text
- **WHEN** the PR adds a line to `## Lessons` and moves `## Commands` above `## Delivery` with the same items
- **THEN** no hit

### Requirement: Owner check of a folder in place of a protected file
A changed path below a path that a pattern without `*` names SHALL be a hit of the owner check, in any spelling of that name.

#### Scenario: A folder in place of the file
- **WHEN** `delivery.owner-only` names `secret.md`, and the PR adds `Secret.md/x`
- **THEN** code 8 names `Secret.md/x`

#### Scenario: A neighbour
- **WHEN** the PR adds `secret.md.bak` and `docs/secret.md`
- **THEN** no hit

## MODIFIED Requirements

### Requirement: Owner check right before the transfer
After the merge and before `sdd-worktree.py transport`, `land` and `land-local` SHALL check the files the transfer would now carry or conflict on against the owner-only patterns, `solo-sdd/config` and the "Owner only:" item. A match or a failed check carries nothing: `land` gives code 7 "merged, not finished: transport", `land-local` undoes the merge and gives code 8, or 1 for a failed check. `land --after-merge`, the step a person runs after merging, carries the files and names them.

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
- **THEN** code 8 names `agents.md`; without any item that gives a setting in the main folder's `AGENTS.md` it gives no hit

#### Scenario: A checklist path in another letter case
- **WHEN** `checklist.db.paths` is `migrations/**`, and the PR changes `Migrations/1.sql`
- **THEN** `open` adds the section `## Checklist: db`

#### Scenario: A name that only looks alike
- **WHEN** a PR adds `notes/private\uff0fnew.md` with the fullwidth slash, and `notes/private/**` is an owner path
- **THEN** no hit: it is another name on disk

#### Scenario: A name that cannot be printed
- **WHEN** `notes/private/**` is an owner path, and the PR adds a name under it with a lone surrogate `\ud800` or the escape character
- **THEN** code 8 names the path with that character as its `\` escape, no traceback
