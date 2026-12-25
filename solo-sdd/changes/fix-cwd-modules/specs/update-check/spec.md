# update-check Delta

## ADDED Requirements

### Requirement: Python steps of the update import no project module
The Python steps the menu entry Update to `<version>` starts (`python -m pip` of a pip install; `install`, `doctor`, `init` of the upgraded program, installed by pip, uv, pipx or npm) SHALL import no module of the project's folder the menu was opened in; no update step SHALL get `PYTHONPATH`.

#### Scenario: A project with its own json.py
- **WHEN** the update of a pip install runs in a project whose top folder has `json.py`, `runpy.py` and `linecache.py`, each writing a mark file
- **THEN** no mark file appears, and the upgrade, `install`, `doctor` and `init` end as in a project without them

#### Scenario: PYTHONPATH names the project
- **WHEN** the same update runs with the project's path in `PYTHONPATH`
- **THEN** no update step leaves a mark file, and the steps end the same
