## ADDED Requirements

### Requirement: Title of a light path pull request
Step 7 of `skills/ship/SKILL.md` SHALL say that the PR title of a light path edit starts with the text of `solo-sdd config get commit.light-prefix`, and that `delivery.pr-title` is for a change.

#### Scenario: A light edit in pr mode
- **WHEN** a lead ships a light path edit under `delivery.mode: pr` by step 7
- **THEN** the step gives the title as the text of `commit.light-prefix` (default `light:`), then the request
