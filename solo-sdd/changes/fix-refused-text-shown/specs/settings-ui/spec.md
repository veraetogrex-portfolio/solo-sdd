## ADDED Requirements

### Requirement: Items of AGENTS.md on the screen are escaped
The settings screen SHALL show an item of `AGENTS.md` through the same escape as a value of the settings file.

#### Scenario: A NUL in an item
- **WHEN** the `PR title:` item of `AGENTS.md` holds a NUL character, and `solo-sdd/config` sets `delivery.pr-title`
- **THEN** the screen draws the row and the detail with `\x00` as text and stays open
