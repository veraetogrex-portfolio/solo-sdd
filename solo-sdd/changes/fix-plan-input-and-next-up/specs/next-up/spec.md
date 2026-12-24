## ADDED Requirements

### Requirement: Table cells escaped
In every cell of every table `next-up` writes, the queue of the report and `## Closed` alike, a `|` of the source text SHALL be written `\|` and a line break as one space, so each row keeps the cells of its header; a pipe the source table already writes as `\|` SHALL stay `\|`.

#### Scenario: A title with a pipe
- **WHEN** an open issue is titled `a | b`
- **THEN** its queue cell reads `a \| b` and the row has the header's five cells

#### Scenario: A pipe escaped in the source
- **WHEN** a row of the backlog table holds `a \| b`
- **THEN** its queue cell reads `a \| b`

#### Scenario: A backlog item with a line break
- **WHEN** a queue item's source text holds a line break
- **THEN** its queue cell holds a space in place of the break and the item is one table row
