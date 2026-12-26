## ADDED Requirements

### Requirement: Release tools have exact versions
Every tool `.github/workflows/release.yml` and `.github/workflows/test.yml` install from a registry and the build backend `pyproject.toml` requires SHALL be named with an exact version. `docs/release.md` SHALL name the places of these versions.

#### Scenario: The workflow text
- **WHEN** a test reads every `pip install` and `npm install` of `release.yml` and `test.yml` and `requires` of `pyproject.toml`
- **THEN** each package has `==<version>`, or `@<version>` without a range sign for npm

#### Scenario: A build with the pins
- **WHEN** `scripts/release_check.py v<version>` builds the files in a clean clone
- **THEN** it prints `ok release v<version>`
