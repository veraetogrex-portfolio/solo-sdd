
…
## Commands

| What | Command |
|---|---|
| Install | Python 3 from the system; for tests and lint, `python3 -m pip install --user hypothesis pyflakes==3.4.0` |
| Tests | `python3 tests/run.py --jobs 5` |
| Lint | `python3 -m pyflakes solo_sdd global scripts sync.py` |
| CLI | `python3 -m solo_sdd --version` |
| What is deployed and where it differs | `python3 sync.py status` |
| Deployment | `python3 sync.py push` |
| Specs | `python3 -m solo_sdd validate --all` |

## 
…
## Checks

Before "done": all tests from the table, the lint from the table without output, `python3 -m solo_sdd validate --all`, `python3 sync.py status` without unexpected `drift`, the change's live scenario.

## 
…
