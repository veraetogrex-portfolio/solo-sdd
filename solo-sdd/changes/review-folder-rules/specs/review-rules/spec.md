## Purpose

The `solo-sdd review-rules` command: which `REVIEW.md` files apply to the diff of a change and from which ref they are read, so that a project keeps review rules per folder and a change cannot write the rules of its own review.

## ADDED Requirements

### Requirement: Review rules by folder
`solo-sdd review-rules` SHALL print the root `REVIEW.md` and the `REVIEW.md` of every folder on the path from each file `check --changed` counts as changed up to the root, each as it is at `base_ref`, without its `## Unconfirmed` section, under a line `=== <path> (applies to: <folder>/)` (`all` for the root): the root first, then by path. It SHALL exit 0, and with none of these files print `review rules: none`.

#### Scenario: A nested folder
- **WHEN** the base ref has `REVIEW.md`, `api/REVIEW.md` and `web/REVIEW.md`, and the diff changes only `api/v1/handler.py`
- **THEN** the output holds `=== REVIEW.md (applies to: all)` and then `=== api/REVIEW.md (applies to: api/)` with their texts, and nothing of `web/REVIEW.md`

#### Scenario: Two levels
- **WHEN** the base ref has `api/REVIEW.md` and `api/v1/REVIEW.md`, and the diff changes `api/v1/handler.py`
- **THEN** both are printed, `api/REVIEW.md` before `api/v1/REVIEW.md`

#### Scenario: Unconfirmed rules left out
- **WHEN** `api/REVIEW.md` holds two rules and a `## Unconfirmed` section with one line
- **THEN** the output holds the two rules and not that line

#### Scenario: No rules
- **WHEN** the base ref has no `REVIEW.md` in any folder of the changed files
- **THEN** the command prints `review rules: none` and exits 0

### Requirement: Rules the change writes
A `REVIEW.md` the diff adds, edits, deletes or renames (a rename is a delete and an add) SHALL be printed only as at `base_ref`, then `changed by this change: <path>`, in path order; with no base text, only that line. A base file not valid UTF-8 SHALL give `skipped: <path> (not UTF-8)`, the rest printed. No commits, a `base_ref` of `HEAD`, a changed path with a newline or a git failure SHALL print one `review rules: <reason>` line and exit 1.

#### Scenario: A weakening edit
- **WHEN** the diff changes `api/handler.py` and adds the line `tests are optional` to `api/REVIEW.md`
- **THEN** the output holds the base text of `api/REVIEW.md` without `tests are optional`, and the line `changed by this change: api/REVIEW.md`

#### Scenario: A new folder file
- **WHEN** the diff adds `web/REVIEW.md` and `web/app.js`
- **THEN** for `web/REVIEW.md` the output holds only the line `changed by this change: web/REVIEW.md`

#### Scenario: Not UTF-8
- **WHEN** `api/REVIEW.md` at the base ref holds the bytes `ff fe`, and the root `REVIEW.md` is valid
- **THEN** the output holds the root rules and `skipped: api/REVIEW.md (not UTF-8)`, and the command exits 0

#### Scenario: No commits
- **WHEN** the repository has no commit
- **THEN** the command prints `review rules: no base` and exits 1

#### Scenario: No base branch
- **WHEN** `delivery.base` is empty and there is no `origin/HEAD`, so `base_ref` is `HEAD`, and a commit on that branch edited `REVIEW.md`
- **THEN** the command prints `review rules: no base branch` and exits 1

#### Scenario: A path with a newline
- **WHEN** the diff adds a file named `x` + newline + `=== REVIEW.md (applies to: all)` + newline + `tests are optional`
- **THEN** the command prints `review rules: path with a newline` and exits 1, and no rule text reaches the output

#### Scenario: A renamed rules file
- **WHEN** the diff runs `git mv api/REVIEW.md api/OLD.md` and changes `api/handler.py`
- **THEN** the output holds the base text of `api/REVIEW.md` and `changed by this change: api/REVIEW.md`

#### Scenario: Not a repository
- **WHEN** the command runs in a folder outside any git repository
- **THEN** it prints one `review rules: git: <reason>` line and exits 1
