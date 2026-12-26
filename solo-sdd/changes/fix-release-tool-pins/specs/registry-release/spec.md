## ADDED Requirements

### Requirement: Release tools have exact versions
Every tool `.github/workflows/release.yml` and `.github/workflows/test.yml` install from a registry and the build backend `pyproject.toml` requires SHALL be named with an exact version. `docs/release.md` SHALL name the places of these versions and say that a person raises them.

#### Scenario: The workflow text
- **WHEN** a test reads every `pip install` and `npm install` of `release.yml` and `test.yml` and `requires` of `pyproject.toml`
- **THEN** each package from a registry has `==<version>`, or `@<version>` with all three numbers and no range sign for npm; a built `.whl` or `.tgz` file is not one

#### Scenario: Two versions of Python
- **WHEN** the install line of `test.yml` runs on Python 3.9 (macOS) and on the Python of `ubuntu-latest`
- **THEN** it ends with exit code 0 on both

#### Scenario: A build with the pins
- **WHEN** `scripts/release_check.py v<version>` builds the files in a clean clone
- **THEN** it prints `ok release v<version>`

#### Scenario: The places in the release document
- **WHEN** a test reads the paragraph of `docs/release.md` that starts with "The versions of the build and publishing tools"
- **THEN** it names `.github/workflows/release.yml`, `.github/workflows/test.yml` and `pyproject.toml` and says that a person raises them

## MODIFIED Requirements

### Requirement: Registry publishing
The PyPI job SHALL use trusted publishing in the environment `pypi`. The npm job SHALL use trusted publishing with provenance in the environment `npm`, with one exact npm version, 11.5.1 or newer, and SHALL read no npm token: the first version is published once by hand by `docs/release.md`. Each job SHALL skip what its registry already has: npm the version, PyPI each file already uploaded.

#### Scenario: A repeated run
- **WHEN** the workflow runs again for a tag both registries already have
- **THEN** both publishing jobs end with code 0 and say the version is already published

#### Scenario: No token in the npm job
- **WHEN** the Publish step of the npm job runs with a secret `NPM_TOKEN` set in its environment
- **THEN** it writes no `_authToken` to the npm config and runs only `npm view` and `npm publish ... --provenance`
