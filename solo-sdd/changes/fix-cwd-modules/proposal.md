# Proposal

## Why

Reproduced on 2026-12-25 at 430a8ad with the npm wrapper `bin/solo-sdd.js` in a temporary folder. The folder holds a `json.py` (Python 3.9 to 3.15) or a `runpy.py` (3.9 and 3.10, where that module is not built in): `solo-sdd list` run there executes the file. Expected: no file of the current folder runs. Cause: `bin/solo-sdd.js:29` and `BOOT` in `solo_sdd/update_check.py:21` start Python with `-c`, which puts the current folder first on the module path, and add the package root before it without taking the folder away. The steps of "Update to" in the menu run the same way in the project's folder, so people who installed from PyPI meet it there. Security, medium: a person who runs `solo-sdd` in a cloned repository runs its code; without an attacker, a project with its own `json.py` cannot use the command.

## What Changes

- The npm wrapper and the update steps import nothing from the current folder.

## Capabilities

### New Capabilities

### Modified Capabilities
- `npm-package`: npm wrapper
- `update-check`: Update steps run no project file (new requirement)

## Impact

`bin/solo-sdd.js`, `solo_sdd/update_check.py`, `tests/test_npm_package.py`, `tests/test_update_check.py`

## Out of Scope

- `python -m solo_sdd` typed by a person: Python itself puts the current folder first there.
- The path order of `sync.py` (P2 of the same audit).
- The other findings of the same audit: the neighbouring changes of this plan take the P1 ones, the P2 and P3 ones wait for a next batch.

## Depends On

none

## Source

"Yes, all 21" (2026-12-25, translated from Russian), answering the agent's question "Shall we fix the important findings of the audit?" about the 21 P1 findings of the audit of 2026-12-25 at commit 430a8ad
