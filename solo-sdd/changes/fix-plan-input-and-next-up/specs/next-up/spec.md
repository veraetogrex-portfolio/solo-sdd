## MODIFIED Requirements

### Requirement: Work queue with sources
`next-up` SHALL read the open changes (`solo-sdd list --json`), `docs/waiting.md`, `docs/backlog.md`, the `hook errors` line of `solo-sdd doctor` (the last 7 days), and, through `gh` when the project has a GitHub remote, at most 20 open PRs, 20 open issues and the last CI run. It SHALL propose at most five items, each with its source, why now and an estimate (light path, one change, a plan through `/spec-plan`), and SHALL start no change.

#### Scenario: An issue and hook errors
- **WHEN** the project has one open issue and `doctor` reports `hook errors` with 3 in the last 7 days
- **THEN** the queue names the issue by number and title and the hook errors with their count and last line, each item with its source, why now and an estimate

#### Scenario: A title with a pipe
- **WHEN** an open issue is titled `a | b`
- **THEN** the queue cell reads `a \| b` and the table keeps its columns
