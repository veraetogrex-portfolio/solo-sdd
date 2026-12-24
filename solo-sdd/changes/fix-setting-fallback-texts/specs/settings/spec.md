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

#### Scenario: A failed settings call in a skill
- **WHEN** a skill reads `ui.widths` and `solo-sdd config get ui.widths` exits 1 with a broken settings file
- **THEN** the skill names the failure and does not use the default `1280, 390`; the default is used only when the command or the tree is missing
