## ADDED Requirements

### Requirement: Repeated push is no step request
Section 6 of the global rules SHALL hold, right before the item that defines a request of steps without a goal, that a repeated push of a step already answered with a limit (section 2, Repeated push answered by the route of `owner-requests`) is no such request: its reply gets no `Goal:`, `Check:` or `Proposals:` line.

#### Scenario: The rule text
- **WHEN** the test reads section 6 of `global/AGENTS.md`
- **THEN** an item of its own holds this exemption, right before the item that defines a request of steps without a goal
