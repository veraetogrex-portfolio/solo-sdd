# Proposal

## Why

Two places where the release and its specs disagree, 2026-12-25 at 430a8ad.

1. The GitHub release of 0.4.0 was published at 09:21:33Z, npm listed the version at 09:24:14Z; 0.3.0 had the same gap of two minutes. The requirement Release workflow puts the release after both registries have the version. A person who follows the release gets `No matching version found`, and a rerun in the gap publishes again. Cause: `.github/workflows/release.yml:131` ends the job when `npm publish` returns, while npm still processes the package.
2. Four requirements name the folder `schema/`, which git does not track (`git ls-files schema` is empty) and no package holds, and the npm one does not name `integrations/`, which it holds. Cause: the folder went with the independence from OpenSpec, `solo-sdd/specs/npm-package/spec.md:32` and three neighbours stayed.

## What Changes

- The npm job ends only when the registry answers the published version, so the GitHub release comes after both registries.
- The specs name the folders the packages hold.

## Capabilities

### New Capabilities

### Modified Capabilities
- `registry-release`: npm job waits for the registry (new requirement)
- `npm-package`: Package contents and version
- `public-tree`: Only installable code, Owner clone path traces
- `cli`: Entry point

## Impact

`.github/workflows/release.yml`, `tests/test_release.py`, `tests/test_npm_package.py`, `tests/test_public_tree.py`, `docs/release.md`

## Out of Scope

- Pinned build tools of the release (P2 of the same audit).
- The other findings of the same audit: the neighbouring changes of this plan take the P1 ones, the P2 and P3 ones wait for a next batch.

## Depends On

none

## Source

"Yes, all 21" (2026-12-25, translated from Russian), answering the agent's question "Shall we fix the important findings of the audit?" about the 21 P1 findings of the audit of 2026-12-25 at commit 430a8ad
