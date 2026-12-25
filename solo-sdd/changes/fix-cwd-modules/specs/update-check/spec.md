# update-check Delta

## ADDED Requirements

### Requirement: Update steps run no project file
The steps the menu entry Update to `<version>` starts (`install`, `doctor`, `init` of the upgraded program) SHALL import no module of the folder they run in, installed by pip, uv, pipx or npm.

#### Scenario: A project with its own json.py
- **WHEN** the update runs in a project whose top folder has `json.py` and `runpy.py`, each writing a mark file
- **THEN** no mark file appears, and `install`, `doctor` and `init` end as in a project without them
