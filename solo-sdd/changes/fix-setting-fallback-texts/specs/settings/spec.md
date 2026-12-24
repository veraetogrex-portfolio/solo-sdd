## ADDED Requirements

### Requirement: Default only without the command or the tree
A skill or algorithm text that says when a setting read through `solo-sdd config get` takes its default SHALL name only a missing `solo-sdd` command or a missing `solo-sdd/` tree. After any other failed call the step SHALL stop and the report SHALL quote the command's error. This holds for `ui.widths` in `ui-check`, `spec-plan` and `ALGORITHM.md`, for `project.stage` in `spec-plan`, and for `ui.extensions` and `dispatch.limit` in `project-init`.

#### Scenario: A broken settings file
- **WHEN** `ui-check` reads `ui.widths` and `solo-sdd config get ui.widths` exits 1 with `solo-sdd/config:1: …`
- **THEN** the laid-out text stops the step and has the report quote that error, and does not use `1280, 390`

#### Scenario: No tree
- **WHEN** `ui-check` runs in a project without a `solo-sdd/` tree, or without the `solo-sdd` command
- **THEN** the laid-out text uses the default `1280, 390`

### Requirement: Light count after a failed call
The command by which `spec-plan`, `report` and `work-status` count light commits SHALL count by `light:` when the `solo-sdd` command or the `solo-sdd/` tree is missing. After any other failed read of `commit.light-prefix` it SHALL print `commit.light-prefix not read: <error>` on stderr, list no commit and exit with a code other than 0; `report` and `work-status` SHALL then give the error in place of the count, and `spec-plan` SHALL stop at its light path step, creating no change.

#### Scenario: A broken settings file in the count
- **WHEN** `solo-sdd/config` does not parse, the log has the commit `light: old`, and the count command of `report` runs
- **THEN** stdout is empty, stderr has `commit.light-prefix not read: solo-sdd/config:1:` with the reason, and the exit code is not 0

#### Scenario: A plan after a failed count
- **WHEN** the count command of `spec-plan` exits with a code other than 0
- **THEN** the laid-out text stops the step with the error quoted in the report and creates no change, so an item a light commit already closed gets no second change

#### Scenario: The count without a tree
- **WHEN** the project has no `solo-sdd/` tree and the log has the commit `light: old`
- **THEN** the count command lists `light: old`

## MODIFIED Requirements

### Requirement: Project rules in config
`project.stage` (`demo`, `prod`; empty: decided by the task), `artifacts.language` (2 or 3 lowercase ASCII letters; `en`), `lessons.write` (`on`, `off`; `on`) and `lessons.max-lines` (20) SHALL be read by the global rules, `project-init` and `spec-plan`; 20 lines in other requirements name the last default. `spec-plan` SHALL write the artifacts' prose in `artifacts.language`. The global rules SHALL let an agent change the four keys only on the owner's words.

#### Scenario: A bad language code
- **WHEN** `config set artifacts.language "Russian language"` runs
- **THEN** exit 1 names 2 or 3 lowercase letters, the file is unchanged

#### Scenario: Artifacts in Russian
- **WHEN** the file has `artifacts.language: ru`
- **THEN** the laid-out `spec-plan` text writes the prose of the artifacts in that language, and keeps their headings, `SHALL`, `WHEN`, `THEN`, keys and paths in English, as `validate` reads them

#### Scenario: Lessons switched off
- **WHEN** the file has `lessons.write: off`
- **THEN** the laid-out global rules send a lesson to the report as `Lesson (not written): <sentence>` for this setting

#### Scenario: The mode of a plan
- **WHEN** `solo-sdd/config` has `project.stage: demo` and `solo-sdd/project.md` has `Mode: prod`
- **THEN** the laid-out `spec-plan` text takes the mode from `solo-sdd config get project.stage`, which prints `demo`; empty, or without the command or the tree, it takes the mode by section 11 of the global rules
