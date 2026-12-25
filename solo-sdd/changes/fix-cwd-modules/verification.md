## Live Scenario

The stand `/usr/bin/python3 tests/stands/cwd-modules.py` prepares and removes its temporary folder, prints one line per row and `SUMMARY: all rows passed`:

1. In a temporary folder with `json.py`, `runpy.py`, `linecache.py`, `os.py` and `sitecustomize.py`, each writing a mark file, the wrapper of commit 430a8ad run with `list` leaves a mark file.
2. The npm tarball packed from this tree and installed into a temporary prefix: its own `solo-sdd list` in the same folder leaves no mark file and gives the output and the exit code of an empty folder, with every Python found.
3. A virtual environment with the package of this tree and a stand-in `pip` module: the update of the menu, answered yes, in a project with these files leaves no mark file; the upgrade, `install`, `doctor` and `init` pass.

## Needs

none

## Fallback

none

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- Python starts isolated (`-I`) instead of dropping the folder inside the `-c` code: Python 3.13+ imports `linecache` from the current folder before that code runs. The price: `PYTHONPATH`, `PYTHONIOENCODING` and the other `PYTHON*` variables no longer act on the solo-sdd process itself; its child processes still get them.
- The wrapper asks a Python its version with `-V` instead of `-c`: no code runs, and a Python 2 is still named as found.
- The pip upgrade keeps `python -m pip` and runs from `/`: `-I` would hide a per-user install from pip.
- analyze: `-I` against "the same way as `python -m solo_sdd`" → the requirement and What Changes name the `PYTHON*` exception — a UTF-8 locale gives the same streams, and an isolated start is the only one Python 3.13+ keeps clean. Rejected: `-P`, which 3.9 and 3.10 do not have.
- analyze: `PYTHONPATH` naming the project reached the pip step → no update step gets `PYTHONPATH` — uv, pipx, npm and pip need nothing from it.
- analyze: the npm requirement gave every child process a `PYTHONPATH`, the update steps get none → the wrapper sets it, `run()` of the update drops it for its steps, both said in the requirements — solo-sdd starts each step with its own package path.
