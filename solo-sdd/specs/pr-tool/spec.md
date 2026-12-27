# pr-tool Specification

## Purpose
The script `sdd-pr.py` runs a change's PR for the dispatcher: opens it, waits for CI and merges it, printing one summary line per step.

## Requirements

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
- **WHEN** the merge passed, the PR head lies in this repository and is no line branch, the default branch was read, and `delivery.delete-branch` is not `off`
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

### Requirement: Required checks in CI wait
`sdd-pr.py wait <url>` SHALL take the required checks of the PR's base branch from the GitHub branch rules (`rules/branches/<branch>`) and the classic protection visible in the branch description (`branches/<branch>`), without requests that need admin rights. The `green` result SHALL be printed only when every required check is among the PR checks and passed (`pass` or `skipping`), and there are no failed or cancelled ones.

#### Scenario: A required check did not start
- **WHEN** the checks `Checks` and `CodeQL` passed, and the required `PR title` hangs `pending` 300 s after they finished
- **THEN** `wait` prints `CI: infra` and "required check did not start: PR title", code 4, without waiting for the `delivery.ci-timeout` deadline (default 1200 s)

#### Scenario: A required check is not in the list
- **WHEN** all PR checks passed, and the required `PR title` is not among them for 300 s
- **THEN** the result is `infra` with its name, not `green`

#### Scenario: No required checks
- **WHEN** the base branch has neither a ruleset nor classic protection, and all PR checks passed
- **THEN** the result is `green` without a warning

#### Scenario: The rules cannot be read
- **WHEN** the branch rules request returned an error other than the plan 403 of Rulesets not in the plan, and all PR checks passed
- **THEN** the result is `green` and a warning line that the required checks were not checked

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

### Requirement: Ship and land
`sdd-pr.py ship <MAIN> <WORKTREE> <main> <title>` SHALL update the `WORKTREE` branch from `origin/<main>`, run `sdd-worktree.py refresh`, push the branch, open or update the PR and wait for CI by the rules of `wait`; no step runs after a failed one.

#### Scenario: ship codes
- **WHEN** `ship` finished
- **THEN** code 0 means `green` (or `none` under `delivery.require-ci: off`), 3 `red`, 4 `infra`, 6 a conflict (the merge undone, the files named, no push), 1 a step failure with its name

#### Scenario: A conflict on refresh
- **WHEN** `sdd-worktree.py refresh` in `ship` returned code 3 and left conflict markers in `WORKTREE`
- **THEN** code 6, the files are named, no push

#### Scenario: Finding sdd-worktree.py
- **WHEN** `ship` looks for `sdd-worktree.py` in the script's own folder under the names `sdd-worktree.py` and `sdd_worktree.py`, and neither exists
- **THEN** code 1, the step `refresh`

#### Scenario: Steps after a failed one
- **WHEN** one of the `ship` steps failed
- **THEN** no next step runs

#### Scenario: The push failed
- **WHEN** the branch push in `ship` ended with an error
- **THEN** code 1, the summary line names the push step and the reason, the CI wait does not start

#### Scenario: A conflict on update
- **WHEN** updating the branch from `origin/main` in `ship` gives a conflict in `docs/cli.md`
- **THEN** the merge in `WORKTREE` is undone, code 6, the line names `docs/cli.md`, no push

### Requirement: Land after green
`sdd-pr.py land <MAIN> <WORKTREE> <url> <method>` SHALL merge the PR (requirement PR merge) with the `sha` of the `WORKTREE` head, then pull the main folder, run `sdd-worktree.py transport`, `remove` and delete the branch `change/<id>` unless `delivery.delete-branch` is `off`, stopping at the first failure with the step name.

#### Scenario: The merge title
- **WHEN** `land` merges by `squash` or `merge` a PR whose title is "add-x: archived", and the branch's last own commit is "tests: a CI fix"
- **THEN** the commit in the main branch is named "add-x: archived (#<n>)"; an empty PR title gives code 1 without a merge

#### Scenario: The head is a service commit
- **WHEN** `land` merges by `squash` or `merge`, and the `WORKTREE` head is a merge commit of an update from `origin/main` or an empty CI restart commit
- **THEN** the commit title in the main branch is the PR title, and `sha` stays the head

#### Scenario: The order of steps after merge
- **WHEN** the PR is merged
- **THEN** the main folder gets `fetch` and `merge --ff-only`, then `sdd-worktree.py transport`, `remove` and deleting the branch `change/<id>` run

#### Scenario: land codes
- **WHEN** `land` finished
- **THEN** code 0 means everything done, 5 main moved ahead and nothing is merged, 1 the merge failed and the main folder is untouched, 7 the PR is merged but a step after merge failed ("merged, not finished: <step>")

#### Scenario: A repeated land after code 7
- **WHEN** `land` is repeated after code 7 and sees the PR in the MERGED state
- **THEN** the merge is skipped, the run continues from the first unfinished step; no `WORKTREE` folder means `transport` and `remove` are skipped; no branch `change/<id>` means code 0

#### Scenario: The merge failed
- **WHEN** in `land` the GitHub API refused the merge
- **THEN** code 1, the steps `fetch`, `transport` and cleanup did not run, the main folder is unchanged

#### Scenario: Main moved ahead
- **WHEN** before the merge in `land` main holds commits that are not in the PR branch
- **THEN** code 5, the PR is not merged, `WORKTREE` and the branch are in place

#### Scenario: A failure after merge
- **WHEN** the PR is merged, and `transport` returned code 3
- **THEN** code 7 "merged, not finished: transport", the cleanup did not run; a repeated `land` does not merge again and starts with `transport`

#### Scenario: A repeated land with the branch kept
- **WHEN** `delivery.delete-branch` is `off`, the PR is MERGED, there is no `WORKTREE` folder, and `change/<id>` exists
- **THEN** code 0, the branch stays

### Requirement: Code scanning in CI wait
When all PR checks passed and `delivery.code-scanning` is not `off`, `sdd-pr.py wait <url>` SHALL request the open GitHub code scanning alerts on the PR (`ref=refs/pull/<n>/merge`, `state=open`): under `gate` (default) at least one gives the result `codeql`, code 8, none gives `green`; under `warn` the result is `green`, code 0, with the alert lines. `off` sends no request: `green`, no alert line. `sdd-pr.py ship` SHALL pass code 8 as is.

#### Scenario: The format of alert lines
- **WHEN** the result is `codeql`
- **THEN** at most 20 lines of the form "#<number> <rule> <file>:<line> <text>" are printed

#### Scenario: Signs of disabled scanning
- **WHEN** the answer to the alerts request is 403 with text about Advanced Security or code scanning, or 404
- **THEN** the result is `green` without lines

#### Scenario: Another query failure
- **WHEN** the alerts request ended with another error
- **THEN** the result is `green` and one line "code scanning alerts not checked"

#### Scenario: ship passes code 8
- **WHEN** `wait` inside `ship` returned code 8
- **THEN** `ship` ends with code 8 unchanged

#### Scenario: An open alert
- **WHEN** all PR checks passed, and the PR has an open alert `js/bad-code-sanitization` in `src/check.ts:102`
- **THEN** `wait` prints `CI: codeql` and a line with the number, the rule and `src/check.ts:102`, code 8

#### Scenario: Scanning is not enabled
- **WHEN** the checks passed, and the alerts request returned 403 "Advanced Security must be enabled" or 404
- **THEN** the result is `green`, code 0, without extra lines

#### Scenario: A query failure
- **WHEN** the checks passed, and the alerts request returned 500
- **THEN** the result is `green`, code 0, the line "code scanning alerts not checked"

#### Scenario: Many alerts
- **WHEN** the PR has 45 open alerts
- **THEN** the result is `codeql`, code 8, 20 explanation lines

### Requirement: PR merge commit title
For the methods `squash` and `merge` the commit title of `sdd-pr.py merge` SHALL be the value of `--title`, and without it the PR title from the same `gh pr view` response by which the head is checked; " (#<n>)" is appended unless the title already ends with it. An empty title or a failure of this request gives code 1 without a merge request.

#### Scenario: The PR title without --title
- **WHEN** `merge <url> squash <hash>` without `--title` for PR #7 with the title "Add stats"
- **THEN** the commit in the main branch is named "Add stats (#7)"

#### Scenario: The number is already there
- **WHEN** `merge <url> squash <hash> --title "Add stats (#7)"` for PR #7
- **THEN** the commit is named "Add stats (#7)"; a title that ends with "(#6)" gets " (#7)"

### Requirement: Owner-only paths gate
Before the merge request `sdd-pr.py merge` and `land` SHALL check the PR files, old names of renamed ones too, against `.github/workflows/**` and the `delivery.owner-only` patterns of the main folder, never of the PR or WORKTREE (`*` within a name, `**` across folders). A match, an edit of the "Owner only:" item or of `solo-sdd/config` gives code 8 "waits for the owner: <paths>", no merge request, the PR open. Broken settings give code 1; an `AGENTS.md` that cannot be opened gives no items.

#### Scenario: A CI edit
- **WHEN** a green PR changes `.github/workflows/ci.yml`
- **THEN** code 8 with this path, the PR is open, no merge is requested

#### Scenario: An owner path
- **WHEN** "Delivery" has "Owner only: `global/work_hooks.py`", and the PR changes this file
- **THEN** code 8 with `global/work_hooks.py`

#### Scenario: A change shortens the list
- **WHEN** the PR removes a path from the item "Owner only:" in `AGENTS.md`
- **THEN** code 8: the item is checked by the main folder's `AGENTS.md`, and an edit of the item itself waits for the owner

#### Scenario: land and AGENTS.md outside git
- **WHEN** `AGENTS.md` is ignored by git, and in the WORKTREE `AGENTS.md` the item "Owner only:" differs from the main folder
- **THEN** `land` returns code 8: the transfer after merge would bring this item into the main folder

#### Scenario: The file list failed
- **WHEN** the PR files request failed or returned something other than JSON
- **THEN** code 1, no merge is requested, the PR is open

#### Scenario: Owner paths from the config
- **WHEN** the main folder's `solo-sdd/config` has `delivery.owner-only: deploy/**`, and a green PR changes `deploy/prod.yml`
- **THEN** code 8 with `deploy/prod.yml`

#### Scenario: A PR edits the config
- **WHEN** a green PR changes the line `delivery.merge-by: human` of `solo-sdd/config` to `agent`
- **THEN** code 8 with `solo-sdd/config`, no merge is requested, also when a checklist covering it is ticked and approved by another account

#### Scenario: The config outside git
- **WHEN** `solo-sdd/config` is ignored by git, and the WORKTREE copy was edited or deleted after setup
- **THEN** `land` returns code 8 with `solo-sdd/config`: the transfer after merge would bring the copy into the main folder; an owner edit of the main copy alone, or a tracked config the branch does not change, merges

#### Scenario: Broken settings
- **WHEN** line 2 of the main folder's `solo-sdd/config` is not `key: value`, and a green PR changes `deploy/prod.yml`
- **THEN** code 1 naming `solo-sdd/config:2`, no merge is requested, the PR is open: the gate never falls back to fewer paths

### Requirement: Base branch from settings
`sdd-pr.py open`, `ship` and `land` and `sdd-worktree.py setup` SHALL use `delivery.base` as the target and the start of a change branch; without the key, the remote's default branch as before. Unreadable settings SHALL exit 1 with the reason, never fall back.

#### Scenario: Integration into dev
- **WHEN** `delivery.base: dev` and the dispatcher prepares and ships a change
- **THEN** the worktree starts from `origin/dev`, the PR targets `dev`, `land` pulls `dev`

#### Scenario: Broken settings
- **WHEN** `solo-sdd/config` has a broken line and `sdd-pr.py ship` runs
- **THEN** exit 1 naming the line; no PR targets the default branch by mistake

### Requirement: Promotion PR
`sdd-pr.py promote <from> <to>` SHALL open a PR from `<from>` to `<to>` or print the URL of an open one, and SHALL NOT merge it. `<to>` given as `release/*` SHALL resolve to the newest existing `release/` branch by version; none existing SHALL exit 1 with a message.

#### Scenario: Next step
- **WHEN** `promote dev staging` runs and no such PR is open
- **THEN** a PR from `dev` to `staging` is opened, its URL printed, nothing merged

#### Scenario: Release pattern
- **WHEN** `release/1.9.0` and `release/1.10.0` exist and `promote staging release/*` runs
- **THEN** the PR targets `release/1.10.0`

### Requirement: Human merge mode
With `delivery.merge-by: human`, `sdd-pr.py merge` and `land` SHALL NOT merge: they SHALL exit with code 8 and `waits for human merge: <url>`, leaving the PR open. `land <MAIN> <WORKTREE> <url> --after-merge` SHALL check the PR is merged, then pull, carry the artifacts and remove the worktree and branch; an unmerged PR SHALL exit 8 again. This gate SHALL apply before Land after green, like Owner-only paths gate.

#### Scenario: Agent tries to merge
- **WHEN** `merge-by: human` and `sdd-pr.py land` runs on a green PR
- **THEN** code 8, the PR stays open, the worktree stays

#### Scenario: After a person merged
- **WHEN** a person merged the PR and `land --after-merge` runs
- **THEN** the main folder is pulled, the worktree and the branch are removed, code 0

#### Scenario: After-merge on an open PR
- **WHEN** the PR is still open and `land --after-merge` runs
- **THEN** code 8, `waits for human merge: <url>`, the worktree stays

### Requirement: Path checklists
When a PR's files match `checklist.<name>.paths`, `sdd-pr.py open` and `ship` SHALL add to the PR body a section `## Checklist: <name>` with the items of `checklist.<name>.file`. `merge` and `land` SHALL exit with code 8 and `checklist <name>: <n> open items` while an item of the section is unticked.

#### Scenario: Billing touched
- **WHEN** `checklist.money-safety.paths: billing/**` and the PR changes `billing/charge.py`
- **THEN** the PR body has `## Checklist: money-safety` with the file's items

#### Scenario: Open items
- **WHEN** two of five items are unticked and `land` runs
- **THEN** code 8, `checklist money-safety: 2 open items`, nothing merged

#### Scenario: All ticked
- **WHEN** a person ticked every item
- **THEN** `land` merges as usual

#### Scenario: No checklist path
- **WHEN** the PR touches no path of any checklist
- **THEN** the body gets no section and `land` merges as usual

#### Scenario: A section edited away
- **WHEN** the PR changes `billing/charge.py` and its body has no `## Checklist: money-safety` section
- **THEN** `merge` counts every item of the file as open: code 8, nothing merged

#### Scenario: A repeated ship keeps the ticks
- **WHEN** the PR body already has `## Checklist: money-safety` with ticked items and `ship` runs again
- **THEN** the section is not rewritten; only a matching checklist without a section is appended

#### Scenario: The PR edits the checklist itself
- **WHEN** the PR changes only `docs/checklists/money-safety.md` or only `solo-sdd/config`
- **THEN** the section is added: a checklist's own file and the settings file are among its paths, and the settings and the file are read from the main folder, not from the PR

#### Scenario: A broken checklist
- **WHEN** a checklist has only one of its two keys, or its file is unreadable or holds no `- [ ]` item, and `open`, `ship` or `merge` runs
- **THEN** code 1 naming the checklist, before the push or the merge request

#### Scenario: A section emptied or replaced
- **WHEN** the PR changes `billing/charge.py` and its section holds only the heading, a `- [x]` line that is not in the file, or the file's items with the unticked ones removed
- **THEN** every item of the file not ticked with its own text counts as open: code 8, nothing merged

### Requirement: Checklist approval
When a PR has a checklist by Path checklists, `merge` and `land` SHALL exit with code 8 and `checklist <name>: no approval on <sha>` until GitHub lists an `APPROVED` review on the PR's head commit by an account other than the PR author, besides the open items gate. A review read that fails or returns data it cannot parse SHALL count as no approval.

#### Scenario: Ticked but not approved
- **WHEN** every item of `## Checklist: money-safety` is ticked and the PR has no approving review
- **THEN** `land` exits 8 with `checklist money-safety: no approval on <sha>`, nothing merged

#### Scenario: Approved on the head commit
- **WHEN** every item is ticked and another account approved the head commit
- **THEN** `land` merges as usual

#### Scenario: Approval before a new commit
- **WHEN** the approval is on an earlier commit and the branch got a new one
- **THEN** code 8: the approval does not cover the head commit

#### Scenario: The author's own review
- **WHEN** the only review is by the PR author, or a later review of the same account requests changes
- **THEN** code 8: only the latest review of each other account counts, and it must be `APPROVED`

#### Scenario: Reviews cannot be read
- **WHEN** the reviews call fails, times out or returns something other than a list of reviews
- **THEN** code 8 with the reason that the reviews were not read, nothing merged

#### Scenario: No checklist path
- **WHEN** the PR touches no path of any checklist
- **THEN** no review is required and `land` merges as usual

### Requirement: Ship through the PR tool
In a project with a `solo-sdd/` tree whose delivery mode (step 1 of `/ship`) is `pr`, the `/ship` skill SHALL open, wait for and merge the PR with `sdd-pr.py open`, `wait` and `merge` and SHALL NOT call `gh pr create` or `gh pr merge` itself. Code 5 from `merge` SHALL update the branch from main, push and repeat `wait` and `merge`; code 8 SHALL end the skill with the printed reason, the PR left open for the owner; code 1 SHALL end it as not done with the reason.

#### Scenario: A checklist path
- **WHEN** `/ship` runs in a project whose change edits a checklist path and the PR has no approval
- **THEN** the skill reports `checklist <name>: …` from `sdd-pr.py` and stops, the PR is open

#### Scenario: A project without the tree
- **WHEN** `/ship` runs in a repository without `solo-sdd/`
- **THEN** the skill uses `gh pr create` and `gh pr merge` as before

#### Scenario: Main moved ahead
- **WHEN** `sdd-pr.py merge` returns code 5
- **THEN** the skill updates the branch from main, pushes it and runs `wait` and `merge` again

### Requirement: Ship keeps worktree ignored files
Before `sdd-pr.py ship` merges `origin/<main>` into WORKTREE, it SHALL compare the paths that merge writes (the diff from the merge base of WORKTREE's `HEAD` and `origin/<main>` to `origin/<main>`) with the files WORKTREE holds untracked; any match SHALL stop with code 1 and `not shipped: merge would overwrite ignored files in WORKTREE: <paths>`, WORKTREE on its previous commit, the files unchanged, no push and no PR.

#### Scenario: The base branch now tracks an ignored file
- **WHEN** WORKTREE holds an ignored `docs/notes.md`, and `origin/main` gained a commit that tracks `docs/notes.md`
- **THEN** `ship` ends with code 1 naming `docs/notes.md`, the file keeps its text, and nothing is pushed

### Requirement: Overwrite check command
`sdd-pr.py overwrites <WORKTREE> <ref>` SHALL compare, by the same rule as Ship keeps worktree ignored files, the paths merging `<ref>` into WORKTREE writes with the files WORKTREE holds untracked, and change nothing: no match SHALL print nothing with code 0; a match SHALL print `merge would overwrite ignored files in WORKTREE: <paths>` with code 1; a failed git step SHALL print `<step>: <reason>` with code 1, never code 0.

#### Scenario: A branch with its own commit
- **WHEN** WORKTREE's branch has a commit of its own, WORKTREE holds an ignored `solo-sdd/config`, and `<ref>` tracks `solo-sdd/config`
- **THEN** the command ends with code 1 naming `solo-sdd/config`, and the file, the index and `HEAD` are unchanged

#### Scenario: An unknown ref
- **WHEN** `<ref>` names no commit
- **THEN** the command ends with code 1 and the failed step, not code 0

### Requirement: Land passes the kept line
`sdd-pr.py land` SHALL print the stdout of `sdd-worktree.py remove`, which holds its `kept: <folder>: <files>` line, the way it prints the stdout of `transport`, also when `remove` then fails; the code 7 reason of a failed `remove` SHALL come from its stderr.

#### Scenario: The kept line in land
- **WHEN** the PR is merged, `transport` prints `not transported: notes.md`, and `remove` prints `kept: /r/.git/sdd-kept/wt-a-0123456789ab: notes.md`
- **THEN** the `land` stdout has both lines as is, before the `PR #<n> <url> land: done` line, code 0

#### Scenario: Kept, then remove failed
- **WHEN** the worktree is locked (`git worktree lock --reason locked`), so `remove` prints `kept: /r/.git/sdd-kept/wt-a-0123456789ab: notes.md` and ends with code 1
- **THEN** the `land` stdout has the `kept:` line as is, stderr has `merged, not finished: remove: error: git worktree remove: fatal: cannot remove a locked working tree, lock reason: locked`, code 7

### Requirement: Rulesets not in the plan
`sdd-pr.py` SHALL count a branch rules request (`rules/branches/<branch>`) refused with HTTP 403 and the message "Upgrade to GitHub Pro or make this repository public" as a branch without rulesets, and SHALL still read the classic protection of `branches/<branch>`; any other failure of either request SHALL leave the rules unread, as in Required checks in CI wait.

#### Scenario: Rulesets not in the plan
- **WHEN** the repository is private on GitHub Free, the rules request answers HTTP 403 "Upgrade to GitHub Pro or make this repository public to enable this feature.", the branch description shows no required check, `delivery.require-ci` is `off`, and the PR has no checks
- **THEN** `wait` prints `CI: none` without a warning, code 0, and `merge` sends the merge request

#### Scenario: Another 403 of the rules request
- **WHEN** the rules request answers HTTP 403 with another message (`Forbidden`, `Resource not accessible by integration`), `delivery.require-ci` is `off`, and the PR has no checks
- **THEN** the rules stay unread: `wait` prints the warning and `CI: infra` with "no checks", code 4, and `merge` sends no merge request

### Requirement: Owner check of the head item and carried files
One function of `global/sdd_pr.py` SHALL hold the owner check of `merge`, `land` and `land-local`. When the changed files name `AGENTS.md`, old names too, it compares the head commit's "Owner only:" item (none if renamed away) with the main folder's; with WORKTREE it checks the files `transport` would carry or conflict on. A difference or a match gives code 8; an unfetchable head copy, a failed transport plan or a path with a `..` part or a line break gives code 1.

#### Scenario: A renamed Delivery heading
- **WHEN** the main folder's `AGENTS.md` sets "Owner only:" under `## Delivery`, and the PR renames that heading
- **THEN** `merge` gives code 8 naming `AGENTS.md`, no merge request

#### Scenario: A heading added above the item
- **WHEN** the PR adds a `## Notes` heading between `## Delivery` and its "Owner only:" item
- **THEN** `merge` gives code 8 naming `AGENTS.md`, no merge request

#### Scenario: A renamed AGENTS.md
- **WHEN** the main folder's `AGENTS.md` sets "Owner only:" under `## Delivery`, and the PR renames `AGENTS.md` to `old/AGENTS.md`
- **THEN** `merge` gives code 8 naming `AGENTS.md`, no merge request

#### Scenario: The head AGENTS.md cannot be fetched
- **WHEN** the PR changes `AGENTS.md`, and reading it at the head commit fails with anything but "not found" (for `land-local`: `git ls-tree` of the branch fails)
- **THEN** code 1, no merge request, the PR open

#### Scenario: The main AGENTS.md is unreadable
- **WHEN** the main folder's `AGENTS.md` is not UTF-8, or cannot be opened while `merge` runs without a WORKTREE, and the PR changes `AGENTS.md`
- **THEN** the first is compared with its broken bytes replaced, a green PR that changes no item merges; the second counts as one without items: a head whose items give a setting gives code 8, one without them merges

#### Scenario: A head AGENTS.md that is not UTF-8
- **WHEN** the main folder's `AGENTS.md` sets "Owner only:", and the head's `AGENTS.md` holds bytes that are not UTF-8 in that item
- **THEN** the copy is read with replacement characters, the item differs and `merge` gives code 8 naming `AGENTS.md`

#### Scenario: A hostile path in the file list
- **WHEN** the PR file list holds `docs/../global/x.py` or a name with a line break
- **THEN** code 1 naming the unsafe path, no merge request, the PR open

#### Scenario: A transported owner-only path
- **WHEN** `delivery.owner-only` names `notes/**`, `notes/` is ignored and in `worktree.paths`, and WORKTREE changed `notes/plan.md`
- **THEN** `land` gives code 8 naming `notes/plan.md`, nothing is merged or carried

#### Scenario: The transport plan fails
- **WHEN** computing what `transport` would carry raises (a failing `git check-ignore` in WORKTREE)
- **THEN** `land` gives code 1, no merge request, the PR open

#### Scenario: An unopenable main AGENTS.md with a WORKTREE
- **WHEN** the main folder's `AGENTS.md` is ignored by git, exists but cannot be opened, `delivery.merge-by` is `agent`, and `land` of an open PR or `land-local` runs
- **THEN** the transport plan fails: code 1 naming `AGENTS.md`, no merge request, nothing is merged or carried

### Requirement: Owner check right before the transfer
After the merge and before `sdd-worktree.py transport`, `land` and `land-local` SHALL check the files the transfer would now carry or conflict on against the owner-only patterns, `solo-sdd/config` and the settings of `AGENTS.md`. A match or a failed check carries nothing: `land` gives code 7 "merged, not finished: transport", `land-local` undoes the merge and gives code 8, or 1 for a failed check. `land --after-merge`, the step a person runs after merging, carries the files and names them.

#### Scenario: The change widens the transfer
- **WHEN** `delivery.owner-only` names `notes/**`, `notes/` is ignored, the branch adds "Paths: `notes`" to "Working copy" of a tracked `AGENTS.md`, and WORKTREE holds `notes/new.md`
- **THEN** `land` and `land-local` give code 8 naming `AGENTS.md` and `worktree.paths` before the merge; nothing is merged or carried, the main folder has no `notes/new.md`

#### Scenario: The settings file ignored on one side only
- **WHEN** main holds no `solo-sdd/config` and does not ignore it, and WORKTREE ignores its own `solo-sdd/config`
- **THEN** `land-local` gives code 8 naming `solo-sdd/config`, nothing is carried: the check asks what the transfer carries, not what main ignores

#### Scenario: A settings file main tracks
- **WHEN** main tracks `solo-sdd/config`, and WORKTREE holds an ignored copy of it that the transfer would carry
- **THEN** the check before the merge leaves it out and this one decides: `land-local` gives code 8 with the merge undone (under `delivery.local-merge: rebase` code 1 by Rebase keeps worktree ignored files), `land` code 7

#### Scenario: land of a merged PR
- **WHEN** the PR is already merged, and WORKTREE changed the ignored `notes/plan.md` under `delivery.owner-only: notes/**`
- **THEN** `land` with a merge method gives code 7 "transport waits for the owner: notes/plan.md", nothing is carried; `land --after-merge` gives code 0, carries the file and prints "transport carries owner paths: notes/plan.md"

#### Scenario: A carried AGENTS.md of a merged PR
- **WHEN** the PR is already merged, git ignores `AGENTS.md`, and WORKTREE's copy adds "Prepare: `sh x.sh`" under `## Working copy`
- **THEN** `land` with a merge method gives code 7 naming `AGENTS.md` and `worktree.prepare`, nothing is carried

### Requirement: Worktree script messages
When `sdd-worktree.py refresh`, run by `sdd-pr.py ship`, or `transport` or `remove`, run by `land`, ends with code 0, `sdd-pr.py` SHALL print the script's stderr to its own stderr, where the caller of `ship` and `land` reads it.

#### Scenario: A symlink skipped in land
- **WHEN** `transport` in `land` skips a symlinked artifact and ends with code 0
- **THEN** `land` ends with code 0, its stderr names the artifact, its stdout has the `not transported:` line

#### Scenario: A symlink skipped in ship
- **WHEN** `refresh` in `ship` skips a symlinked artifact and ends with code 0
- **THEN** stderr of `ship` names the artifact

### Requirement: Line branches stay after a merge
After a merge `sdd-pr.py merge` and `land` SHALL never delete, on the remote or locally, a line branch: `delivery.base`, a branch `delivery.promote` names (an entry ending in `*` covers that prefix), or the default branch GitHub names. This limits PR merge and Land after green. When only this rule keeps the branch, `merge` SHALL print `branch <name> kept: a line branch`, code 0. GitHub's answer not read keeps a branch no setting names: `branch <name> not deleted: default branch not read`.

#### Scenario: A promotion PR
- **WHEN** `delivery.base` is `dev`, `delivery.promote` is `main`, and `merge` merges the PR `dev` → `main`
- **THEN** code 0, there is no branch deletion request, and the line after the merge line is `branch dev kept: a line branch`

#### Scenario: A promotion between later stages
- **WHEN** `delivery.promote` is `staging, release/*, main`, and `merge` merges the PR `release/1.10.0` → `main`, or `staging` → `release/1.10.0`
- **THEN** there is no branch deletion request

#### Scenario: The default branch as the head
- **WHEN** `delivery.base` is empty, GitHub names the default branch `main`, and `merge` merges the PR `main` → `stable`
- **THEN** there is no branch deletion request

#### Scenario: The default branch not read
- **WHEN** no setting names `main`, GitHub's answer about the default branch fails or is empty, and `merge` merges the PR `main` → `stable`
- **THEN** code 0, there is no branch deletion request, and the line after the merge line starts with `branch main not deleted: default branch not read`

#### Scenario: A change branch, the default branch not read
- **WHEN** GitHub's answer about the default branch fails, and `land` finishes the MERGED PR `change/x` → `main`
- **THEN** code 0, the local branch `change/x` stays, a line starts with `branch change/x not deleted: default branch not read`, and the last lines are the usual ones

#### Scenario: A setting names the branch, the default branch not read
- **WHEN** `delivery.base` is `dev`, GitHub's answer about the default branch fails, and `merge` merges the PR `dev` → `main`
- **THEN** the line after the merge line is `branch dev kept: a line branch`

#### Scenario: The main folder on the change branch
- **WHEN** the main folder has no `origin/HEAD` and is on `change/x`, and `merge` merges the PR `change/x` → `main`
- **THEN** the deletion of `change/x` is requested once

#### Scenario: A change branch in a team project
- **WHEN** `delivery.base` is `dev`, `delivery.promote` is `staging, release/*, main`, and `merge` merges the PR `change/x` → `dev`
- **THEN** the deletion of `change/x` is requested once

#### Scenario: A line branch under the branch prefix
- **WHEN** `delivery.branch-prefix` is `team/`, `delivery.base` is `team/dev`, and `land` finishes the MERGED PR `team/dev` → `main`
- **THEN** code 0, and the local branch `team/dev` stays, with no line about it: `land` prints its usual lines

#### Scenario: Land of an open promotion PR
- **WHEN** the settings are the same, and `land` merges the open PR `team/dev` → `main`
- **THEN** its `merge` step prints `branch team/dev kept: a line branch`, and the local branch `team/dev` stays

### Requirement: Whole list of changed files
Wherever `sdd-pr.py` decides by the files of a pull request (the owner check of `merge` and `land`, the checklist gate, the checklists of `open` and `ship`), it SHALL compare the number of rows GitHub lists, one per changed file and not per name, with the pull request's `changed_files` read in the same step, before any path is matched. Fewer rows SHALL give code 1 with `PR files: <listed> of <count>`, a count it cannot read code 1 with `PR files: count not read`; nothing is merged.

#### Scenario: More files than the answer holds
- **WHEN** a green pull request has 3,001 changed files and the list holds 3,000
- **THEN** `merge` and `land` give code 1 with `PR files: 3000 of 3001`, no merge request, also when a listed path is owner-only

#### Scenario: A renamed file
- **WHEN** a pull request renames one file and edits another, and the list has two rows, one with a previous name
- **THEN** the count matches

#### Scenario: Renames do not fill the count
- **WHEN** the list has 3,000 rows, 1,000 of them renames, and the pull request has 3,001 changed files
- **THEN** the code is 1

#### Scenario: A count that cannot be read
- **WHEN** the request for the count fails, or its answer is empty, `null`, `true`, negative, a fraction or not a number
- **THEN** `merge` gives code 1 with `PR files: count not read`, no merge request

#### Scenario: Checklists of a new pull request
- **WHEN** `open` or `ship` has checklists to match and the list is shorter than the count
- **THEN** the code is 1 with `PR files: <listed> of <count>`, the pull request stays open and its body is not edited

#### Scenario: The way out of the refusal
- **WHEN** the command refuses for the count
- **THEN** the message says that GitHub lists at most 3,000 files and a person merges such a pull request on GitHub

#### Scenario: A push between the two answers
- **WHEN** the count is read before a push that adds a file and the list after it
- **THEN** a longer list than the count does not refuse, and the check of the head commit decides as before

### Requirement: Owner check of other path spellings
The owner check of `merge`, `land` and `land-local` and the `checklist.<name>.paths` match SHALL compare paths and patterns by one form everywhere: NFD of `str.casefold` of the NFD name, never a compatibility form. A path a pattern matches as written SHALL stay a match. The report SHALL name the path as the change spells it. `AGENTS.md` in another spelling SHALL be a hit when the main folder's `AGENTS.md` holds the "Owner only:" item or an item that gives a setting.

#### Scenario: Another letter case
- **WHEN** `delivery.owner-only` names `notes/private/**`, and a green PR adds `notes/Private/new.md`
- **THEN** `merge` gives code 8 "waits for the owner: notes/Private/new.md", no merge request

#### Scenario: Another letter case of the built-in paths
- **WHEN** a PR adds `Solo-SDD/config` or `.GitHub/workflows/x.yml`
- **THEN** code 8 names that path in that spelling

#### Scenario: Another normalization form
- **WHEN** the pattern is `docs/caf\u00e9.md` with the composed letter, and the PR adds `docs/cafe\u0301.md` with the decomposed one
- **THEN** code 8 names the added path

#### Scenario: Combining marks in another order
- **WHEN** the pattern is `docs/\u1fb4.md`, and the PR adds `docs/\u03b1\u0345\u0301.md`, the same letter with its two marks swapped
- **THEN** code 8 names the added path

#### Scenario: A wildcard before a combining mark
- **WHEN** the pattern is `docs/cafe*`, and the PR adds `docs/cafe\u0301.md`, which the pattern matches as written, or `docs/CAF\u00c9.md`, another spelling of it
- **THEN** code 8 names the added path

#### Scenario: Another spelling of AGENTS.md
- **WHEN** the main folder's `AGENTS.md` has "Owner only: `global/*.py`" under `## Delivery`, and the PR adds `agents.md`
- **THEN** code 8 names `agents.md`, also when the main file holds only "Prepare: `sh x.sh`" under `## Working copy`; an item `solo-sdd/config` overrides counts too; without such an item it is compared by "Settings under another name of AGENTS.md"

#### Scenario: A checklist path in another letter case
- **WHEN** `checklist.db.paths` is `migrations/**`, and the PR changes `Migrations/1.sql`
- **THEN** `open` adds the section `## Checklist: db`

#### Scenario: A name that only looks alike
- **WHEN** a PR adds `notes/private\uff0fnew.md` with the fullwidth slash, and `notes/private/**` is an owner path
- **THEN** no hit: it is another name on disk

#### Scenario: A name that cannot be printed
- **WHEN** `notes/private/**` is an owner path, and the PR adds a name under it with a lone surrogate `\ud800` or the escape character
- **THEN** code 8 names the path with that character as its `\` escape, no traceback

### Requirement: Owner check of folders above an owner path
A changed path that equals a folder above an owner path SHALL be a hit of the owner check: a diff names a folder's own path only for a link, a submodule or a file. The folders above are those of `solo-sdd/config`, of `.github/workflows/**` and of every pattern, each folder from the root up to the first part that holds `*`. A pattern whose first part holds `*` has none. The `checklist.<name>.paths` match SHALL follow the same rule.

#### Scenario: A link in place of the settings folder
- **WHEN** the main folder has no `solo-sdd/`, and the branch commits `solo-sdd` as a link to `docs/set`, a folder with a `config`
- **THEN** `land-local` gives code 8 naming `solo-sdd`, the main branch on its previous commit

#### Scenario: Folders above an owner path
- **WHEN** `delivery.owner-only` names `notes/private/**, secret.md`, and the PR adds the path `notes`, `Notes` or `notes/private` itself
- **THEN** code 8 names it; `notes/other.md`, `notes2` and `README.md` give no hit

#### Scenario: A folder above a checklist path
- **WHEN** `checklist.db.paths` is `migrations/**`, and the PR adds the path `migrations` itself
- **THEN** `open` adds the section `## Checklist: db`

#### Scenario: A pattern that starts with a wildcard
- **WHEN** `delivery.owner-only` names `**/secret.md`, and the PR changes `README.md` and `docs`
- **THEN** no hit

### Requirement: Owner check of settings in AGENTS.md
When the changed or carried files name `AGENTS.md`, `merge`, `land` and `land-local` SHALL compare the settings its items give (`## Delivery`, `## Working copy`, `Loopback:` of `## Commands`) of the head or WORKTREE with the main folder's. A difference SHALL give code 8 naming `AGENTS.md` and the setting keys. An item a key of the main `solo-sdd/config` overrides SHALL not count, except "Owner only:". The settings reader SHALL read both: broken bytes replaced, an unopenable file gives none.

#### Scenario: A new copied path
- **WHEN** the main `AGENTS.md` has "Paths: `notes`" under `## Working copy`, and the PR makes it "Paths: `notes`, `secret`"
- **THEN** `merge` gives code 8 naming `AGENTS.md` and `worktree.paths`, no merge request

#### Scenario: A new command
- **WHEN** the PR adds "Prepare: `sh x.sh`" under `## Working copy`
- **THEN** code 8 names `AGENTS.md` and `worktree.prepare`

#### Scenario: An overridden item
- **WHEN** the main folder's `solo-sdd/config` sets `delivery.merge`, and the PR edits only the "Merge:" item
- **THEN** no hit

#### Scenario: The owner item stays
- **WHEN** the main folder's `solo-sdd/config` sets `delivery.owner-only`, and the PR edits only the "Owner only:" item
- **THEN** code 8 names `AGENTS.md` by the label of that item, `AGENTS.md («Owner only:»)`, not by the key

#### Scenario: A main AGENTS.md that is not UTF-8
- **WHEN** the main `AGENTS.md` holds a byte that is not UTF-8 in `## Lessons`, and the PR adds "Prepare: `sh x.sh`"
- **THEN** code 8 names `AGENTS.md` and `worktree.prepare`

#### Scenario: No main AGENTS.md
- **WHEN** the main folder has no `AGENTS.md`, and the PR adds one with "Prepare: `sh x.sh`" under `## Working copy`
- **THEN** code 8 names `AGENTS.md` and `worktree.prepare`; one whose items give no setting is no hit

#### Scenario: A link in place of AGENTS.md
- **WHEN** the main `AGENTS.md` gives no setting, and the change makes `AGENTS.md` a link to `docs/rules.md`, which holds "Prepare: `sh x.sh`" under `## Working copy`
- **THEN** code 8 names `AGENTS.md` as not a regular file, whatever the target holds, nothing is merged; a head whose file kind cannot be read gives code 1

#### Scenario: Other text
- **WHEN** the PR adds a line to `## Lessons` and moves `## Commands` above `## Delivery` with the same items
- **THEN** no hit

### Requirement: Owner check of a folder in place of a protected file
A changed path below a path that a pattern without `*` names SHALL be a hit of the owner check, in any spelling of that name. The `checklist.<name>.paths` match SHALL follow the same rule.

#### Scenario: A folder in place of the file
- **WHEN** `delivery.owner-only` names `secret.md`, and the PR adds `Secret.md/x`
- **THEN** code 8 names `Secret.md/x`

#### Scenario: A neighbour
- **WHEN** the PR adds `secret.md.bak` and `docs/secret.md`
- **THEN** no hit

#### Scenario: A path below a checklist path
- **WHEN** `checklist.db.paths` is `schema.sql`, and the PR adds `schema.sql/x`
- **THEN** `open` adds the section `## Checklist: db`

### Requirement: Settings under another name of AGENTS.md
The comparison of "Owner check of settings in AGENTS.md" SHALL also run for a changed or carried file that is `AGENTS.md` in another spelling, and for the files the main folder's `AGENTS.md` leads to when it is a link, each link included: the text of that file in the head or WORKTREE against the text the main `AGENTS.md` gives. A difference of the settings their items give SHALL give code 8 naming the file and the keys; a removed file gives none; one that is no regular file gives code 8 as such.

#### Scenario: The target of a linked AGENTS.md
- **WHEN** the main `AGENTS.md` is a link to `docs/rules.md`, and the change adds "Prepare: `sh x.sh`" under `## Working copy` of `docs/rules.md`
- **THEN** `merge`, `land` and `land-local` give code 8 naming `docs/rules.md` and `worktree.prepare`, nothing is merged

#### Scenario: A chain of links
- **WHEN** the main `AGENTS.md` is a link to `a.md`, `a.md` a link to `docs/rules.md`, and the change edits a setting of `docs/rules.md` or points `a.md` elsewhere, or adds `Docs/Rules.md` with a setting
- **THEN** code 8 names the changed file

#### Scenario: A folder that is a link
- **WHEN** the main `AGENTS.md` is a link to `docs/rules.md`, the folder `docs` is a link to `set`, and the change edits a setting of `set/rules.md` or points `docs` elsewhere
- **THEN** code 8 names the changed file

#### Scenario: A chain that does not end in the folder
- **WHEN** the links of the main `AGENTS.md` form a loop, or lead to an absolute or `../` path outside the main folder
- **THEN** `merge` without a WORKTREE compares a changed link of the chain inside the folder, never a path outside it, without a traceback; with a WORKTREE a loop fails the transport plan as in "An unopenable main AGENTS.md with a WORKTREE": code 1

#### Scenario: A folder the link leaves
- **WHEN** the main `AGENTS.md` is a link to `docs/../rules.md`, and the change puts a link in place of the folder `docs`, removes its last file or adds its first one
- **THEN** code 8 names the changed path; another edit inside `docs` is no hit

#### Scenario: A carried target
- **WHEN** the main `AGENTS.md` is a link to `CLAUDE.md`, git ignores `CLAUDE.md`, and WORKTREE's copy of it adds "Prepare: `sh x.sh`" under `## Working copy`
- **THEN** `land` and `land-local` give code 8 naming `CLAUDE.md` and `worktree.prepare` before the merge, `land` of a merged PR code 7, nothing is carried

#### Scenario: A head copy that cannot be read
- **WHEN** the change edits `docs/rules.md` the main `AGENTS.md` links to, or `agents.md`, and reading it at the head fails with anything but "not found"
- **THEN** code 1 naming that file, nothing is merged

#### Scenario: Other text in the target
- **WHEN** the same link, and the change adds only a line to `## Lessons` of `docs/rules.md`
- **THEN** no hit

#### Scenario: The target removed or replaced
- **WHEN** the same link, `docs/rules.md` gives a setting, and the change deletes `docs/rules.md`, makes it a link, or replaces the folder `docs` by a link
- **THEN** code 8 names the changed path

#### Scenario: Another spelling with a setting
- **WHEN** the main `AGENTS.md` gives no setting or is absent, and the change adds `agents.md` with "Prepare: `sh x.sh`" under `## Working copy`
- **THEN** code 8 names `agents.md` and `worktree.prepare`

#### Scenario: Another spelling without a setting
- **WHEN** the main `AGENTS.md` gives no setting, and the change adds `agents.md` whose items give none, or deletes it
- **THEN** no hit; `agents.md` added as a link gives code 8 naming it as not a regular file

### Requirement: Settings of a merged AGENTS.md
After its merge and before any check or transfer `land-local` SHALL compare the settings the main folder's `AGENTS.md`, read through a link too, now gives with those it gave before, whatever files the change names. Keys count as in "Owner check of settings in AGENTS.md". A difference SHALL take the merge back: code 8 naming `AGENTS.md` and the keys, the main branch on its previous commit, WORKTREE and branch as the merge method left them, nothing carried.

#### Scenario: A setting neither side has
- **WHEN** the branch and the main branch each edit another part of `AGENTS.md`, neither side's file gives `worktree.prepare`, and git merges them without a conflict into a file that does
- **THEN** `land-local` gives code 8 naming `AGENTS.md` and `worktree.prepare`, `git rev-parse` of the main branch is the commit before, the branch and WORKTREE are on the commit they had, and an ignored file of WORKTREE under "Paths:" is not in the main folder

#### Scenario: The same under rebase
- **WHEN** the same, and `delivery.local-merge` is `rebase`
- **THEN** code 8, the main branch is on the commit before, the branch and WORKTREE on the rebased commit

#### Scenario: A merged target of a link
- **WHEN** the main `AGENTS.md` is a link to `docs/rules.md`, and the text merge of `docs/rules.md` gives a `worktree.prepare` neither side has
- **THEN** the same as for `AGENTS.md`

#### Scenario: A merge that keeps the settings
- **WHEN** both sides add lines to other sections, and the merged items give the same settings
- **THEN** `land-local` merges with code 0

### Requirement: An identical untracked file in the pull
After the merge `land`, `--after-merge` too, SHALL pull the main folder over an untracked regular file, ignored or not, that equals, bytes and executable bit, what git would write for the incoming commit (line ends and filters applied). Any other untracked entry in the way SHALL stop it with code 7 naming the entry, with no file of the main folder changed. When the pull still fails, an equal file SHALL stay untracked with its bytes and mode.

#### Scenario: The same bytes
- **WHEN** the main folder holds an untracked `solo-sdd/config` equal to the one the merged PR adds, and `land --after-merge` runs
- **THEN** code 0, the file is tracked with the same bytes, the worktree and the branch are removed

#### Scenario: Other bytes
- **WHEN** the untracked file, ignored or not, differs by one byte or by the executable bit, or is a link or a folder with files
- **THEN** code 7 naming it, it keeps its bytes and mode, the main branch stays on its commit

#### Scenario: Equal and different files together
- **WHEN** one untracked file equals the incoming one and another differs
- **THEN** code 7 names the other, both keep their bytes and stay untracked

#### Scenario: Line ends written by git
- **WHEN** the merged PR adds `w.txt` and a `.gitattributes` with `eol=crlf` for it, and the untracked `w.txt` has the CRLF text git would write
- **THEN** code 0; with the LF text of the blob, code 7 naming it

#### Scenario: A git step of the check fails
- **WHEN** the PR is merged and git cannot list what the pull writes
- **THEN** code 7 "merged, not finished: merge --ff-only", never code 1

#### Scenario: The pull fails for another reason
- **WHEN** the equal file is there, and the fast-forward fails since the local main branch has its own commit
- **THEN** code 7, the file is there untracked with its bytes and mode

### Requirement: Refused promotion name
`sdd-pr.py promote` SHALL show a refused branch name as the `settings` requirement "A refused value is shown short and escaped" says: its first 200 characters, then `...` when it was cut, each unprintable character as its escape.

#### Scenario: An escape character
- **WHEN** `promote` gets `x`, an ESC and `y` as `<from>`
- **THEN** exit 1, the message holds `x\x1by`, the output has no ESC byte, no `gh` call runs

#### Scenario: A long name
- **WHEN** `promote` gets `-` and 300 letters `a` as `<from>`
- **THEN** exit 1, the message holds `-`, 199 letters and `...`, no `gh` call runs

### Requirement: Settings file reached through a link
When `solo-sdd/config` of the main folder is a link or lies under one, the owner checks of `merge`, `land` and `land-local`, the one right before the transfer included, SHALL take each path inside the main folder it is read through (every link of the chain, a linked folder and the file at the end) for the settings file: a changed or carried file of that path gives code 8 naming it (code 7 for the transfer of a merged PR). A path outside the main folder SHALL give no hit and no traceback.

#### Scenario: The target of a linked config
- **WHEN** the main `solo-sdd/config` is a link to `../docs/settings`, and the change edits `docs/settings`
- **THEN** `merge`, `land` and `land-local` give code 8 naming `docs/settings`, nothing is merged

#### Scenario: A target that does not exist yet
- **WHEN** the main `solo-sdd/config` is a link to `../docs/settings`, no such file exists, and the change adds it
- **THEN** code 8 names `docs/settings`

#### Scenario: A chain and a linked folder
- **WHEN** `solo-sdd/config` leads to `docs/a`, `docs/a` is a link to `../set/b`, or the folder `solo-sdd` is a link to `process`, and the change edits a link of the way, `set/b` or `process/config`, also in another letter case
- **THEN** code 8 names the changed path

#### Scenario: The way replaced or removed
- **WHEN** the same links, and the change deletes `set/b`, makes it a folder, or puts a link in place of the folder `set`
- **THEN** code 8 names the changed path

#### Scenario: A folder the link leaves
- **WHEN** the main `solo-sdd/config` is a link to `../docs/../settings`, and the change puts a link in place of the folder `docs`, removes its last file or adds its first one
- **THEN** code 8 names the changed path; another edit inside `docs` is no hit

#### Scenario: A carried target
- **WHEN** git ignores `docs/settings`, `worktree.paths` names `docs/`, and WORKTREE changed `docs/settings`
- **THEN** `land` and `land-local` give code 8 naming `docs/settings` before the merge, `land` of a merged PR with a merge method code 7, nothing is carried; `land --after-merge` carries and names it

#### Scenario: A link out of the folder
- **WHEN** the main `solo-sdd/config` is a link to a file outside the main folder, and the change edits `README.md`
- **THEN** the change merges, no traceback

#### Scenario: A link to itself
- **WHEN** the main `solo-sdd/config` is a link to itself, and the change edits `README.md`
- **THEN** code 1 as for broken settings, nothing is merged, no traceback

#### Scenario: Another file next to the target
- **WHEN** the main `solo-sdd/config` is a link to `../docs/settings`, and the change edits `docs/other.md`
- **THEN** no hit

### Requirement: Settings of a merged carried AGENTS.md
When the transfer would write `AGENTS.md`, another spelling of it or a file the main `AGENTS.md` leads to, the owner checks of `land` and `land-local` SHALL also compare the settings of the text it would write with those of the main one; keys count as in "Owner check of settings in AGENTS.md". A difference SHALL give code 8 naming the file and keys before the merge, 7 for a merged PR, nothing carried; `land --after-merge` carries and names it. A text that cannot be computed is a failed check.

#### Scenario: A setting neither copy has
- **WHEN** git ignores `AGENTS.md`, neither copy gives `worktree.prepare`, and their text merge does
- **THEN** `land-local` and `land` give code 8 naming `AGENTS.md` and `worktree.prepare`, the main folder's `AGENTS.md` keeps its bytes, nothing is merged

#### Scenario: A PR already merged
- **WHEN** the same with a merged PR
- **THEN** `land` with a merge method gives code 7 naming `AGENTS.md` and `worktree.prepare`, nothing is carried; `land --after-merge` gives code 0 and names them in "transport carries owner paths:"

#### Scenario: The ignored target of a link
- **WHEN** the main `AGENTS.md` is a link to `docs/rules.md`, git ignores `docs/rules.md`, and the merge of its two copies gives a setting
- **THEN** code 8 names `docs/rules.md` and the key

#### Scenario: A merge that keeps the settings
- **WHEN** both copies got lines in other sections, and the merged text gives the settings of the main one
- **THEN** code 0, the main copy holds the lines of both

#### Scenario: The text cannot be computed
- **WHEN** the transfer would write `AGENTS.md`, and `sdd-worktree.py` next to the script does not give the text (an older one answers with its usage and code 2, or git fails; a text conflict, a binary file too, is not such a failure)
- **THEN** `land` of an open PR and `land-local` give code 1, `land` of a merged PR, with `--after-merge` too, code 7 "merged, not finished: transport", nothing is carried

#### Scenario: A text conflict
- **WHEN** the two copies changed the same line, which gives no setting
- **THEN** the result is as before: code 6 of `land-local`, code 7 of `land`, nothing carried
