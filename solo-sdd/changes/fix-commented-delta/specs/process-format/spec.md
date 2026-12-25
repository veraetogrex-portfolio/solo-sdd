# process-format Delta

## ADDED Requirements

### Requirement: Comments in a spec
`solo-sdd validate` SHALL read a delta and a main spec with their HTML comments blanked, as `solo-sdd archive` applies them, a comment in a code block or a code span staying text: a requirement, a scenario, a step or a section header in a comment SHALL count as absent.

#### Scenario: A scenario in a comment
- **WHEN** the only `#### Scenario:` of a requirement stands inside a comment
- **THEN** `validate` prints `no scenario` with the requirement's name and exits 1

#### Scenario: A comment sign in code
- **WHEN** a requirement holds `<!--` in a code span and a scenario after it
- **THEN** `validate` finds the scenario, exit 0

#### Scenario: One reading in validate and archive
- **WHEN** a delta drawn of requirements, scenarios, comments, open comments and code blocks passes `validate`, and `archive` runs
- **THEN** every requirement `validate` counted is in the main spec, and no other

## MODIFIED Requirements

### Requirement: New capability purpose
A delta for a capability with no main spec and no delta in an open change named in its `Depends On` SHALL start with `## Purpose` of at least 50 characters. A change with no delta requirement (an empty delta file, one with only `## Purpose` or one whose requirements stand in an HTML comment counts as none) SHALL pass only if its `proposal.md` has the line `Specs: none` under `## Capabilities`.

#### Scenario: A new capability without Purpose
- **WHEN** a change adds `specs/new-thing/spec.md` and `solo-sdd/specs/new-thing/` does not exist, and the delta has no `## Purpose`
- **THEN** exit code 1, the error names the capability and `Purpose`

#### Scenario: A capability brought by a dependency
- **WHEN** change `b` names change `a` in `Depends On`, `a` adds `specs/new-thing/spec.md` with `## Purpose`, and the delta of `b` for `new-thing` has none
- **THEN** no Purpose error for `b`

#### Scenario: A change without deltas
- **WHEN** a change has no `specs/` folder and its proposal has `Specs: none`
- **THEN** no error for missing deltas; without the line, exit code 1

#### Scenario: The requirement in a comment
- **WHEN** the only delta of a change is `## ADDED Requirements` with a requirement inside `<!-- -->`, and the proposal has no `Specs: none`
- **THEN** `validate` exits 1 with the error of a change without deltas, and `archive` changes no file
