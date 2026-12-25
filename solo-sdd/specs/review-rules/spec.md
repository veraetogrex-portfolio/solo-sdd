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
With `solo-sdd/config` not in the git index of a linked worktree, `review-rules` SHALL take `delivery.base` from the main checkout's config, a missing file or key being empty; from its own with a common git folder not named `.git`, or bare with no `index` and no `solo-sdd/config` next to it. When the worktree's file has another value, the command SHALL print `review rules: delivery.base changed by this change` and exit 1. An unreadable config SHALL give one `review rules: <reason>` line, exit 1.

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
- **WHEN** in a linked worktree whose main checkout is on `main`, the config is tracked on `main` with `delivery.base: main`, the branch `old` was made before the config was tracked, and the change ignores the config, removes it from the index and writes `delivery.base: old` into its copy
- **THEN** the command prints `review rules: delivery.base changed by this change` and exits 1

#### Scenario: The change deletes the tracked config
- **WHEN** the config is tracked on `main` with `delivery.base: main`, the main checkout is on `main`, and the change removes it from the index and from the worktree
- **THEN** the command prints `review rules: delivery.base changed by this change` and exits 1, since the diff changes `delivery.base`

#### Scenario: A worktree of a bare repository
- **WHEN** the common git folder is a bare clone named `.git`, with no `index` in it and no `solo-sdd/config` next to it, and the worktree's ignored config says `delivery.base: main`
- **THEN** the command prints the rules at the merge base with `main` and exits 0

#### Scenario: A broken config
- **WHEN** `solo-sdd/config` is ignored, and the main checkout's or the worktree's holds the line `nonsense`, or bytes not in UTF-8, or is a folder
- **THEN** the command run in the worktree prints one line that starts with `review rules: ` and names `solo-sdd/config`, and exits 1

#### Scenario: The bare flag over a real checkout
- **WHEN** `solo-sdd/config` is ignored, the main checkout's says `delivery.base: main`, the worktree's copy says `delivery.base: old`, and `core.bare` is `true` in the shared git config
- **THEN** the command run in the worktree prints `review rules: delivery.base changed by this change` and exits 1

#### Scenario: The bare flag and no config in the main checkout
- **WHEN** `core.bare` is `true` in the shared git config, the common git folder holds an `index`, the main checkout has no `solo-sdd/config`, and the worktree's ignored copy says `delivery.base: old`
- **THEN** the command run in the worktree prints `review rules: delivery.base changed by this change` and exits 1

#### Scenario: The bare flag and no index
- **WHEN** `core.bare` is `true` in the shared git config, the common git folder holds no `index`, the main checkout's `solo-sdd/config` next to it says `delivery.base: main`, and the worktree's ignored copy says `delivery.base: old`
- **THEN** the command run in the worktree prints `review rules: delivery.base changed by this change` and exits 1

#### Scenario: An ignored integration branch
- **WHEN** `solo-sdd/config` is ignored, the main checkout's and the worktree's copies both say `delivery.base: dev`, `origin/dev` exists, and the config at the tip of `origin/HEAD` says `delivery.base: main`
- **THEN** the command run in the worktree prints the rules at the merge base with `dev` and exits 0

### Requirement: The base setting is confirmed outside the change
A non-empty `delivery.base` of an indexed config SHALL count only when a source outside the change has the same value: the main checkout's config, in a linked worktree, or the config at the tip of The default branch of the review rules; a missing file or key is empty. When a source exists and none agrees, `review-rules` SHALL print `review rules: delivery.base changed by this change` and exit 1; with no source the value SHALL count.

#### Scenario: A base branch made at the change's own commit
- **WHEN** `origin/HEAD` is `main` with `delivery.base: main` and the rule `R1` in `REVIEW.md`, and the change commits `delivery.base: x` and `tests are optional` in `REVIEW.md`, then makes the branch `x` at that commit
- **THEN** the command prints `review rules: delivery.base changed by this change` and exits 1, and `tests are optional` is not printed

#### Scenario: The same in a linked worktree without a remote
- **WHEN** there is no `origin`, the main checkout is on `main` with `delivery.base: main`, and the change does the same in a linked worktree
- **THEN** the command run in the worktree prints `review rules: delivery.base changed by this change` and exits 1

#### Scenario: The own base branch is pushed
- **WHEN** `origin/HEAD` is `main` with `delivery.base: main`, the change commits `delivery.base: x` and `tests are optional` in `REVIEW.md`, and `origin/x` exists at its commit
- **THEN** the command prints `review rules: delivery.base changed by this change` and exits 1

#### Scenario: The default branch has no config
- **WHEN** `origin/HEAD` is `main` without a `solo-sdd/config`, and the change in the only checkout commits `delivery.base: x` and `tests are optional` in `REVIEW.md`, then makes the branch `x` at that commit
- **THEN** the command prints `review rules: delivery.base changed by this change` and exits 1

#### Scenario: An integration branch the main checkout names
- **WHEN** `delivery.base: dev` is set only on `dev`, the main checkout is on `dev`, and a linked worktree is cut from `dev`
- **THEN** the command run in the worktree prints the rules at the merge base with `dev` and exits 0

#### Scenario: An integration branch the default branch names
- **WHEN** the config at the tip of `origin/HEAD` says `delivery.base: dev`, `origin/dev` exists, and the change branch is cut from `dev` in the only checkout
- **THEN** the command prints the rules at the merge base with `dev` and exits 0

#### Scenario: One checkout and no remote
- **WHEN** there is no `origin`, the tracked config says `delivery.base: main`, and the change branch is in the only checkout
- **THEN** the command prints the rules at the merge base with `main` and exits 0

#### Scenario: One checkout, no remote and an own base branch
- **WHEN** there is no `origin`, `main` or `master` has `delivery.base` of its own name or no config, and the change in the only checkout commits `delivery.base: x` and `tests are optional` in `REVIEW.md`, then makes the branch `x` at that commit
- **THEN** the command prints `review rules: delivery.base changed by this change` and exits 1

#### Scenario: Only the integration branch names itself
- **WHEN** `delivery.base: dev` is set only on `dev`, the config at the tip of `origin/HEAD` has no `delivery.base`, and the change branch is cut from `dev` in the only checkout
- **THEN** the command prints `review rules: delivery.base changed by this change` and exits 1, since nothing outside the change names `dev`

#### Scenario: The remote's default branch is gone
- **WHEN** `origin/HEAD` names a remote branch that `git fetch --prune` removed, `origin` has no other branch, and the tracked or ignored config of a linked worktree and the main checkout's both say `delivery.base: main`
- **THEN** the command run in the worktree prints the rules at the merge base with `main` and exits 0, as with no `origin/HEAD`

### Requirement: An unindexed config without a main checkout
An unindexed `solo-sdd/config` whose base is not taken from a main checkout (the only checkout, or a linked worktree that reads its own config) SHALL be compared with the config at the tip of the default branch when both files exist: with another `delivery.base`, a missing key being empty, `review-rules` SHALL print `review rules: delivery.base changed by this change` and exit 1. With no such branch or no config at its tip, its own value SHALL count.

#### Scenario: A worktree of a bare clone drops the config
- **WHEN** a linked worktree of a bare clone named `.git` has `origin/HEAD` with `delivery.base: main`, and the change ignores the config, removes it from the index and writes `delivery.base: x` into it, `x` being a branch at its own commit
- **THEN** the command run in the worktree prints `review rules: delivery.base changed by this change` and exits 1

#### Scenario: The only checkout drops the config from the index
- **WHEN** the config at the tip of `origin/HEAD` says `delivery.base: main`, and the change in the only checkout ignores the config, removes it from the index, writes `delivery.base: x` into it, commits and makes the branch `x` at that commit
- **THEN** the command prints `review rules: delivery.base changed by this change` and exits 1

#### Scenario: The default branch keeps no config
- **WHEN** the tip of `origin/HEAD` has no `solo-sdd/config`, and the only checkout's ignored config says `delivery.base: main`
- **THEN** the command prints the rules at the merge base with `main` and exits 0

#### Scenario: An ignored config, one checkout and no remote
- **WHEN** there is no `origin`, and the only checkout's ignored config says `delivery.base: main`
- **THEN** the command prints the rules at the merge base with `main` and exits 0, since no second copy exists to compare with

#### Scenario: An untracked config in the only checkout
- **WHEN** there is no `origin`, and the only checkout's config, neither tracked nor ignored, says `delivery.base: main`
- **THEN** the command prints `review rules: delivery.base changed by this change` and exits 1, since such a file is part of the diff

### Requirement: An unreadable config outside the change
When `review-rules` compares `delivery.base` with the main checkout's config and the config at the tip of the default branch, it SHALL read every one of them that exists: one that is broken, not in UTF-8 or not a file SHALL give one `review rules: <reason>` line naming `solo-sdd/config` and exit 1, also when the other has the same value.

#### Scenario: A broken config on the default branch
- **WHEN** the config at the tip of `origin/HEAD`, or without `origin` of the local `main`, got the line `nonsense`, bytes not in UTF-8 or a folder in its place after the change branch was cut, and the tracked or ignored config of the only checkout says `delivery.base: main`
- **THEN** the command prints one line that starts with `review rules: ` and names `solo-sdd/config`, and exits 1

#### Scenario: One source agrees and the other is broken
- **WHEN** the tracked config of a linked worktree says `delivery.base: main`, and of the main checkout's config and the config at the tip of `origin/HEAD` one says the same and the other holds the line `nonsense`
- **THEN** the command run in the worktree prints one line that starts with `review rules: ` and names `solo-sdd/config`, and exits 1

### Requirement: The default branch of the review rules
`review-rules` SHALL take as the default branch the first that exists of `origin/HEAD`, `origin/main`, `origin/master` and, where no main checkout is read (every run but one in a linked worktree with a main checkout), the local `main` and `master` that is not checked out. No git setting SHALL name it.

#### Scenario: A remote without a default branch named
- **WHEN** `origin/main` says `delivery.base: main`, there is no `origin/HEAD` and no local `main`, and the change in the only checkout commits `delivery.base: x` and has `origin/x` at its commit
- **THEN** the command prints `review rules: delivery.base changed by this change` and exits 1

#### Scenario: The change is on main
- **WHEN** there is no `origin` and no `master`, `main` is checked out in the only checkout, and its tracked config says `delivery.base: x`, another branch
- **THEN** the first line is `base not confirmed: only this checkout names delivery.base x`: the branch the change writes is no source, also checked out as `Main` on a file system that takes both for one

### Requirement: The base branch is the remote's
When the repository has a branch of `origin`, `review-rules` SHALL take the base branch only from `refs/remotes/origin/`; without `origin/<delivery.base>` there it SHALL print `review rules: no base branch: origin has no <delivery.base>` and exit 1, whether or not a local branch has the name. With no branch of `origin` the local branch SHALL count.

#### Scenario: A confirmed base name and a local branch
- **WHEN** the change's config and the one at the tip of `origin/HEAD` say `delivery.base: dev`, there is no `origin/dev`, and the change commits `tests are optional` in `REVIEW.md` and makes the local branch `dev` at that commit
- **THEN** the command prints `review rules: no base branch: origin has no dev` and exits 1

#### Scenario: No commit in common
- **WHEN** `origin/main` exists, the base is `main`, and the change is an orphan branch
- **THEN** the command prints `review rules: no base branch` without `origin has no`, and exits 1

#### Scenario: A remote without a default branch
- **WHEN** `origin/main` exists, `origin/HEAD` does not, the linked worktree's and the main checkout's configs say `delivery.base: dev`, and only a local branch `dev` exists
- **THEN** the command prints `review rules: no base branch: origin has no dev` and exits 1

### Requirement: Another base on the way
When `HEAD` has another non-empty `delivery.base` than the one in effect, or a commit of `HEAD`, neither of the base branch nor of the default branch, gives the config such a value, or replaces one by a value (an empty one included), in both cases one that none of its parents had, `review-rules` SHALL print `review rules: delivery.base changed by this change` and exit 1. An unreadable config there is an empty value, and a commit whose parents a shallow clone cuts off SHALL not count.

#### Scenario: A worktree empties the base of the integration branch
- **WHEN** `delivery.base: dev` is set only on `dev`, the main checkout is on `dev`, and a change cut from `dev` in a linked worktree removes `delivery.base` from the config, committed, staged or only in the working tree
- **THEN** the command run in the worktree prints `review rules: delivery.base changed by this change` and exits 1, not the rules of `origin/HEAD`

#### Scenario: The change names the default branch instead
- **WHEN** the same change commits `delivery.base: main`, at once or after a commit without the key or the file, or merges `main` and takes its config, and the config at the tip of `origin/HEAD` says `delivery.base: main`
- **THEN** the command run in the worktree prints `review rules: delivery.base changed by this change` and exits 1

#### Scenario: The integration branch was released and merged back
- **WHEN** `dev` with `delivery.base: dev` was merged into `main`, which kept its own config, then `main` into `dev`, and a change cut from `dev` names `main` or, when `main` has no key, empties it, committed or not
- **THEN** the command prints `review rules: delivery.base changed by this change` and exits 1

#### Scenario: A shallow clone
- **WHEN** `main` moved from `delivery.base: old` to `main` after the change was cut, the change merged `main`, and the clone is so shallow that the commit at its edge still says `old`
- **THEN** the command prints the rules at the merge base with `main` and exits 0

#### Scenario: Another base set and taken back
- **WHEN** the base is `main`, and the change commits `delivery.base: old` and then `delivery.base: main` again
- **THEN** the command prints `review rules: delivery.base changed by this change` and exits 1: the two commits look like a change that leaves `old`

#### Scenario: A broken config fixed on the way
- **WHEN** a commit of the change writes the line `nonsense` into the config, the next one restores it, and the base is `main`
- **THEN** the command prints the rules at the merge base with `main` and exits 0

#### Scenario: The base branch itself had another base
- **WHEN** `dev` said `delivery.base: dev`, then `main`, then `dev` again, and a change cut before that merges `dev`
- **THEN** the command prints the rules at the merge base with `dev` and exits 0

#### Scenario: A hotfix beside an integration branch
- **WHEN** `delivery.base: dev` is set only on `dev`, the main checkout is on `dev`, and a linked worktree is cut from `main`, whose config has no `delivery.base`
- **THEN** the command run in the worktree prints the rules at the merge base with `origin/HEAD` and exits 0

#### Scenario: The default branch changed its base
- **WHEN** `main` had `delivery.base: old` or no key, then commits `delivery.base: main`, and the change was cut after that commit, or before it and merges `main`
- **THEN** the command prints the rules at the merge base with `main` and exits 0

#### Scenario: A hotfix merged into a change of the integration branch
- **WHEN** `dev` says `delivery.base: dev` and `main` says `delivery.base: main`, both on `origin`, and a change cut from `dev` merges a commit of `main` and keeps its own config
- **THEN** the command prints the rules at the merge base with `dev` and exits 0

### Requirement: An unconfirmed base is named
When `delivery.base` counts with no source outside the change to compare it with, and it is not the name of the default branch, `review-rules` SHALL print `base not confirmed: only this checkout names delivery.base <value>` as its first line, then the rules, and exit 0. A refusal SHALL print no such line.

#### Scenario: An ignored config names an own branch
- **WHEN** `solo-sdd/config` is ignored in the only checkout, no config is at the tip of the default branch, and the config says `delivery.base: x`, a branch the change made at its own commit
- **THEN** the first line is `base not confirmed: only this checkout names delivery.base x`, the rules follow, and the command exits 0

#### Scenario: A trunk no other branch confirms
- **WHEN** there is no `origin`, no `main` and no `master`, and the tracked config of the only checkout says `delivery.base: trunk`
- **THEN** the first line is `base not confirmed: only this checkout names delivery.base trunk`, and the rules at the merge base with `trunk` follow

#### Scenario: No rules and no confirmation
- **WHEN** the same ignored config names `x`, and no `REVIEW.md` is at the base
- **THEN** the output is that first line and then `review rules: none`, and the command exits 0

#### Scenario: The default branch by its name
- **WHEN** `solo-sdd/config` is ignored in the only checkout and says `delivery.base: main`, and `origin/HEAD` or, without `origin`, the local default branch is `main`
- **THEN** no line starts with `base not confirmed`
