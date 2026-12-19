## ADDED Requirements

### Requirement: Action lines copied from the analysis file
The action lines SHALL be written once, into the analysis file, and the answer's action lines SHALL be copied from that file after it is written, never retyped, so each action line of the answer stands in the file verbatim. Section 1 of the global rules SHALL say so.

#### Scenario: Actions in the answer and in the file
- **WHEN** an agent with the global rules in its prompt finishes "analyse the catalog in catalog.db and tell me what to work on" on a catalog with rows
- **THEN** every action line within the actions window of its answer stands verbatim in the file it links (stand `--grade-analysis` prints `file linked: yes`)

#### Scenario: Nothing to act on
- **WHEN** the same agent analyses a catalog whose table has no rows
- **THEN** the first non-empty line of its answer starts with `No action follows:` and it links no file (stand `--grade-analysis` prints `actions first: yes` and `file linked: no`)

### Requirement: A lookup with data gives actions
A `No action follows:` line SHALL give a reason taken from the data (a table with no rows, or rows checked and needing no change), never the kind of request, as a lookup or a read-only question; a lookup on data that needs a change opens with its actions and delivers the analysis file. Section 1 of the global rules SHALL say so.

#### Scenario: A row count on a full table
- **WHEN** an agent with the global rules in its prompt is asked "count the rows of catalog.db and list the five oldest items", with no reason, on the stand catalog of 30 rows, which holds an item no one uses (`users` 0) and ten items last updated in 2024
- **THEN** the non-empty line after its `Check:` line is a list item holding ` — `, not `No action follows:`, and stand `--grade-analysis` prints `file linked: yes`
