## ADDED Requirements

### Requirement: The base setting is confirmed outside the change
A non-empty `delivery.base` of an indexed config SHALL count only when a source outside the change has the same value: the main checkout's config, in a linked worktree, or the config at the tip of `origin/HEAD`; a missing file or key there is an empty value. When a source exists and none agrees, `review-rules` SHALL print `review rules: delivery.base changed by this change` and exit 1; when neither exists (no main checkout to read, no `origin/HEAD`), the value SHALL count.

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
- **WHEN** the config at the tip of `origin/HEAD` says `delivery.base: dev`, and the change branch is cut from `dev` in the only checkout
- **THEN** the command prints the rules at the merge base with `dev` and exits 0

#### Scenario: One checkout and no remote
- **WHEN** there is no `origin`, the tracked config says `delivery.base: main`, and the change branch is in the only checkout
- **THEN** the command prints the rules at the merge base with `main` and exits 0

#### Scenario: Only the integration branch names itself
- **WHEN** `delivery.base: dev` is set only on `dev`, the config at the tip of `origin/HEAD` has no `delivery.base`, and the change branch is cut from `dev` in the only checkout
- **THEN** the command prints `review rules: delivery.base changed by this change` and exits 1, since nothing outside the change names `dev`

#### Scenario: The remote's default branch is gone
- **WHEN** `origin/HEAD` names a remote branch that `git fetch --prune` removed, and the tracked or ignored config of a linked worktree and the main checkout's both say `delivery.base: main`
- **THEN** the command run in the worktree prints the rules at the merge base with `main` and exits 0, as with no `origin/HEAD`

### Requirement: An unindexed config without a main checkout
An unindexed `solo-sdd/config` whose base is not taken from a main checkout (the only checkout, or a linked worktree that reads its own config) SHALL be compared with the config at the tip of `origin/HEAD` when both files exist: with another `delivery.base`, a missing key being empty, `review-rules` SHALL print `review rules: delivery.base changed by this change` and exit 1. With no `origin/HEAD` or no config at its tip, its own value SHALL count.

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
When `review-rules` compares `delivery.base` with the main checkout's config and the config at the tip of `origin/HEAD`, it SHALL read every one of them that exists: one that is broken, not in UTF-8 or not a file SHALL give one `review rules: <reason>` line naming `solo-sdd/config` and exit 1, also when the other has the same value.

#### Scenario: A broken config on the default branch
- **WHEN** the config at the tip of `origin/HEAD` got the line `nonsense`, bytes not in UTF-8 or a folder in its place after the change branch was cut, and the tracked or ignored config of the only checkout says `delivery.base: main`
- **THEN** the command prints one line that starts with `review rules: ` and names `solo-sdd/config`, and exits 1

#### Scenario: One source agrees and the other is broken
- **WHEN** the tracked config of a linked worktree says `delivery.base: main`, and of the main checkout's config and the config at the tip of `origin/HEAD` one says the same and the other holds the line `nonsense`
- **THEN** the command run in the worktree prints one line that starts with `review rules: ` and names `solo-sdd/config`, and exits 1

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
- **WHEN** `solo-sdd/config` is ignored, the main checkout's and the worktree's copies both say `delivery.base: dev`, and the config at the tip of `origin/HEAD` says `delivery.base: main`
- **THEN** the command run in the worktree prints the rules at the merge base with `dev` and exits 0
