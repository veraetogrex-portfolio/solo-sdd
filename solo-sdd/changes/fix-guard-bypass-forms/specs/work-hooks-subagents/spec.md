## MODIFIED Requirements

### Requirement: Known bypasses of the merge guard
These direct merge forms SHALL pass `guard` as outside it, each pinned by a test that it passes: `xargs`, `find -exec`, `sudo -u`, `env -u`, a shell function, `bash -c`, `eval` or a quoted assignment after `A=(…)` or in `=(…)`, substitutions nested deeper than 3, a `)` in a pattern or quoted text that ends a substitution early, a quoted `(` that keeps one open, a backslash-newline between `$` and `(`, a GraphQL `mergePullRequest` mutation. Branch protection is the boundary.

#### Scenario: A known bypass closed
- **WHEN** a change makes `guard` refuse one of these forms
- **THEN** the known-limit test fails until the form moves to the refused tests and `docs/hooks.md`

#### Scenario: A known false refusal
- **WHEN** a command with `$'`, `=(`, `${` or a `#` word has `(`, `;`, `|` or a newline before `gh pr merge` inside a message, as in `git commit -m "fix #42 (gh pr merge is refused)"` or `A=(x y); git commit -m "a; gh pr merge later"`
- **THEN** it is refused: in such a form quotes are ignored, and the test pins it

#### Scenario: An array assignment before a merge
- **WHEN** the agent runs `A=(1 2) gh pr merge 5`, `cat =(gh pr merge 5)`, `A=(1 2) \gh pr merge 5` or `cat =(/usr/bin/env gh pr merge 5)` in a project with a `solo-sdd/` tree
- **THEN** `guard` refuses it: a line with `=(` is read with quotes ignored, so the merge after it is found

#### Scenario: A quote inside a word after an array assignment
- **WHEN** the agent runs `A=(1 2) 'g'h pr merge 5` or `cat =(gh p''r merge 5)` in a project with a `solo-sdd/` tree
- **THEN** `guard` lets it through: a quote inside a word after `A=(…)` or in `=(…)` is a known bypass, pinned by a test that it passes

#### Scenario: A GraphQL merge
- **WHEN** an agent runs `gh api graphql -f query='mutation { mergePullRequest(input: {pullRequestId: "X"}) { clientMutationId } }'` in a process tree
- **THEN** the command passes, and `docs/hooks.md` names it as a known bypass
