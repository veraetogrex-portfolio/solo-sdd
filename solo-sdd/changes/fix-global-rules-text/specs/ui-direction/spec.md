## MODIFIED Requirements

### Requirement: Direction predicate
The interface direction SHALL count as set only if `DESIGN.md` has the line `Dial: ENERGY n / RHYTHM n / MOTION n` with three numbers from 1 to 3. The agent SHALL NOT derive dials from the owner's words. If the direction is not set, everywhere dials are needed, ENERGY 1 / RHYTHM 1 / MOTION 1 is put with the mark "draft without direction".

#### Scenario: Words exist, the Dial line has no numbers
- **WHEN** `DESIGN.md` has the character, theme and palette filled, and there is no `Dial` line or it has the template `n` instead of numbers
- **THEN** the dials are ENERGY 1 / RHYTHM 1 / MOTION 1 with the mark "draft without direction"

#### Scenario: The template line in the global rules
- **WHEN** a project's `DESIGN.md` holds `Dial: ENERGY n / RHYTHM n / MOTION n` and an agent reads only the global rules
- **THEN** section 12 of `global/AGENTS.md` marks the interface "draft without direction"

### Requirement: Interface project
`project-init` SHALL count a project as one with an interface if outside `node_modules/`, `tests/`, `solo-sdd/` and hidden folders (`.git/`, `.venv/`) there is a file with an extension from the `ui.extensions` setting (default `.html, .htm, .css, .scss, .sass, .less, .tsx, .jsx, .vue, .svelte`), or if the owner explicitly named an interface in the request (a site, a landing page, an app with screens). Otherwise `DESIGN.md` is not created.

#### Scenario: A project without an interface
- **WHEN** `project-init` runs in the repository of a CLI utility without markup and styles
- **THEN** `DESIGN.md` is not created

#### Scenario: An empty folder
- **WHEN** `project-init` runs in an empty folder without words about an interface in the request
- **THEN** `DESIGN.md` is not created

#### Scenario: A project extension
- **WHEN** `ui.extensions` is `.erb` and the project has `app/views/index.erb`
- **THEN** `project-init` counts the project as one with an interface

### Requirement: UI live scenario by element
`spec-plan` SHALL write the Live Scenario of a change that changes the interface as a list "element → action → expected result" for every control the change creates or changes, with every width of `ui.widths` (default `1280, 390`) and every theme the interface supports. In a bug fix the list holds only the affected elements.

#### Scenario: A form and a menu
- **WHEN** a change adds a subscription form and a mobile menu to an interface with a light and a dark theme
- **THEN** the Live Scenario has the lines "empty form → submit → a message about the unfilled field", "valid email → submit → a success message", "menu at the narrowest width → open and close → opens and closes" and a check of both themes

#### Scenario: Project widths
- **WHEN** `ui.widths` is `1440, 768, 375`
- **THEN** the Live Scenario lists each element at 1440, 768 and 375
