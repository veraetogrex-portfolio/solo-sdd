## ADDED Requirements

### Requirement: Owner check of other path spellings
The owner check of `merge`, `land` and `land-local` and the `checklist.<name>.paths` match SHALL compare paths and patterns by one form on every system: NFD of `str.casefold` of the NFD name, never a compatibility form. A path a pattern matches as written SHALL stay a match. The report SHALL name the path as the change spells it. When the main folder's `AGENTS.md` holds the "Owner only:" item, a changed path of the form of `AGENTS.md` in another spelling SHALL be a hit.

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
- **THEN** code 8 names `agents.md`; without the item in the main folder's `AGENTS.md` it gives no hit

#### Scenario: A checklist path in another letter case
- **WHEN** `checklist.db.paths` is `migrations/**`, and the PR changes `Migrations/1.sql`
- **THEN** `open` adds the section `## Checklist: db`

#### Scenario: A name that only looks alike
- **WHEN** a PR adds `notes/private\uff0fnew.md` with the fullwidth slash, and `notes/private/**` is an owner path
- **THEN** no hit: it is another name on disk

#### Scenario: A name that cannot be printed
- **WHEN** `notes/private/**` is an owner path, and the PR adds a name under it with a lone surrogate `\ud800` or the escape character
- **THEN** code 8 names the path with that character as its `\` escape, no traceback

### Requirement: Owner check of folders above an owner path
A changed path that equals a folder above an owner path SHALL be a hit of the owner check: a diff names a folder's own path only for a link, a submodule or a file. The folders above are those of `solo-sdd/config`, of `.github/workflows/**` and of every pattern, each folder from the root up to the first part that holds `*`. A pattern whose first part holds `*` has none. The `checklist.<name>.paths` match SHALL follow the same rule.

#### Scenario: A link in place of the settings folder
- **WHEN** the main folder has no `solo-sdd/`, and the branch commits `solo-sdd` as a link to `docs/set`, a folder with a `config`
- **THEN** `land-local` gives code 8 naming `solo-sdd`, the main branch on its previous commit

#### Scenario: Folders above an owner path
- **WHEN** `delivery.owner-only` names `notes/private/**, secret.md`, and the PR adds the path `notes`, `Notes` or `notes/private` itself
- **THEN** code 8 names it; `notes/other.md`, `notes2` and `README.md` give no hit

#### Scenario: A folder above a checklist path
- **WHEN** `checklist.db.paths` is `migrations/**`, and the PR adds the path `migrations` itself
- **THEN** `open` adds the section `## Checklist: db`

#### Scenario: A pattern that starts with a wildcard
- **WHEN** `delivery.owner-only` names `**/secret.md`, and the PR changes `README.md` and `docs`
- **THEN** no hit
