# process-cli Delta

## ADDED Requirements

### Requirement: Archive keeps main spec comments
`solo-sdd archive` SHALL keep each HTML comment of a main spec outside the requirements the delta modifies or removes; a requirement runs from its header to the next requirement or `##` header outside comments and code. When a comment there runs into the next header line, or the spec it would write does not count exactly the old requirements with the delta applied, it SHALL change no file and exit 1 naming them; `solo-sdd validate` SHALL report the same as a `delta` error.

#### Scenario: A comment beside the change
- **WHEN** a main spec holds a commented requirement `Old` between `A` and `B`, and a delta adds `C`
- **THEN** the written spec holds the comment with `Old` as it was and `C` after `B`, and `solo-sdd list --specs` counts 3

#### Scenario: A comment inside a modified requirement
- **WHEN** a delta modifies `A`, and the comment with `Old` stands between `A` and the next header
- **THEN** the new text replaces `A` together with that comment

#### Scenario: A comment on a renamed header
- **WHEN** a delta renames `A` to `A2`, and the header line of `A` opens a comment that holds `Old`
- **THEN** only the name in that line changes, the comment stays and `Old` is not counted

#### Scenario: A comment closed on the next header line
- **WHEN** a comment opened in `A` closes on the line `-->### Requirement: B`, and a delta modifies `A` or removes `B`
- **THEN** `validate` and `archive` exit 1 naming `B`, no file changes

#### Scenario: Modifying a commented requirement
- **WHEN** a delta modifies `Old`, which stands only in a comment of the main spec
- **THEN** `validate` and `archive` exit 1 naming `Old` as not in the main spec, no file changes

#### Scenario: An unclosed comment in the main spec
- **WHEN** the last requirement of a main spec is followed by `<!--` with no closing sign, and a delta adds `C`
- **THEN** `validate` and `archive` exit 1 naming `C`, no file changes

#### Scenario: An unclosed code block in the main spec
- **WHEN** the last requirement of a main spec ends in a code block with no closing fence, and a delta adds `C`
- **THEN** `validate` and `archive` exit 1 naming `C`, no file changes
