## ADDED Requirements

### Requirement: Record keyed by the files that run
The key of a recorded result SHALL cover the bytes and the executable bit of every file in the folder of each chosen integration. A folder with more than 1,000 files or 20 MB, or a file that cannot be read, SHALL give no reuse. The folder itself is resolved first when it is a link; a link inside it SHALL count by its target text and never be followed.

#### Scenario: An edited owner script
- **WHEN** an integration of the owner with `mode: gate` passed, its script now exits 1, the project tree is the same, and `solo-sdd check --point checks` runs again
- **THEN** the script runs, the output has `FAIL <name>` and no `reused` line, the exit code is 1

#### Scenario: A linked owner folder
- **WHEN** the owner's integration folder is a link to a folder, and the script in that folder is edited after a PASS
- **THEN** the script runs again, no `reused` line

#### Scenario: The tool is installed
- **WHEN** `requires: tool` with `missing: fail` gave `FAIL <name>: tool not found`, `tool` is now on `PATH`, and the tree is the same
- **THEN** the command runs and its own result is printed, no `reused` line

#### Scenario: Nothing changed
- **WHEN** the same call runs twice with the same tree and integration files
- **THEN** the second prints `reused <hash>` and does not run the command

#### Scenario: Too many files
- **WHEN** the folder holds 1,001 files and the same call runs twice
- **THEN** the second call runs the command again and prints no `reused` line

#### Scenario: A folder that cannot be hashed
- **WHEN** the integration folder holds a file without read permission
- **THEN** the command runs again each time, no traceback

## MODIFIED Requirements

### Requirement: Result recorded by tree
After a run `check` SHALL write the point, the lines, the exit codes and the digest of each enabled integration (its description and the files of its folder) to `~/.local/share/solo-sdd/checks/<repo>/<hash>.json`, where `<hash>` is the git tree of the whole working copy (untracked, not ignored files included) and `<repo>` is the repository folder name with a short digest of its absolute path.

#### Scenario: Two repositories with one folder name
- **WHEN** `~/a/app` and `~/b/app` both run `check`
- **THEN** their records lie in two different `<repo>` folders

### Requirement: Record reuse
A call whose tree, point, `--changed` flag, changed files and digests of the enabled integrations match a record SHALL print the recorded lines with `reused <hash>`, exit with the recorded code and start no command. A record with a SKIP, a FAIL whose command did not run or a stopped run (a timeout or output over 1 MB) SHALL NOT be reused; one that is not readable JSON of the expected shape, or holds a character integration output cannot hold, SHALL be ignored and the run repeated.

#### Scenario: Same tree reused
- **WHEN** `check --point checks` failed on a gate and nothing changed since
- **THEN** a second call prints the same lines and `reused <hash>`, exits 1, and the integration command is not started

#### Scenario: An edit makes a new record
- **WHEN** a file changes after a recorded run
- **THEN** the next call runs the integrations and writes a record under a new hash

#### Scenario: An owner description edited
- **WHEN** the tree is the same but the `command` of an enabled owner integration changed
- **THEN** the next call runs the integrations again

#### Scenario: A skipped tool installed later
- **WHEN** the record holds `SKIP marker-check: no-such-tool not found` and the tree is the same
- **THEN** the next call runs `marker-check` again

#### Scenario: An edit in the second of the index write
- **WHEN** a committed file is rewritten with the same size and a stat that matches its index entry, in the second the index was written (`core.checkStat minimal`, `core.trustctime false`)
- **THEN** the tree hash changes, and the next call runs the integrations and writes a record under a new hash
