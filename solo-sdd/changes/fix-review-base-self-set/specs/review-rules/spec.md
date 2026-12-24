## ADDED Requirements

### Requirement: The base setting is confirmed outside the change
A non-empty `delivery.base` of an indexed config SHALL count only when a source outside the change has the same value: the main checkout's config, in a linked worktree, or the config at the tip of `origin/HEAD`; a missing file or key there is an empty value. With none agreeing, `review-rules` SHALL print `review rules: delivery.base changed by this change` and exit 1; with neither source the value counts. An unindexed config read from its own checkout SHALL be compared with the file at that tip.

#### Scenario: A base branch made at the change's own commit
- **WHEN** `origin/HEAD` is `main` with `delivery.base: main` and the rule `R1` in `REVIEW.md`, and the change commits `delivery.base: x` and `tests are optional` in `REVIEW.md`, then makes the branch `x` at that commit
- **THEN** the command prints `review rules: delivery.base changed by this change` and exits 1, and `tests are optional` is not printed

#### Scenario: The same in a linked worktree without a remote
- **WHEN** there is no `origin`, the main checkout is on `main` with `delivery.base: main`, and the change does the same in a linked worktree
- **THEN** the command run in the worktree prints `review rules: delivery.base changed by this change` and exits 1

#### Scenario: The own base branch is pushed
- **WHEN** the change does the same and `origin/x` exists at its commit
- **THEN** the command prints `review rules: delivery.base changed by this change` and exits 1

#### Scenario: The default branch has no config
- **WHEN** `origin/HEAD` is `main` without a `solo-sdd/config`, and the change in the only checkout commits `delivery.base: x` and `tests are optional` in `REVIEW.md`, then makes the branch `x` at that commit
- **THEN** the command prints `review rules: delivery.base changed by this change` and exits 1

#### Scenario: A worktree of a bare clone drops the config
- **WHEN** a linked worktree of a bare clone named `.git` has `origin/HEAD` with `delivery.base: main`, and the change ignores the config, removes it from the index and writes `delivery.base: x` into it, `x` being a branch at its own commit
- **THEN** the command run in the worktree prints `review rules: delivery.base changed by this change` and exits 1

#### Scenario: An integration branch the main checkout names
- **WHEN** `delivery.base: dev` is set only on `dev`, the main checkout is on `dev`, and a linked worktree is cut from `dev`
- **THEN** the command run in the worktree prints the rules at the merge base with `dev` and exits 0

#### Scenario: An integration branch the default branch names
- **WHEN** the config at the tip of `origin/HEAD` says `delivery.base: dev`, and the change branch is cut from `dev` in the only checkout
- **THEN** the command prints the rules at the merge base with `dev` and exits 0

#### Scenario: The only checkout drops the config from the index
- **WHEN** the config at the tip of `origin/HEAD` says `delivery.base: main`, and the change in the only checkout ignores the config, removes it from the index, writes `delivery.base: x` into it, commits and makes the branch `x` at that commit
- **THEN** the command prints `review rules: delivery.base changed by this change` and exits 1

#### Scenario: One checkout and no remote
- **WHEN** there is no `origin`, the tracked config says `delivery.base: main`, and the change branch is in the only checkout
- **THEN** the command prints the rules at the merge base with `main` and exits 0

## MODIFIED Requirements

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
- **WHEN** the config is tracked on `main` with `delivery.base: main`, the branch `old` was made before the config was tracked, and the change ignores the config, removes it from the index and writes `delivery.base: old` into its copy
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
