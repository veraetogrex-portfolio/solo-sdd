# Proposal

## Why

Read on 38d53aac (2026-12-27): `tests/test_public_tree.py` checks the skill names and the dated citations of `skills/*/SKILL.md` only. The bodies of long steps moved to 11 step files (`skills/<name>/<step>.md`), which agents read as the skill itself, and a name of a skill that does not exist there passes. No step file has such a fault today.

The cause: the pattern `skills/[^/]+/SKILL\.md` in `tests/test_public_tree.py`, `skill_refs` and `unsourced_citations` (`texts = [...]`, lines 114 and 138), older than the step files.

## What Changes

- The checks of skill names, citations and owner tools name the step files too.

## Capabilities

### New Capabilities

### Modified Capabilities
- `public-tree`: MODIFIED Referenced skills exist, No unsourced citations, Rules name no owner tools.

## Impact

`tests/test_public_tree.py`

## Out of Scope

- The bundled `skills/spec-audit/security/` method: a pinned copy of another project.
- `references/` folders and `openai.yaml`.
- The other leftovers of this plan: fix-owner-gate-config-link, fix-transfer-merged-settings, fix-land-pull-and-title, fix-init-late-refusals, fix-ignore-class-names, fix-archive-gate-launched-review, fix-heredoc-marker-time, fix-planner-closed-on-remote.

## Depends On

none

## Source

The user on 2026-12-27, asked whether to release 0.4.2, chose the button "leftovers first" (translated from Russian). The leftover as the report listed it (translated): "references in the step files of the skills are not checked, only in SKILL.md"
