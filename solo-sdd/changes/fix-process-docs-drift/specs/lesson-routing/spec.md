## MODIFIED Requirements

### Requirement: Lessons without duplicates
Before writing, the agent SHALL search `## Lessons` and the other sections of the project's `AGENTS.md`. A lesson an existing line already covers SHALL refine that line instead of adding a new one. The section SHALL hold at most `lessons.max-lines` lines (20 when the command or the `solo-sdd/` tree is missing); a lesson one over SHALL be written together with a merge in the same edit: two or more overlapping lines become one new line that names the cause they share, never their joined text.

#### Scenario: Same class again
- **WHEN** a second handler misses an `await` and `## Lessons` already holds the async line
- **THEN** the number of lines in `## Lessons` stays the same

#### Scenario: Section full
- **WHEN** `lessons.max-lines` is the default 20, `## Lessons` holds 20 lines and a new class of cause is found
- **THEN** after the edit the section holds at most 20 lines and the new class is in it

#### Scenario: Merge names the shared cause
- **WHEN** the section is full and two lines are merged to make room
- **THEN** the merged line is one sentence within the bound of `Short line with full text`, and the full text of both old lines stands under its id in `LESSONS.md`

#### Scenario: A project limit
- **WHEN** `lessons.max-lines` is 12 and the section holds 12 lines
- **THEN** a new lesson is written together with a merge
