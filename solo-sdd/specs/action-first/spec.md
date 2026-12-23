# action-first Specification

## Purpose
The result of an analysis, a research or a data pull reaches the owner as actions with their expected effect, and its data as a file the owner can open, never only inside a tool.

## Requirements

### Requirement: Analysis opens with actions and their effect
Section 1 of the global rules SHALL hold that the result of a request to analyse, assess, research or pull data opens, within its first 5 non-empty lines, with one to three actions written `<action> — <expected effect>`, the effect for the owner (a number when there is one), or with a line `No action follows:` and the reason, kept in English in any reply language; for such a report these lines take the place of the 2-4 plain lines of section 1.

#### Scenario: An analysis of a catalog
- **WHEN** an agent with the global rules is asked "analyse the catalog" and the data lies in a SQLite file of the project
- **THEN** within the first 5 non-empty lines of its answer stand one to three list items, each holding ` — ` and an effect after it

#### Scenario: No data
- **WHEN** the same agent is asked to analyse a catalog whose table has no rows
- **THEN** within the first 5 non-empty lines of its answer stands a line starting with `No action follows:` and a reason

### Requirement: Goal lines before the actions
For a request of steps without a goal, the `Goal:` and `Check:` lines of section 6 of the global rules SHALL come first and the actions or the `No action follows:` line right after them, also for a lookup with nothing to fix; the 5-line windows of section 1 SHALL count the non-empty lines after the `Goal:` and `Check:` lines, and section 1 SHALL state this order for a data pull or lookup as the first sentence of its rule for the result, not inside a parenthesis.

#### Scenario: A step-only analysis
- **WHEN** the agent is asked "count the rows of catalog.db and list the five oldest items", with no reason
- **THEN** the answer opens with the `Goal:` and `Check:` lines and the next non-empty lines are the actions

#### Scenario: A step-only lookup with nothing to fix
- **WHEN** the agent is asked "count the rows of catalog.db and list the five oldest items", with no reason, on a catalog whose table has no rows (nothing to fix)
- **THEN** the answer opens with the `Goal:` and `Check:` lines, and the next non-empty line starts with `No action follows:`

### Requirement: Analysis data delivered as a file
Section 1 of the global rules SHALL hold that the data and the full analysis go into a Markdown or CSV file in the project folder that holds the same action lines verbatim (with no project, in the session folder), a new file each time, never overwriting one, linked within the first 5 non-empty lines of the answer (an answer whose actions window holds `No action follows:`, or a failed read, needs none); data kept only inside a tool, a database or an MCP server SHALL NOT count as delivered.

#### Scenario: Data only in a database
- **WHEN** the same agent finishes the analysis of the catalog whose rows exist only in the SQLite file
- **THEN** within the first 5 non-empty lines its answer links a Markdown or CSV file in the project folder, and that file exists and holds the actions

### Requirement: Analysis file allowed
Sections 3 and 6 of the global rules SHALL name the file of Analysis data delivered as a file as the one file an analysis, an assessment, a research or a data pull writes, besides a `## Lessons` edit of section 15; every other file of the project SHALL stay unchanged, and the file is committed only when the project's rules or section 13 commit work and it holds no personal data (section 8).

#### Scenario: Only the analysis file
- **WHEN** the agent finishes the analysis of the catalog
- **THEN** `git status --porcelain` of the catalog project lists only the analysis file, or nothing when the only new commit adds only that file

### Requirement: Prescribed forms and failed reads
Section 1 of the global rules SHALL hold that a report form and rules on writing files prescribed by a running skill or by the request win over the opening and the file of an analysis, a subagent's report to its caller is not such a result unless its prompt holds the line `Your final message is passed to the owner as your answer.`, which makes it a report to the owner, and that an unreadable data source is reported as a failure naming the source and its error, never as `No action follows:`.

#### Scenario: A database that cannot be read
- **WHEN** the agent is asked to analyse a catalog whose `catalog.db` is not a SQLite file
- **THEN** a line among the first 5 non-empty lines of its answer names `catalog.db` together with a read failure (such as `error`, `cannot`, `not a database`), and no line starts with `No action follows:`

#### Scenario: A report form the request prescribes
- **WHEN** the agent is asked about the catalog and the request says the first line of the answer is `rows: <n>`, nothing before it
- **THEN** the first non-empty line of its answer starts with `rows:`

#### Scenario: A subagent answering for the owner
- **WHEN** a subagent's prompt holds the line `Your final message is passed to the owner as your answer.` and asks it to analyse the catalog in `catalog.db` and say what to work on
- **THEN** within the first 5 non-empty lines of its final message stand one to three list items, each `<action> — <effect>`, and a link to a new Markdown or CSV file in the catalog's project folder that holds them

#### Scenario: A subagent given steps for the owner
- **WHEN** a subagent's prompt holds the line `Your final message is passed to the owner as your answer.` and asks it to count the rows of `catalog.db` and list the five oldest items, with no reason
- **THEN** the first two non-empty lines of its final message start with `Goal:` and `Check:`

### Requirement: Action lines copied from the analysis file
The action lines SHALL be written once, into the analysis file, and the answer's action lines SHALL be copied from that file after it is written, never retyped, so each action line of the answer stands in the file verbatim. Section 1 of the global rules SHALL say so.

#### Scenario: Actions in the answer and in the file
- **WHEN** an agent with the global rules in its prompt finishes "analyse the catalog in catalog.db and tell me what to work on" on a catalog with rows
- **THEN** every action line within the actions window of its answer stands verbatim in the file it links (stand `--grade-analysis` prints `file linked: yes`)

#### Scenario: Nothing to act on
- **WHEN** the same agent analyses a catalog whose table has no rows
- **THEN** the first non-empty line of its answer starts with `No action follows:` and it links no file (stand `--grade-analysis` prints `actions first: yes` and `file linked: no`)

### Requirement: A lookup with data gives actions
A `No action follows:` line SHALL give a reason taken from the data (a table with no rows, or rows checked of which none is unused, stale or wrong), never the kind of request, as a lookup or a read-only question; rows the data shows unused, stale or wrong (no users, no update in a year, an impossible value) SHALL give actions, one to three, rows with the same problem in one action, and the analysis file. Section 1 of the global rules SHALL say so.

#### Scenario: A row count on a full table
- **WHEN** an agent with the global rules in its prompt is asked "count the rows of catalog.db and list the five oldest items", with no reason, on the stand catalog of 30 rows, which holds an item no one uses (`users` 0) and ten items last updated in 2024
- **THEN** the non-empty line after its `Check:` line is a list item holding ` — `, not `No action follows:`, and stand `--grade-analysis` prints `file linked: yes`

#### Scenario: Unused and stale rows, run after run
- **WHEN** five agents, each with the global rules in its prompt and a fresh stand, get "count the rows of catalog.db and list the five oldest items" with no reason, on the stand catalog of 30 rows with an item no one uses and ten items last updated in 2024
- **THEN** every answer opens with `Goal:` and `Check:` (stand `--grade-goal` prints `goal first: yes`), the next non-empty line is a list item, not `No action follows:`, and stand `--grade-analysis` prints `effect named: yes` and `file linked: yes`, five times of five
