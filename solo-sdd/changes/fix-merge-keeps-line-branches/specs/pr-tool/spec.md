## ADDED Requirements

### Requirement: Line branches stay after a merge
After a merge `sdd-pr.py merge` and `land` SHALL never delete, on the remote or locally, a line branch by the main folder's settings: `delivery.base`, a branch `delivery.promote` names (an entry ending in `*` covers that prefix), or the default branch: that of `origin/HEAD`, else the folder's current one. This limits the deletions of PR merge and Land after green. When only this rule keeps the remote branch, `merge` SHALL print `branch <name> kept: a line branch` after the merge line, code 0.

#### Scenario: A promotion PR
- **WHEN** `delivery.base` is `dev`, `delivery.promote` is `main`, and `merge` merges the PR `dev` → `main`
- **THEN** code 0, there is no branch deletion request, and the line after the merge line is `branch dev kept: a line branch`

#### Scenario: A promotion between later stages
- **WHEN** `delivery.promote` is `staging, release/*, main`, and `merge` merges the PR `release/1.10.0` → `main`, or `staging` → `release/1.10.0`
- **THEN** there is no branch deletion request

#### Scenario: The default branch as the head
- **WHEN** `delivery.base` is empty, the main folder's `origin/HEAD` is `main`, and `merge` merges the PR `main` → `stable`
- **THEN** there is no branch deletion request

#### Scenario: No origin/HEAD
- **WHEN** `delivery.base` is empty, the main folder has no `origin/HEAD` and is on `trunk`, and `merge` merges the PR `trunk` → `stable`
- **THEN** there is no branch deletion request

#### Scenario: A change branch in a team project
- **WHEN** `delivery.base` is `dev`, `delivery.promote` is `staging, release/*, main`, and `merge` merges the PR `change/x` → `dev`
- **THEN** the deletion of `change/x` is requested once

#### Scenario: A line branch under the branch prefix
- **WHEN** `delivery.branch-prefix` is `team/`, `delivery.base` is `team/dev`, and `land` finishes the MERGED PR `team/dev` → `main`
- **THEN** code 0, and the local branch `team/dev` stays, with no line about it: `land` prints its usual lines

## MODIFIED Requirements

### Requirement: PR merge
`sdd-pr.py merge <url> <method> <hash>` SHALL merge the PR by a GitHub REST API request as the current `gh` login with the method and `sha` `<hash>`, not `gh pr merge`. Before it every PR check SHALL have passed (`pass` or `skipping`), else code 1 "CI not green" without a request (an owner bypass skips GitHub's own check); no checks pass only under `delivery.require-ci: off`. `--title <title>` is optional. API paths SHALL URL-encode branch names. An API refusal: code 1 with the reason text.

#### Scenario: The PR is closed by a rule with an owner bypass
- **WHEN** the PR checks are green, `gh pr merge` would refuse because of the rule "only the owner merges", and the `gh` login is the owner with the bypass right
- **THEN** `merge` ends with code 0 and prints `PR #<n> <url> merged (squash)`

#### Scenario: CI not green
- **WHEN** a required PR check failed, and the `gh` login is the owner with the bypass right
- **THEN** code 1 "CI not green", the merge request is not sent, the PR is open

#### Scenario: No checks
- **WHEN** `gh pr checks` failed, or returned no check while `delivery.require-ci` is `on`
- **THEN** code 1 "CI not green", the merge request is not sent, the PR is open

#### Scenario: GitHub refused
- **WHEN** the checks passed, and the API answers with a refusal, for example 409 because of `sha`
- **THEN** code 1, the reason text from the response, the PR is open

#### Scenario: The branch could not be deleted
- **WHEN** the merge passed, and deleting the remote branch returned an error
- **THEN** code 0, the merge summary line and a separate line about the undeleted branch

#### Scenario: A PR branch from a fork
- **WHEN** the merge passed, and the PR head lies in a fork
- **THEN** code 0, there is no branch deletion request

#### Scenario: An empty title
- **WHEN** `--title` is not passed, and PR #118 has an empty title or `gh pr view` failed
- **THEN** code 1, the merge request is not sent, the PR is open; a commit " (#118)" does not get into the main branch

#### Scenario: The title from the local commit
- **WHEN** `merge <url> squash <hash> --title "fix(222-ooxml): read templates"` for PR #118
- **THEN** the commit in the main branch is named "fix(222-ooxml): read templates (#118)", the PR title is not requested for this

#### Scenario: The previous checks before the request
- **WHEN** the PR is already merged, `<hash>` is not the PR head or main moved ahead
- **THEN** respectively code 0, code 1 or code 5; these checks go before the merge request, as before

#### Scenario: The branch is deleted after merge
- **WHEN** the merge passed, the PR head lies in this repository and is no line branch, and `delivery.delete-branch` is not `off`
- **THEN** the remote branch is deleted by a separate request

#### Scenario: GitHub already deleted the branch
- **WHEN** the branch deletion request returned 404 or 422
- **THEN** GitHub already deleted the branch: no line about it is printed, code 0

#### Scenario: Why a fork branch is not deleted
- **WHEN** the PR head lies in a fork, and this repository has a branch with the same name
- **THEN** the script does not delete it: the PR branch does not live in this repository, and the same name here is someone else's branch

#### Scenario: No checks with CI optional
- **WHEN** `delivery.require-ci` is `off`, and `gh pr checks` returned no check
- **THEN** the merge request is sent, code 0

#### Scenario: The branch kept
- **WHEN** the merge passed, and `delivery.delete-branch` is `off`
- **THEN** there is no branch deletion request, code 0

#### Scenario: A branch name with a hash
- **WHEN** the PR's head branch is `change/fix#2`
- **THEN** the branch delete after the merge requests `git/refs/heads/change/fix%232` (the `/` is kept), and the branch `change/fix` stays

#### Scenario: A base branch name with a hash
- **WHEN** the PR's base branch is `rel#1` and `merge` asks how far the head is behind it
- **THEN** the request path is `compare/rel%231...<hash>`: the base name is encoded, the head is a commit hash
