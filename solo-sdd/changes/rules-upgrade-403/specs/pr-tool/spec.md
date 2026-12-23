## ADDED Requirements

### Requirement: Rulesets not in the plan
`sdd-pr.py` SHALL count a branch rules request (`rules/branches/<branch>`) refused with HTTP 403 and the message "Upgrade to GitHub Pro or make this repository public" as a branch without rulesets, and SHALL still read the classic protection of `branches/<branch>`; any other failure of either request SHALL leave the rules unread, as in Required checks in CI wait.

#### Scenario: Rulesets not in the plan
- **WHEN** the repository is private on GitHub Free, the rules request answers HTTP 403 "Upgrade to GitHub Pro or make this repository public to enable this feature.", the branch description shows no required check, `delivery.require-ci` is `off`, and the PR has no checks
- **THEN** `wait` prints `CI: none` without a warning, code 0, and `merge` sends the merge request

#### Scenario: Another 403 of the rules request
- **WHEN** the rules request answers HTTP 403 with another message (`Forbidden`, `Resource not accessible by integration`), `delivery.require-ci` is `off`, and the PR has no checks
- **THEN** the rules stay unread: `wait` prints the warning and `CI: infra` with "no checks", code 4, and `merge` sends no merge request

#### Scenario: The threshold of a check that did not start
- **WHEN** a required check is not in the list or is `pending` for more than `delivery.ci-stuck` seconds (default 300) after all others finished
- **THEN** the result is `infra` (code 4) with the line "required check did not start: <name>"

#### Scenario: Restarting a check that did not start
- **WHEN** `wait` gave the result "required check did not start"
- **THEN** the dispatcher restarts CI with one empty commit in the change branch and a new wait, not with `gh run rerun`: such a check has no failed run

#### Scenario: CI optional with a required check
- **WHEN** `delivery.require-ci` is `off`, the base branch requires `PR title`, and the PR has no checks
- **THEN** the result is `infra` with "required check did not start: PR title", not `none`: `none` needs a base branch that requires no check

#### Scenario: Checks not read with required checks
- **WHEN** the base branch requires `PR title`, and every `gh pr checks` call of `wait` fails until the deadline
- **THEN** the result is `CI: infra` with `checks not read: <the gh error>`, code 4, and no line "required check did not start"

