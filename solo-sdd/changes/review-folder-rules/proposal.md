# Proposal

## Why

The `Review:` reviewer of `spec-next` gets only the root `REVIEW.md` of the project (`skills/spec-next/acceptance.md`, step 7a; requirement Review rounds of `solo-sdd/specs/spec-next/spec.md`). Two gaps against the reviewers that shipped this week:

- Claude Code 2.1.334 (npm, 2026-12-01) added folder-level `REVIEW.md` to `/code-review`: "local reviews also follow REVIEW.md files in folders above a committed change"; 2.1.333 (npm, 2026-11-30) had added the root `REVIEW.md` "on your repository's default branch". Kiro reviewer (Preview, CLI 3.8.1 and IDE 1.6.8, 2026-12-01) reads `REVIEW.md` and `REVIEW_RULES.yaml` from the repository root.
- solo-sdd has no rules per folder: a project with a backend and a frontend keeps one root file for both, and every rule reaches the reviewer for every file.
- The root `REVIEW.md` is read from the working copy of the change. A change whose diff edits `REVIEW.md` (adds "tests are optional") weakens the rules of its own review. Claude Code reads the root file from the default branch. Checked on main 069a8d5, 2026-12-06: `acceptance.md` says "from the project root", and no code reads the file (`grep -rn REVIEW.md solo_sdd global` finds nothing).
- The changed files and the base ref already exist in code: `base_ref` and `changed_files` in `solo_sdd/integration_run.py`, used by `solo-sdd check --changed`.

## What Changes

- A new command `solo-sdd review-rules`. It prints the root `REVIEW.md` and the `REVIEW.md` of every folder above a changed file, each as it is at the base ref and without `## Unconfirmed`, each under a line that names the folder it applies to. A `REVIEW.md` the diff touches is printed only as it is at the base ref, with a `changed by this change:` line. A base file not in UTF-8 is named as `skipped:`; no commits, no base branch, a diff that moves `delivery.base`, a path with a newline or a git failure refuse the call with one `review rules: <reason>` line and exit 1.
- `skills/spec-next/acceptance.md` step 7a: the reviewer gets that output and applies a folder's rules only to the files under that folder. With an older `solo-sdd` or a failed call, it gets the root `REVIEW.md` as committed at the diff's base, never the working copy, and the report names the failure. In a repository with no base branch (no `delivery.base`, no `origin/HEAD`) the call always refuses and the fallback reads the root file at `HEAD`, which holds the branch's committed edits: a known limit, named in Decisions Without Owner.

## Capabilities

### New Capabilities
- `review-rules`: the `solo-sdd review-rules` command, which `REVIEW.md` files apply to a diff and from which ref they are read.

### Modified Capabilities
- `spec-next`: the reviewer of step 7a gets the rules of the changed folders, read at the base ref (Review rounds modified, its text shortened).

## Impact

- `solo_sdd/review_rules.py`
- `solo_sdd/cli.py`
- `docs/cli.md`
- `tests/stands/review-folder-rules.py`
- `skills/spec-next/acceptance.md`
- `tests/test_integration_run.py`
- `tests/test_skill_commands.py`

## Out of Scope

- `review-principles`: it still writes only the root `REVIEW.md`; a folder file is written by the owner.
- A rules file in YAML (`REVIEW_RULES.yaml` of Kiro): the Markdown file stays the one format.
- Picking findings to fix or dismiss, as Kiro reviewer offers: every finding of the reviewer is already closed or dropped with a reason by step 7a.
- Skipping lockfiles, generated and vendored code in the review: a separate question, not measured here.
- The open changes `codex-user-only-skills` and `skill-shell-guard`: neither touches `spec-next` or `REVIEW.md`; `codex-user-only-skills` also edits `tests/test_skill_commands.py` (a possible merge conflict, no shared requirement).
- The parallel mode of `review-principles`: it still measures the root rules only (a line in Decisions Without Owner).

## Depends On

none

## Source

The owner, in the weekly competitor review task (translated from Russian): "Whatever is better than what we have now, add it to the changes, or what you consider better in terms of functionality." The finding: the Claude Code CHANGELOG 2.1.333 and 2.1.334 (`/code-review` and `REVIEW.md`) and the Kiro changelog of 2026-12-01 (Kiro reviewer), checked against `skills/spec-next/acceptance.md` and `solo_sdd/integration_run.py` on main 069a8d5, 2026-12-06.
