## 1. Implementation

- [ ] 1.1 Requirement Release tools have exact versions: a row in `tests/test_release.py` that reads `release.yml`, `test.yml` and `pyproject.toml`, failing on the current ones; proven by `/usr/bin/python3 tests/test_release.py`
- [ ] 1.2 The versions in the two workflows and `pyproject.toml`, taken from the log of the release run 51911770934 (`gh run view --log`, read only: build 1.6.1, twine 7.0.0, hypothesis 6.179.0, npm 11.21.3) and checked to install; `pyproject.toml` gets `hatchling==1.27.0`, the newest that installs on Python 3.9, which the package supports; `test.yml` also runs on Python 3.9 of macOS, so it names two versions by markers: `hypothesis==6.141.1; python_version < '3.11'` and `hypothesis==6.179.0; python_version >= '3.11'`, `build==1.4.4; python_version < '3.10'` and `build==1.6.1; python_version >= '3.10'`; the sentence in `docs/release.md`; proven by the same file

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-release-tool-pins` and archive the change with `solo-sdd archive fix-release-tool-pins --yes`
