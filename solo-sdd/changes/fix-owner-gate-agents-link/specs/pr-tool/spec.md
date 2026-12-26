## MODIFIED Requirements

### Requirement: Owner check of other path spellings
The owner check of `merge`, `land` and `land-local` and the `checklist.<name>.paths` match SHALL compare paths and patterns by one form everywhere: NFD of `str.casefold` of the NFD name, never a compatibility form. A path a pattern matches as written SHALL stay a match. The report SHALL name the path as the change spells it. `AGENTS.md` in another spelling SHALL be a hit when the main folder's `AGENTS.md` holds the "Owner only:" item or an item that gives a setting.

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
- **THEN** code 8 names `agents.md`, also when the main file holds only "Prepare: `sh x.sh`" under `## Working copy`; an item `solo-sdd/config` overrides counts too; without such an item it is compared by "Settings under another name of AGENTS.md"

#### Scenario: A checklist path in another letter case
- **WHEN** `checklist.db.paths` is `migrations/**`, and the PR changes `Migrations/1.sql`
- **THEN** `open` adds the section `## Checklist: db`

#### Scenario: A name that only looks alike
- **WHEN** a PR adds `notes/private\uff0fnew.md` with the fullwidth slash, and `notes/private/**` is an owner path
- **THEN** no hit: it is another name on disk

#### Scenario: A name that cannot be printed
- **WHEN** `notes/private/**` is an owner path, and the PR adds a name under it with a lone surrogate `\ud800` or the escape character
- **THEN** code 8 names the path with that character as its `\` escape, no traceback

## ADDED Requirements

### Requirement: Settings under another name of AGENTS.md
The comparison of "Owner check of settings in AGENTS.md" SHALL also run for a changed or carried file that is `AGENTS.md` in another spelling, and for the files the main folder's `AGENTS.md` leads to when it is a link, each link included: the text of that file in the head or WORKTREE against the text the main `AGENTS.md` gives. A difference of the settings their items give SHALL give code 8 naming the file and the keys; a removed file gives none; one that is no regular file gives code 8 as such.

#### Scenario: The target of a linked AGENTS.md
- **WHEN** the main `AGENTS.md` is a link to `docs/rules.md`, and the change adds "Prepare: `sh x.sh`" under `## Working copy` of `docs/rules.md`
- **THEN** `merge`, `land` and `land-local` give code 8 naming `docs/rules.md` and `worktree.prepare`, nothing is merged

#### Scenario: A chain of links
- **WHEN** the main `AGENTS.md` is a link to `a.md`, `a.md` a link to `docs/rules.md`, and the change edits a setting of `docs/rules.md` or points `a.md` elsewhere, or adds `Docs/Rules.md` with a setting
- **THEN** code 8 names the changed file

#### Scenario: A folder that is a link
- **WHEN** the main `AGENTS.md` is a link to `docs/rules.md`, the folder `docs` is a link to `set`, and the change edits a setting of `set/rules.md` or points `docs` elsewhere
- **THEN** code 8 names the changed file

#### Scenario: A chain that does not end in the folder
- **WHEN** the links of the main `AGENTS.md` form a loop, or lead to an absolute or `../` path outside the main folder
- **THEN** `merge` without a WORKTREE compares a changed link of the chain inside the folder, never a path outside it, without a traceback; with a WORKTREE a loop fails the transport plan as in "An unopenable main AGENTS.md with a WORKTREE": code 1

#### Scenario: A folder the link leaves
- **WHEN** the main `AGENTS.md` is a link to `docs/../rules.md`, and the change puts a link in place of the folder `docs`, removes its last file or adds its first one
- **THEN** code 8 names the changed path; another edit inside `docs` is no hit

#### Scenario: A carried target
- **WHEN** the main `AGENTS.md` is a link to `CLAUDE.md`, git ignores `CLAUDE.md`, and WORKTREE's copy of it adds "Prepare: `sh x.sh`" under `## Working copy`
- **THEN** `land` and `land-local` give code 8 naming `CLAUDE.md` and `worktree.prepare` before the merge, `land` of a merged PR code 7, nothing is carried

#### Scenario: A head copy that cannot be read
- **WHEN** the change edits `docs/rules.md` the main `AGENTS.md` links to, or `agents.md`, and reading it at the head fails with anything but "not found"
- **THEN** code 1 naming that file, nothing is merged

#### Scenario: Other text in the target
- **WHEN** the same link, and the change adds only a line to `## Lessons` of `docs/rules.md`
- **THEN** no hit

#### Scenario: The target removed or replaced
- **WHEN** the same link, `docs/rules.md` gives a setting, and the change deletes `docs/rules.md`, makes it a link, or replaces the folder `docs` by a link
- **THEN** code 8 names the changed path

#### Scenario: Another spelling with a setting
- **WHEN** the main `AGENTS.md` gives no setting or is absent, and the change adds `agents.md` with "Prepare: `sh x.sh`" under `## Working copy`
- **THEN** code 8 names `agents.md` and `worktree.prepare`

#### Scenario: Another spelling without a setting
- **WHEN** the main `AGENTS.md` gives no setting, and the change adds `agents.md` whose items give none, or deletes it
- **THEN** no hit; `agents.md` added as a link gives code 8 naming it as not a regular file

### Requirement: Settings of a merged AGENTS.md
After its merge and before any check or transfer `land-local` SHALL compare the settings the main folder's `AGENTS.md`, read through a link too, now gives with those it gave before, whatever files the change names. Keys count as in "Owner check of settings in AGENTS.md". A difference SHALL take the merge back: code 8 naming `AGENTS.md` and the keys, the main branch on its previous commit, WORKTREE and branch as the merge method left them, nothing carried.

#### Scenario: A setting neither side has
- **WHEN** the branch and the main branch each edit another part of `AGENTS.md`, neither side's file gives `worktree.prepare`, and git merges them without a conflict into a file that does
- **THEN** `land-local` gives code 8 naming `AGENTS.md` and `worktree.prepare`, `git rev-parse` of the main branch is the commit before, the branch and WORKTREE are on the commit they had, and an ignored file of WORKTREE under "Paths:" is not in the main folder

#### Scenario: The same under rebase
- **WHEN** the same, and `delivery.local-merge` is `rebase`
- **THEN** code 8, the main branch is on the commit before, the branch and WORKTREE on the rebased commit

#### Scenario: A merged target of a link
- **WHEN** the main `AGENTS.md` is a link to `docs/rules.md`, and the text merge of `docs/rules.md` gives a `worktree.prepare` neither side has
- **THEN** the same as for `AGENTS.md`

#### Scenario: A merge that keeps the settings
- **WHEN** both sides add lines to other sections, and the merged items give the same settings
- **THEN** `land-local` merges with code 0
