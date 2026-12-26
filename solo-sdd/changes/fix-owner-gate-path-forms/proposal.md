# Proposal

## Why

The owner check of `merge`, `land` and `land-local` lets a change into the paths only the owner merges when the change writes the same place under another name.

Reproduced on main 2938c60 (2026-12-26) by calling `settings_hits` and `owner_paths` of `global/sdd_pr.py` on a main folder with `delivery.owner-only: notes/private/**, secret.md`:

- A letter-case variant: `notes/Private/new.md`, `Secret.md`, `Solo-SDD/config` and `.GitHub/workflows/x.yml` give no hit; expected: code 8. On a case-insensitive disk (the macOS default) git writes them into `notes/private/`, `secret.md` and `solo-sdd/config`. A name in another Unicode normalization form (a decomposed letter) gives no hit either, and `agents.md` next to an `AGENTS.md` with the "Owner only:" item gives none.
- An entry at a folder above a protected path: `solo-sdd`, `notes` and `notes/private` give no hit; expected: code 8. A diff names a folder's own path only when it is a link, a submodule or a file, so a committed link `solo-sdd` to a folder with a `config` brings settings into a main folder without that tree, and nobody is asked.

The cause is one place: `owner_hits` (`global/sdd_pr.py:989`) and the two exact comparisons beside it (`settings_hits`, `global/sdd_pr.py:951`; `"AGENTS.md" in files`, `global/sdd_pr.py:1106` and `transfer_hits`) compare the names as written and only against the protected leaves.

## What Changes

- The owner check compares paths and patterns by one comparable form (Unicode NFD of `str.casefold` of the NFD name), on every system: the pull request is checked on one machine and pulled on another.
- A changed path equal to a folder above a protected path (each folder from the root up to the first part with `*`) is a hit.
- A changed path that is another spelling of `AGENTS.md` is a hit when the main folder's `AGENTS.md` holds the "Owner only:" item.
- The report names every hit as the change spells it, not by the protected name; a character that cannot be printed as its `\` escape.
- `checklist.<name>.paths` get the same comparison and the folders above, since they go through the same function.
- `docs/settings.md`: the `delivery.owner-only` and `checklist.<name>.paths` rows name the comparison and the folders above.

## Capabilities

### New Capabilities

### Modified Capabilities
- `pr-tool`: ADDED requirements Owner check of other path spellings and Owner check of folders above an owner path.

## Impact

- `global/sdd_pr.py`
- `tests/test_sdd_pr.py`
- `tests/stands/owner-gate-names.py`
- `docs/settings.md`

## Out of Scope

- A link at a folder above a pattern that starts with a wildcard (`*/keys.txt`, `**/secret.md`): the list of a pull request's files gives no file mode, and every file at the root would wait for the owner.
- The write hook and `sdd-worktree.py`: they read the `delivery.owner-only` key but match no path against it.
- The fake `gh` of `tests/stands/ship-land.py` and the P2 and P3 findings of the audit of 2026-12-25: the next batch.
- `review-changed-test-assertions`: a change of its own.

## Depends On

none

## Source

The owner, 2026-12-26 (translated from Russian): "Yes, close them".

The two holes the answer is about, from `## Decisions Without Owner` of the archived `fix-owner-gate-blind-spots`: "`owner_hits` compares letter case, so on a case-insensitive disk `notes/Private/new.md` gets past `notes/private/**`; a change that commits `solo-sdd` as a link to a folder with `config` brings settings into a `MAIN` without that tree and nobody is asked".
