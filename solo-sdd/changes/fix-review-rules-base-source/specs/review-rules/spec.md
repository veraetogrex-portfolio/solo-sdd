## MODIFIED Requirements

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

#### Scenario: An ignored config moves the base
- **WHEN** `solo-sdd/config` is ignored by git, the main checkout reads `delivery.base: main`, and the worktree's copy says `delivery.base: old`
- **THEN** the command prints `review rules: delivery.base changed by this change` and exits 1
