# Proposal

## Why

The tools that build and publish a release come from the registries in whatever version is the newest at that minute.

Read on main 9240856 (2026-12-26; `release.yml:44`, `release.yml:124`, `test.yml:30`, `pyproject.toml:2`): `.github/workflows/release.yml` runs `pip install ... build twine hypothesis` and `npm install -g npm@^11.5.1`, and `pyproject.toml` has `requires = ["hatchling"]`. The actions of the same workflow are pinned by commit. A bad release of `build`, `hatchling` or `npm` would build or publish the next version of solo-sdd without any change here (security low of the audit).

The cause: only the actions were pinned.

## What Changes

- `build`, `twine`, `hypothesis` and `npm` in `release.yml`, `build` and `hypothesis` in `test.yml` and the build backend of `pyproject.toml` have exact versions, the ones the release 0.4.1 used where its log names them; `test.yml` also runs on Python 3.9 of macOS, where those `build` and `hypothesis` do not install, so it names a second version of each by a Python version marker.
- `docs/release.md` says where the versions stand and that a person raises them.

## Capabilities

### New Capabilities

### Modified Capabilities
- `registry-release`: ADDED Release tools have exact versions; MODIFIED Registry publishing (one exact npm version instead of any from 11.5.1).

## Impact

- `.github/workflows/release.yml`
- `.github/workflows/test.yml`
- `pyproject.toml`
- `docs/release.md`
- `tests/test_release.py`

## Out of Scope

- Hashes of the packages (`--require-hashes`) and pins of what these tools depend on.
- An automatic update of the versions.
- The commands a person runs on their own computer (`AGENTS.md`, `CONTRIBUTING.md`, `docs/development.md`, `docs/release.md`, the hint of `scripts/release_check.py`).
- The other changes of the same plan, `fix-stale-stands` and `fix-rule-texts-against-specs` among them.

## Depends On

none

## Source

The owner, 2026-12-26 (translated from Russian): "Yes, take it", about the batch of the P2 and P3 findings of the audit of 2026-12-25 and the findings of the runs of 2026-12-25 and 2026-12-26. The finding: P2 "build tools unpinned (security low, release.yml:44, :124)".
