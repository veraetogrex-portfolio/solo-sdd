# npm-package Delta

## MODIFIED Requirements

### Requirement: Package contents and version
`npm pack` SHALL include `bin/`, `solo_sdd/`, `skills/`, `global/`, `integrations/`, `templates/`, `targets.json`, `ALGORITHM.md`, `LICENSE`, `README.md` and SHALL NOT include `tests/`, `solo-sdd/`, `.github/`, `docs/` and files git ignores (`__pycache__/`, the owner's personal files from the working copy). The version in `package.json` SHALL match `version` in `pyproject.toml` and `solo_sdd.__version__`. `tests/test_npm_package.py` checks both conditions.

#### Scenario: The version diverged
- **WHEN** `package.json` has `0.1.1`, and `solo_sdd/__init__.py` has `0.1.0`
- **THEN** `python3 tests/test_npm_package.py` ends with code 1 and names both versions
