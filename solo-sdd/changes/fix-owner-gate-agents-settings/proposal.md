# Proposal

## Why

The owner gate stops a change of `solo-sdd/config` but not the same setting written in `AGENTS.md`.

Reproduced on main 9240856 (2026-12-26) by calling `owner_paths` of `global/sdd_pr.py` on a main folder with "Merge: squash" under `## Delivery` and "Paths: `notes`" under `## Working copy`: a head `AGENTS.md` with "Merge: merge" and "Paths: `notes`, `secret`" gives no hit. Expected: code 8, as for `solo-sdd/config` with `delivery.merge` and `worktree.paths`. "Prepare:" is a command that runs on the owner's computer for every next worktree. Only the "Owner only:" item is compared.

Also: `Secret.md/x`, a path below another spelling of the protected file `secret.md`, gives no hit; a change that puts a folder in place of a protected file is named only by the paths below it.

The cause: `global/sdd_pr.py:1122-1123`, `:1087` and `:999` (`above` holds the folders above a pattern, never the paths below it): `owner_paths` and `transfer_hits` compare `owner_rule` of the two texts instead of the settings the texts give.

## What Changes

- When the changed or carried files name `AGENTS.md`, the gate compares every setting the main folder's reader takes from the items of `AGENTS.md`, not only `delivery.owner-only`; a difference is a hit that names the keys.
- A main `AGENTS.md` that is not UTF-8 or is absent no longer skips the comparison: it is read as the settings reader reads it.
- `AGENTS.md` in another spelling is a hit when the main file holds any item that gives a setting.
- A path below a protected file's name is a hit, for `checklist.<name>.paths` too.

## Capabilities

### New Capabilities

### Modified Capabilities
- `pr-tool`: ADDED Owner check of settings in AGENTS.md, Owner check of a folder in place of a protected file; MODIFIED Owner-only paths gate, Owner check of the head item and carried files, Owner check right before the transfer, Owner check of other path spellings.

## Impact

- `solo_sdd/settings.py` (the source of the shared settings block)
- `global/sdd_pr.py`
- `global/sdd_dispatch.py`
- `global/sdd_worktree.py`
- `global/sdd_dispatch_plan.py`
- `global/work_hooks.py`
- `tests/test_sdd_pr.py`
- `tests/test_sdd_dispatch.py`
- `tests/stands/owner-gate-items.py`
- `tests/stands/owner-paths.py`
- `docs/settings.md`
- `docs/layout.md`
- `skills/spec-dispatch/merge.md`

## Out of Scope

- Items the main folder's reader leaves out as refused.
- The changes `fix-stale-stands` and `fix-release-tool-pins`, which run next to this one.
- Settings of `solo-sdd/project.md` (`Mode:`, `Language:`).
- `agents.md` added to a main folder whose `AGENTS.md` is absent or gives no setting, and a path below `agents.md`.
- A main `AGENTS.md` that is a link, whose target a change edits; a merge of texts that gives a setting neither side gives.
- A pattern with `*` whose match is a file: the list of files gives no kind.

## Depends On

- fix-refused-text-shown

## Source

The owner, 2026-12-26 (translated from Russian): "Yes, take it", about the batch of the P2 and P3 findings of the audit of 2026-12-25 and the findings of the runs of 2026-12-25 and 2026-12-26. The finding: P2 "owner gate misses AGENTS.md items that act as settings (security low)"; the review of `fix-owner-gate-path-forms`: a path below another spelling of a protected file.
