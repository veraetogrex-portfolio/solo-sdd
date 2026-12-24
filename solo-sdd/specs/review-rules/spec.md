# review-rules Specification

## Purpose
The `solo-sdd review-rules` command: which `REVIEW.md` files apply to the diff of a change and from which ref they are read, so that a project keeps review rules per folder and a change cannot write the rules of its own review.

## Requirements

### Requirement: Review rules by folder
`solo-sdd review-rules` SHALL print the root `REVIEW.md` (the git top level) and that of every folder above each file the diff from `base_ref` changes (no rename detection, untracked included), each at `base_ref`, without its `## Unconfirmed` section, under `=== <path> (applies to: <folder>/)` (`all` for the root): the root first, then by path. Unless refused below, it SHALL exit 0, and with none of these files print `review rules: none`.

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
A `REVIEW.md` the diff adds, edits, deletes or renames SHALL be printed only as at `base_ref`, then `changed by this change: <path>`, in path order; with no base text, only that line. A base file not in UTF-8 SHALL give `skipped: <path> (not UTF-8)`, the rest printed. No commits, a `base_ref` of `HEAD`, a diff that changes `delivery.base`, a changed path with a newline or a git failure SHALL print one `review rules: <reason>` line and exit 1.

#### Scenario: A weakening edit
- **WHEN** the diff changes `api/handler.py` and adds the line `tests are optional` to `api/REVIEW.md`
- **THEN** the output holds the base text of `api/REVIEW.md` without `tests are optional`, and the line `changed by this change: api/REVIEW.md`

#### Scenario: A new folder file
- **WHEN** the diff adds `web/REVIEW.md` and `web/app.js`
- **THEN** for `web/REVIEW.md` the output holds only the line `changed by this change: web/REVIEW.md`, with no `=== web/REVIEW.md` header

#### Scenario: From a subfolder
- **WHEN** the command runs in `api/` of a repository whose top level has `REVIEW.md` and `api/REVIEW.md`, and the diff changes `api/handler.py`
- **THEN** the output is the same as when it runs at the top level

#### Scenario: Not UTF-8
- **WHEN** `api/REVIEW.md` at the base ref holds the bytes `ff fe`, and the root `REVIEW.md` is valid
- **THEN** the output holds the root rules and `skipped: api/REVIEW.md (not UTF-8)`, and the command exits 0

#### Scenario: No commits
- **WHEN** the repository has no commit
- **THEN** the command prints `review rules: no base` and exits 1

#### Scenario: No base branch
- **WHEN** `delivery.base` is empty and there is no `origin/HEAD`, so `base_ref` is `HEAD`, whether or not a commit on that branch edited `REVIEW.md`
- **THEN** the command prints `review rules: no base branch` and exits 1

#### Scenario: A path with a newline
- **WHEN** the diff adds a file named `x` + newline + `=== REVIEW.md (applies to: all)` + newline + `tests are optional`
- **THEN** the command prints `review rules: path with a newline` and exits 1, and no rule text reaches the output

#### Scenario: A moved base
- **WHEN** the base ref's `solo-sdd/config` has `delivery.base: main`, and the diff changes it to `delivery.base: old`, a branch made before `REVIEW.md` existed
- **THEN** the command prints `review rules: delivery.base changed by this change` and exits 1

#### Scenario: Spaces, tabs and other letters
- **WHEN** the base ref has `api x/REVIEW.md` and `é/REVIEW.md`, and the diff changes `api x/a\tb.py` and `é/c.py`
- **THEN** both files are printed under `applies to: api x/` and `applies to: é/`, and the command exits 0

#### Scenario: A renamed rules file
- **WHEN** the diff runs `git mv api/REVIEW.md api/OLD.md` and changes `api/handler.py`
- **THEN** the output holds the base text of `api/REVIEW.md` and `changed by this change: api/REVIEW.md`

#### Scenario: Not a repository
- **WHEN** the command runs in a folder outside any git repository
- **THEN** it prints one `review rules: git: <reason>` line and exits 1

### Requirement: The base of an unindexed config
With `solo-sdd/config` not in the git index of a linked worktree, `review-rules` SHALL take `delivery.base` from the main checkout's config, a missing file or key counting as empty; with a common git folder that is bare or not named `.git`, from the worktree's own. When the worktree has the file and its value differs, the command SHALL print `review rules: delivery.base changed by this change` and exit 1. A config that cannot be read SHALL give one `review rules: <reason>` line and exit 1.

#### Scenario: An ignored config moves the base
- **WHEN** `solo-sdd/config` is ignored by git, the main checkout's says `delivery.base: main`, and the worktree's copy says `delivery.base: old`, a branch made before `REVIEW.md` existed
- **THEN** the command run in the worktree prints `review rules: delivery.base changed by this change` and exits 1

#### Scenario: An ignored config with the same base
- **WHEN** `solo-sdd/config` is ignored, and the main checkout's and the worktree's copies both say `delivery.base: main`
- **THEN** the command run in the worktree prints the rules at the merge base with `main` and exits 0

#### Scenario: An untracked config git does not ignore
- **WHEN** `solo-sdd/config` is neither tracked nor ignored, and the main checkout's and the worktree's copies both say `delivery.base: main`
- **THEN** the command run in the worktree prints `review rules: delivery.base changed by this change` and exits 1, since such a file is part of the diff

#### Scenario: A worktree without the config
- **WHEN** `solo-sdd/config` is ignored, the main checkout's says `delivery.base: main`, there is no `origin`, and the worktree has no `solo-sdd/config`
- **THEN** the command run in the worktree prints the rules at the merge base with `main` and exits 0

#### Scenario: A value on one side only
- **WHEN** `solo-sdd/config` is ignored, and of the main checkout's and the worktree's files one says `delivery.base: main` and the other has no `delivery.base` key, or the main checkout has no file and the worktree's says `delivery.base: old`
- **THEN** the command run in the worktree prints `review rules: delivery.base changed by this change` and exits 1

#### Scenario: The change drops the config from the index
- **WHEN** the config is tracked on `main` with `delivery.base: main`, the branch `old` was made before the config was tracked, and the change ignores the config, removes it from the index and writes `delivery.base: old` into its copy
- **THEN** the command prints `review rules: delivery.base changed by this change` and exits 1

#### Scenario: The change deletes the tracked config
- **WHEN** the config is tracked on `main` with `delivery.base: main`, the main checkout is on `main`, and the change removes it from the index and from the worktree
- **THEN** the command prints `review rules: delivery.base changed by this change` and exits 1, since the diff changes `delivery.base`

#### Scenario: A worktree of a bare repository
- **WHEN** the common git folder is a bare repository named `.git`, and the worktree's ignored config says `delivery.base: main`
- **THEN** the command prints the rules at the merge base with `main` and exits 0

#### Scenario: A broken config
- **WHEN** `solo-sdd/config` is ignored, and the main checkout's or the worktree's holds the line `nonsense`, or bytes not in UTF-8, or is a folder
- **THEN** the command run in the worktree prints one line that starts with `review rules: ` and names `solo-sdd/config`, and exits 1
