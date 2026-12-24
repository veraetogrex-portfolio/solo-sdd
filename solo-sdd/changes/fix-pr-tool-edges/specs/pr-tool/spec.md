## MODIFIED Requirements

### Requirement: PR merge
`sdd-pr.py merge <url> <method> <hash>` SHALL merge the PR by a GitHub REST API request as the current `gh` login with the method and `sha` `<hash>`, not `gh pr merge`. Before it every PR check SHALL have passed (`pass` or `skipping`), else code 1 "CI not green" without a request (an owner bypass skips GitHub's own check); no checks pass only under `delivery.require-ci: off`. `merge` takes an optional `--title <title>`. An API refusal gives code 1 with the reason text.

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
- **WHEN** the merge passed, the PR head lies in this repository, and `delivery.delete-branch` is not `off`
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
- **WHEN** the PR's head branch is `fix#2`
- **THEN** the branch delete after the merge requests `git/refs/heads/fix%232`, and the compare path encodes both names
