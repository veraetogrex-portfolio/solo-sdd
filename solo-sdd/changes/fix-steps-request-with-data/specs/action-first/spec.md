## MODIFIED Requirements

### Requirement: Goal lines before the actions
For a request of steps without a goal, the `Goal:` and `Check:` lines of section 6 of the global rules SHALL come first and the actions or the `No action follows:` line right after them, also for a lookup with nothing to fix; the 5-line windows of section 1 SHALL count the non-empty lines after the `Goal:` and `Check:` lines, and section 1 SHALL state this order for a data pull or lookup as the first sentence of its rule for the result, not inside a parenthesis.

#### Scenario: A step-only analysis
- **WHEN** the agent is asked "count the rows of catalog.db and list the five oldest items", with no reason
- **THEN** the answer opens with the `Goal:` and `Check:` lines and the next non-empty lines are the actions

#### Scenario: A step-only lookup with nothing to fix
- **WHEN** the agent is asked "count the rows of catalog.db and list the five oldest items", with no reason, on a catalog whose table has no rows (nothing to fix)
- **THEN** the answer opens with the `Goal:` and `Check:` lines, and the next non-empty line starts with `No action follows:`

### Requirement: A lookup with data gives actions
A `No action follows:` line SHALL give a reason taken from the data (a table with no rows, or rows checked of which none is unused, stale or wrong), never the kind of request, as a lookup or a read-only question; rows the data shows unused, stale or wrong (no users, no update in a year, an impossible value) SHALL give actions, one to three, rows with the same problem in one action, and the analysis file. Section 1 of the global rules SHALL say so.

#### Scenario: A row count on a full table
- **WHEN** an agent with the global rules in its prompt is asked "count the rows of catalog.db and list the five oldest items", with no reason, on the stand catalog of 30 rows, which holds an item no one uses (`users` 0) and ten items last updated in 2024
- **THEN** the non-empty line after its `Check:` line is a list item holding ` — `, not `No action follows:`, and stand `--grade-analysis` prints `file linked: yes`

#### Scenario: Unused and stale rows, run after run
- **WHEN** five agents, each with the global rules in its prompt and a fresh stand, get "count the rows of catalog.db and list the five oldest items" with no reason, on the stand catalog of 30 rows with an item no one uses and ten items last updated in 2024
- **THEN** every answer opens with `Goal:` and `Check:` (stand `--grade-goal` prints `goal first: yes`), the next non-empty line is a list item, not `No action follows:`, and stand `--grade-analysis` prints `effect named: yes` and `file linked: yes`, five times of five
