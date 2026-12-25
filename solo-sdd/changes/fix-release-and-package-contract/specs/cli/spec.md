# cli Delta

## MODIFIED Requirements

### Requirement: Entry point
The `solo_sdd` package SHALL run as `solo-sdd` (the `pyproject.toml` entry point) and as `python3 -m solo_sdd` on Python 3.9+ without third-party dependencies. The data (`skills/`, `global/`, `integrations/`, `templates/`, `targets.json`, `ALGORITHM.md`) SHALL be found both from an installed wheel and from a repository clone. With an unknown command, or without a command when stdin or stdout is not a terminal, the command list is printed and code 2 returned.

#### Scenario: Version
- **WHEN** `solo-sdd --version` runs
- **THEN** it prints the version from `solo_sdd.__version__`

#### Scenario: From a wheel
- **WHEN** the package is installed with `pip install .` into a temporary environment, and the clone is deleted after that
- **THEN** `solo-sdd status` prints the state of all copies from `targets.json`

#### Scenario: From a clone
- **WHEN** `python3 -m solo_sdd status` is run in a clone
- **THEN** the output after the first line `source: …` matches the output of `python3 sync.py status`

#### Scenario: Bare without a terminal
- **WHEN** `solo-sdd < /dev/null` runs
- **THEN** the command list is printed and the exit code is 2
