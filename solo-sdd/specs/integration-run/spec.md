# integration-run Specification

## Purpose
Runs the enabled integrations of a process point with one command, prints a short result per integration, and records it with the hash of the working tree so a later step can look the result up instead of trusting the agent's report.

## Requirements

### Requirement: Check command
`solo-sdd check --point <checks|ship> [--changed]` SHALL run each enabled integration of the point, with `--changed` those whose `applies` matches a changed file: one differing between the working copy (untracked files too) and the merge base of `HEAD` with the base branch, else `HEAD`. It SHALL print `PASS|FAIL|SKIP <name>: <first output line>` per integration in name order, `FAIL <name>: not found` with exit 1 for a listed name with no folder. `review` and `audit` SHALL list material instead.

#### Scenario: Nothing enabled
- **WHEN** `integrations` is empty and `solo-sdd check --point checks` runs
- **THEN** it prints `no integrations enabled` and exits 0

#### Scenario: Applies does not match
- **WHEN** `marker-check` has `applies: *.py`, only `README.md` changed, and `check --point checks --changed` runs
- **THEN** `marker-check` is not run, the output is `no integration applies to the changed files`, exit 0

#### Scenario: A listed name without a folder
- **WHEN** `integrations: marker-check, no-such` is set and `check --point checks` runs
- **THEN** `marker-check` runs, `FAIL no-such: not found` is printed and the command exits 1

### Requirement: Nothing to run and a path that cannot be passed
When no enabled integration has the point, `check` SHALL print `no enabled integration has the point <point>` and exit 0. A changed path that holds a newline SHALL be refused with exit 1 before any command runs, since stdin holds one path per line.

#### Scenario: A changed path with a newline
- **WHEN** a file named `x` newline `README.md` is untracked and `check --point checks` runs
- **THEN** it exits 1 naming the path, and no integration command is started

### Requirement: Command environment
An integration command SHALL run through `/bin/sh -c` in the repository root, with `SOLO_SDD_INTEGRATION_DIR` set to the absolute path of its folder and `SOLO_SDD_POINT` to the point, and get the changed files on stdin, one path from the repository root per line. On `timeout` the whole process group of the run SHALL be stopped, and once the command exits the children it left in that group SHALL be stopped too; the group SHALL never be signalled after its id may be free.

#### Scenario: The script reads the changed files
- **WHEN** `marker-check` runs `sh "$SOLO_SDD_INTEGRATION_DIR/check.sh"` and `app.py` changed
- **THEN** the script finds its own file through `SOLO_SDD_INTEGRATION_DIR` and reads `app.py` on stdin

#### Scenario: A child process past the timeout
- **WHEN** the command starts a background child that sleeps past `timeout`
- **THEN** `check` returns after `timeout` seconds with `FAIL <name>: timeout <n>s` and the child is no longer running

### Requirement: Gate and advice
A `gate` integration whose command exits non-zero SHALL print FAIL, at most `output` lines of its output under it, and make the command exit 1. An `advice` one SHALL print the same lines and SHALL NOT change the exit code. A command still running after `timeout` seconds SHALL be stopped and count as FAIL with the line `timeout <n>s`.

#### Scenario: A gate fails
- **WHEN** the `gate` integration `marker-check` exits 1 printing 30 lines and `output` is 20
- **THEN** `FAIL marker-check: <first line>` and 20 lines follow, and `check` exits 1

#### Scenario: An advice fails
- **WHEN** the same integration has `mode: advice`
- **THEN** the same lines are printed and `check` exits 0

### Requirement: Missing tool
When the program named by `requires` is not on `PATH`, the integration SHALL not run; under `missing: warn` it SHALL print `SKIP <name>: <program> not found` and not change the exit code, under `missing: fail` it SHALL print `FAIL <name>: <program> not found` and make the command exit 1.

#### Scenario: Warn on a missing tool
- **WHEN** `requires: no-such-tool` and `missing: warn`
- **THEN** `SKIP marker-check: no-such-tool not found`, exit 0

#### Scenario: Fail on a missing tool
- **WHEN** `requires: no-such-tool` and `missing: fail`
- **THEN** `FAIL marker-check: no-such-tool not found`, exit 1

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

### Requirement: Project command shown first
Before the first run of a project integration's command in a repository, and again after that command text changes, `check` SHALL print `command <name>: <command>` before its result line. Owner integrations SHALL NOT print it.

#### Scenario: First run in a repository
- **WHEN** the project integration `marker-check` runs for the first time in a repository
- **THEN** `command marker-check: sh "$SOLO_SDD_INTEGRATION_DIR/check.sh"` is printed before its result, and not on the next run with the same command

### Requirement: Integration output is data
The output of an integration SHALL be printed and recorded as text: bytes that are not UTF-8 replaced, control characters except tab removed, each line cut at 400 characters, at most 1 MB read, and a run past 1 MB of output SHALL be stopped and count as FAIL with the line `output over <n> bytes`; text addressed to an agent SHALL be passed on as output, never acted on.

#### Scenario: Escape codes in the output
- **WHEN** an integration prints a line with ANSI escape codes and invalid UTF-8 bytes
- **THEN** the printed and recorded line holds no control character and the run does not fail on decoding

### Requirement: Both names of a renamed file
The changed files of `solo-sdd check` (the files on a command's stdin, the `--changed` choice of every point and the refusal of a newline) and of the `stop` hook SHALL hold the old and the new path of a renamed file, as they hold the path of a deleted one.

#### Scenario: A Python file renamed to text
- **WHEN** a check has `applies: *.py` and the only change is `git mv r.py r.txt`, committed on the branch or not
- **THEN** `check --point checks --changed` runs it with `r.py` and `r.txt` on stdin

#### Scenario: Review material of a renamed file
- **WHEN** an integration of the point `review` has `applies: *.py` and the only change is the same rename
- **THEN** `check --point review --changed` prints its `MATERIAL` line

#### Scenario: The stop hook after a rename
- **WHEN** the session edited `r.py` and then renamed it to `r.txt`, and no run is recorded for the tree
- **THEN** the `stop` hook names the check with `applies: *.py`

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
