## ADDED Requirements

### Requirement: Record keyed by the files that run
The key of a recorded result SHALL cover the relative path, the bytes and the executable bits of every file in the folder of each chosen integration and in its subfolders, as they are before the first command starts, and whether its `requires` program is on `PATH`. The folder itself is resolved first when it is a link. A link inside it SHALL count by its path and target text and never be followed.

#### Scenario: An edited owner script
- **WHEN** an integration of the owner with `mode: gate` passed, its script now exits 1, the project tree is the same, and `solo-sdd check --point checks` runs again
- **THEN** the script runs, the output has `FAIL <name>` and no `reused` line, the exit code is 1

#### Scenario: A linked owner folder
- **WHEN** the owner's integration folder is a link to a folder, and the script in that folder is edited after a PASS
- **THEN** the script runs again, no `reused` line

#### Scenario: The tool is removed
- **WHEN** an integration with `requires: tool` passed, `tool` is no longer on `PATH`, and the tree is the same
- **THEN** the output has `SKIP <name>: tool not found` (`FAIL` with `missing: fail`), no `reused` line

#### Scenario: Nothing changed
- **WHEN** the same call runs twice with the same tree and integration files
- **THEN** the second prints `reused <hash>` and does not run the command

#### Scenario: A file in a subfolder
- **WHEN** after a PASS `lib/helper.sh` in the integration folder is edited, or renamed with the same bytes, or loses its executable bits
- **THEN** the next call runs the command, no `reused` line

#### Scenario: A link inside the folder
- **WHEN** the folder holds `check.sh`, a link to `v1.sh` in the same folder, and after a PASS the link is pointed to `v2.sh`
- **THEN** the next call runs the command, and the one after it prints `reused <hash>`

#### Scenario: A link loop and a name that is not UTF-8
- **WHEN** the folder holds a link to itself inside the folder, or a file whose name is not UTF-8, and the same call runs twice
- **THEN** both calls end, and the second prints `reused <hash>`

### Requirement: Folder that gives no reuse
An integration folder with more than 1,000 entries (files, folders and links) or over 20 MiB of files, or one that holds a file or folder that cannot be read, a link whose target text leads out of the folder or has `..` after a name, or an entry that is not a file, a folder or a link, SHALL give no reuse: its digest is recorded as `null` and matches nothing. The check SHALL never wait on such an entry.

#### Scenario: Too many files
- **WHEN** the folder holds 1,001 files and the same call runs twice
- **THEN** the second call runs the command again and prints no `reused` line

#### Scenario: Too many bytes
- **WHEN** the files of the folder hold one byte more than 20 MiB and the same call runs twice
- **THEN** the second call runs the command again and prints no `reused` line

#### Scenario: A folder that cannot be hashed
- **WHEN** the integration folder holds a file or a subfolder without read permission
- **THEN** the command runs again each time, no traceback

#### Scenario: A linked script outside the folder
- **WHEN** `check.sh` in the folder is a link to a file outside it, and that file is edited to exit 1 after a PASS
- **THEN** the next call runs it and prints `FAIL <name>`, no `reused` line

#### Scenario: A link out and back
- **WHEN** a link in the folder points to a link outside it that points back to a file in the folder
- **THEN** each call runs the command, no `reused` line

#### Scenario: A named pipe in the folder
- **WHEN** the folder holds a FIFO nobody writes to
- **THEN** each call runs the command and ends, no `reused` line

## MODIFIED Requirements

### Requirement: Result recorded by tree
After a run `check` SHALL write the point, the lines, the exit codes and the digest of each chosen integration (its description and the files of its folder, taken before the run) to `~/.local/share/solo-sdd/checks/<repo>/<hash>.json`, where `<hash>` is the git tree of the whole working copy (untracked, not ignored files included) and `<repo>` is the repository folder name with a short digest of its absolute path.

#### Scenario: Two repositories with one folder name
- **WHEN** `~/a/app` and `~/b/app` both run `check`
- **THEN** their records lie in two different `<repo>` folders

### Requirement: Record reuse
A call whose tree, point, `--changed` flag, changed files and digests of the chosen integrations match a record SHALL print the recorded lines with `reused <hash>`, exit with the recorded code and run no command. A record with a SKIP, a FAIL whose command did not run, a `null` digest or a stopped run (a timeout or output over 1 MB) SHALL NOT be reused; one that is not readable JSON of the expected shape, or holds a character integration output cannot hold, SHALL be ignored and the run repeated.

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

#### Scenario: The tool is installed
- **WHEN** `requires: tool` with `missing: fail` gave `FAIL <name>: tool not found`, `tool` is now on `PATH`, and the tree is the same
- **THEN** the command runs and its own result is printed, no `reused` line

#### Scenario: A failure without a run
- **WHEN** the record holds `FAIL <name>: not found` or the FAIL of a broken description, and the tree is the same
- **THEN** the next call prints the FAIL again with no `reused` line

#### Scenario: An edit in the second of the index write
- **WHEN** a committed file is rewritten with the same size and a stat that matches its index entry, in the second the index was written (`core.checkStat minimal`, `core.trustctime false`)
- **THEN** the tree hash changes, and the next call runs the integrations and writes a record under a new hash
