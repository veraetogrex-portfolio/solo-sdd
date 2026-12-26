## ADDED Requirements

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

## MODIFIED Requirements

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

### Requirement: PR merge commit title
For the methods `squash` and `merge` the commit title of `sdd-pr.py merge` SHALL be the value of `--title`, and without it the PR title from the same `gh pr view` response by which the head is checked; " (#<n>)" is appended unless the title already ends with it. An empty title or a failure of this request gives code 1 without a merge request.

#### Scenario: The PR title without --title
- **WHEN** `merge <url> squash <hash>` without `--title` for PR #7 with the title "Add stats"
- **THEN** the commit in the main branch is named "Add stats (#7)"

#### Scenario: The number is already there
- **WHEN** `merge <url> squash <hash> --title "Add stats (#7)"` for PR #7
- **THEN** the commit is named "Add stats (#7)"; a title that ends with "(#6)" gets " (#7)"
