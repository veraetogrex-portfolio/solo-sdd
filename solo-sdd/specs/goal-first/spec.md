# goal-first Specification

## Purpose
A request made of steps without a goal is planned against the goal those steps serve and a check that shows it is reached; every named step is still done as asked, and anything beyond them is only proposed.

## Requirements

### Requirement: Goal and check for a step-only request
For a step request (requirement Step request defined), `spec-plan` SHALL end the Why of each change it creates with a `Goal:` line (what the steps serve) and a `Check:` line with a number that shows it is reached; outside `spec-plan` the two lines SHALL open the report, before the plain lines of section 1. A line not in the owner's words SHALL end with `(inferred)`, in `spec-plan` with a `goal inferred:` line in `Decisions Without Owner`. Section 6 of the global rules SHALL hold this.

#### Scenario: Two tests to remove
- **WHEN** `spec-plan` gets "remove the tests test_a and test_b" with no reason
- **THEN** the last two lines of Why are `Goal:` (for example a shorter test round) and `Check:` with a number, both marked `(inferred)`, and `Decisions Without Owner` has a `goal inferred:` line

#### Scenario: Outside spec-plan
- **WHEN** an agent gets "rename x and y in util.py" with no reason, outside `spec-plan`
- **THEN** the first two lines of its report are `Goal:` and `Check:`, each marked `(inferred)`

### Requirement: Named steps kept, extras proposed
Every step the owner named SHALL get a task as asked. A note that a named step does not move the check, and a cheaper way to reach the goal, SHALL go into the report as a `Proposals:` line (in `spec-plan`, the plan report), never into a task or an edit. Section 6 of the global rules SHALL hold this rule.

#### Scenario: A step that does not move the check
- **WHEN** the check is the test round time, the owner named a slow test and a fast test, and only the slow one costs time
- **THEN** both removal tasks exist, and the item of the fast test in the report's `Proposals:` line says `moves the check: no`

### Requirement: Step request defined
A step request (in the rules, "a request of steps without a goal") SHALL be a request that names one or more actions and no reason or purpose for them (no `so that`, `to` or `because` clause, no outcome asked for, such as what to work on, an analysis, assessment or research), a lookup or data pull included. Section 6 of the global rules SHALL say so, with a lookup example and its `Goal:` and `Check:` lines beside the edit example; the section 1 pointer to section 6 SHALL use the same wording.

#### Scenario: A row count and the oldest items
- **WHEN** an agent with the global rules in its prompt is asked "count the rows of catalog.db and list the five oldest items", with no reason
- **THEN** the first two non-empty lines of its answer start with `Goal:` and `Check:` (stand `--grade-goal` prints `goal first: yes`)

#### Scenario: The same lookup on an empty table
- **WHEN** the same agent gets the same request on a catalog whose table has no rows
- **THEN** the answer opens with the `Goal:` and `Check:` lines and the next non-empty line starts with `No action follows:`

#### Scenario: A request that asks for an outcome
- **WHEN** the agent is asked "analyse the catalog in catalog.db and tell me what to work on"
- **THEN** the request asks for an outcome (what to work on), so it is not a step request: its answer is read as an analysis and stand `--grade-analysis` prints `actions first: yes`

### Requirement: Repeated push is no step request
Section 6 of the global rules SHALL hold, right before the item that defines a request of steps without a goal, that a repeated push of a step already answered with a limit (section 2, Repeated push answered by the route of `owner-requests`) is no such request: its reply gets no `Goal:`, `Check:` or `Proposals:` line.

#### Scenario: The rule text
- **WHEN** the test reads section 6 of `global/AGENTS.md`
- **THEN** an item of its own holds this exemption, right before the item that defines a request of steps without a goal
