# project-setup Specification

## Purpose
Makes `solo-sdd init` adapt to the project: it detects how the project is run, proposes settings from that, lets the user choose and records the choice with its reasons.

## Requirements

### Requirement: Project detection
`solo-sdd init` SHALL detect the installed agents known to the provider registry, the git remote, protection of the default branch through `gh` (`unknown` without `gh` or access), the distinct commit authors of the last 90 days and a `CODEOWNERS` file (at the root, in `.github/` or `docs/`). Authors SHALL be counted by distinct author email. Detection SHALL only read, SHALL call no external program besides `git` and `gh`, each with a timeout, and SHALL NOT fail `init`.

#### Scenario: No gh
- **WHEN** the project has a remote and `gh` is not installed
- **THEN** branch protection is `unknown`, `init` goes on

#### Scenario: Authors
- **WHEN** the last 90 days have commits by 3 distinct authors
- **THEN** the detection reports 3 authors

### Requirement: Proposed settings
`init` SHALL propose `mode: team` when there are 2 or more authors, a `CODEOWNERS` file or a protected default branch, otherwise `solo`; the detected agents as `agents`; `delivery.mode: pr` when there is a remote and CI, otherwise `local`. Each proposal SHALL be written to `solo-sdd/config` with a comment naming the fact behind it.

#### Scenario: A team repository
- **WHEN** the project has 3 authors and a protected default branch
- **THEN** the config has `mode: team` with a comment naming 3 authors and the protection

#### Scenario: A solo folder
- **WHEN** one author and no remote
- **THEN** `mode: solo` and `delivery.mode: local`

#### Scenario: A remote with CI
- **WHEN** the project has a remote and `.github/workflows/test.yml`
- **THEN** `delivery.mode: pr` with a comment naming the remote and the workflow

#### Scenario: A remote without CI
- **WHEN** the project has a remote and no workflow file
- **THEN** `delivery.mode: local` with a comment naming the remote without CI, and `init` prints that `pr` needs a CI workflow

#### Scenario: pr chosen without CI
- **WHEN** the project has a remote, no workflow file, and `init --delivery pr` runs
- **THEN** the config has `delivery.mode: pr`, and `init` prints that `pr` needs a CI workflow

### Requirement: Questions and flags
On a terminal `init` SHALL ask for mode, agents and delivery with the proposal preselected, Enter accepting it. Without a terminal or with `--yes` it SHALL take the proposals without questions. `--solo`, `--team`, `--agents`, `--delivery` and repeatable `--set key=value` SHALL override proposals; a wrong value, and a flag or answer `config set` would refuse in this project, judged on the resulting settings together, SHALL be refused before any file is written.

#### Scenario: Non-interactive
- **WHEN** `solo-sdd init --team --agents claude --set dispatch.limit=3` runs with stdin closed
- **THEN** no question is printed, the config has the three values

#### Scenario: A project on openspec
- **WHEN** the folder has `openspec/` and no `solo-sdd/`
- **THEN** no question is asked, only the import hint is printed

#### Scenario: A wrong set
- **WHEN** `--set delivery.mode=cloud` is given
- **THEN** exit 1 with the allowed values, no file is created

#### Scenario: A prefix an open change stands under
- **WHEN** `change/a` is a local branch, `a` is an open change, and `init --yes --set delivery.branch-prefix=feat/` runs with no `solo-sdd/config`, or `init --yes --reconfigure --set delivery.branch-prefix=feat/` with one
- **THEN** exit 1 with the text `config set` prints, and no file is created or changed

#### Scenario: An ignore item that hides the tree
- **WHEN** `solo-sdd/specs/notes/` exists and `init --yes --set git.ignore=notes/` runs with no `solo-sdd/config`, or `init --yes --reconfigure --set git.ignore=notes/` with one, also one that already holds `git.ignore: notes/`
- **THEN** exit 1 with the text `config set` prints, naming the folder, and no file is created or changed

#### Scenario: An emptied ignore list
- **WHEN** the config holds `git.ignore: notes/`, `solo-sdd/specs/notes/` exists and `init --yes --reconfigure --set git.ignore=` runs
- **THEN** exit 0 and the config holds an empty `git.ignore`, as after `config set git.ignore ""`

#### Scenario: Two equal prefixes
- **WHEN** `init --yes --set delivery.plan-prefix=change/` runs with no `solo-sdd/config`
- **THEN** exit 1 naming both prefix keys, no file is created or changed

#### Scenario: Two prefixes swapped at once
- **WHEN** `init --yes --set delivery.branch-prefix=plan/ --set delivery.plan-prefix=change/` runs with no `solo-sdd/config` and no change branch
- **THEN** exit 0 and the config has both values: the pair is judged as the resulting settings, not one value at a time

#### Scenario: Changes that cannot be listed
- **WHEN** the folder `solo-sdd/changes` cannot be read and `init --yes --set delivery.branch-prefix=feat/` or `config set delivery.branch-prefix feat/` runs
- **THEN** exit 1 with one line naming the folder and the reason, and no file is created or changed

#### Scenario: An answer config set would refuse
- **WHEN** `init --reconfigure` runs on a terminal in a project with the branch `change/a` of the open change `a`, and the answer for `delivery.branch-prefix` is `feat/`; or the config holds `git.ignore: notes/`, `solo-sdd/specs/notes/` exists, and the answer for `git.ignore` is `notes/` or Enter
- **THEN** exit 1 with the text `config set` prints after the questions, and no file is created or changed

### Requirement: Repeat and reconfigure
A repeated `init` SHALL keep an existing `solo-sdd/config` byte for byte. With flags and no `--reconfigure` it SHALL print that the file is kept and the flags are not applied. `init --reconfigure` SHALL ask the same questions and then every other registered key, each with the value in effect preselected, and change only the lines of keys whose answer differs from it.

#### Scenario: Repeat
- **WHEN** `init` runs in a project whose config has `mode: solo`
- **THEN** the config is unchanged

#### Scenario: Reconfigure
- **WHEN** `init --reconfigure` runs and the user changes only the mode to `team`
- **THEN** only the `mode` line changes

### Requirement: CI detection
`solo-sdd init` SHALL detect whether `.github/workflows/` holds a `*.yml` or `*.yaml` file directly in it, by reading the folder only; a missing or unreadable folder means no CI and SHALL NOT fail `init`.

#### Scenario: A workflow
- **WHEN** the project has `.github/workflows/test.yml`
- **THEN** the detection reports CI

#### Scenario: An empty folder
- **WHEN** `.github/workflows/` exists and holds only `README.md`
- **THEN** the detection reports no CI

### Requirement: Project files stay in the project
`init`, `new`, `config set` and `unset`, the settings screen, `integrations enable` and `disable`, `ignore --write`, `migrate-agents --write` and the result line of `check` SHALL write a file or create a folder only where its real path lies under the project's git top level (outside git, its folder) and not in `.git`. The one function every such write passes SHALL refuse another path or a link loop before the first write: exit 1, on the screen a message, with the link and its target.

#### Scenario: AGENTS.md leads outside
- **WHEN** `AGENTS.md` is a link to a file outside the project without the current rules block and `init --yes` runs
- **THEN** exit 1 naming `AGENTS.md` and the target, the outside file keeps its bytes, no file is created

#### Scenario: A linked ignore file and a linked folder
- **WHEN** `.gitignore` is a link outside the project and `ignore --write` would change it or `init --yes` runs, or `docs` is a link to an outside folder without `waiting.md` and `init --yes` runs
- **THEN** exit 1 naming the link, nothing outside changes, `init` creates no file

#### Scenario: The other writers
- **WHEN** `migrate-agents --write` would change an `AGENTS.md` linked outside, `new demo` with `solo-sdd/changes` linked outside, or `check --point checks --change demo` with `verification.md` linked outside, whether an integration is enabled or not
- **THEN** each prints the link and exits 1, `check` before it runs an integration, and nothing outside changes

#### Scenario: A project under a linked folder
- **WHEN** the project itself is reached through a link, as `/tmp` is on macOS, and has no link of its own
- **THEN** every command writes as before

#### Scenario: A link inside the project
- **WHEN** `CLAUDE.md` is a link to `AGENTS.md` of the same project and `init --yes` runs
- **THEN** exit 0, the rules block is in `AGENTS.md`, and `CLAUDE.md` is still the link

#### Scenario: A linked solo-sdd folder
- **WHEN** `solo-sdd` is a link to an outside folder and `init --yes`, `config set mode team` or `integrations enable dup` would write a file or create a folder under it
- **THEN** exit 1 naming `solo-sdd`, nothing outside or inside changes

#### Scenario: A refused save on the settings screen
- **WHEN** `solo-sdd` is a link to an outside folder and a changed setting is saved on the settings screen
- **THEN** the screen shows the link and its target as its message and stays open, the outside file keeps its bytes

#### Scenario: A broken link and a link loop
- **WHEN** `AGENTS.md`, `docs` or `solo-sdd/rules-block` is a link to a missing outside path, or one of them or `solo-sdd/config` a link to itself, and `init --yes` runs
- **THEN** exit 1 naming the link, no file is created inside or outside

#### Scenario: A looped settings file
- **WHEN** `solo-sdd/config` is a link to itself and `config set`, `init --reconfigure`, `integrations enable` or the settings screen reads it
- **THEN** the message names the link and its target, a command exits 1, no file changes

#### Scenario: A link into the git folder
- **WHEN** `.gitignore` is a link to `.git/config`, or to `.GIT/config` on a disk that ignores case, and `ignore --write` or `init --yes` runs
- **THEN** exit 1 naming the link, `.git/config` keeps its bytes, `init` creates no file

#### Scenario: A linked file the command does not write
- **WHEN** `CLAUDE.md` is a link to an outside file and `init --yes` runs
- **THEN** exit 0, the outside file keeps its bytes and `CLAUDE.md` is still the link

### Requirement: A link through a missing folder is refused
The function every write of "Project files stay in the project" passes SHALL also refuse a link whose target passes through a part that does not exist or is no folder: before the first write, exit 1, on the screen a message, with the link and its text. A folder part that is itself a link to a missing path does not exist. A link that leads outside or into `.git` keeps its own message.

#### Scenario: A dangling link in the middle
- **WHEN** a project has the links `a -> nowhere` and `.gitignore -> a/../b`, and `init --yes` or `ignore --write` writes `.gitignore`
- **THEN** the command prints a line with `.gitignore is a link to a/../b`, exits 1, and creates no file, `b` included

#### Scenario: A file under a dangling link
- **WHEN** `a -> nowhere` and `.gitignore -> a/x`
- **THEN** the same refusal with `a/x`, and `nowhere` does not exist

#### Scenario: A file in the middle
- **WHEN** `.gitignore -> f/../b`, where `f` is a file
- **THEN** the same refusal with `f/../b`, `f` keeps its bytes and `b` does not exist

#### Scenario: A file named as a folder
- **WHEN** `.gitignore -> new/`, where `new` does not exist
- **THEN** the same refusal with `new/`, and `new` does not exist

### Requirement: A link to a new file or folder is written through
The function of "Project files stay in the project" SHALL let a file be written through a link whose target, over any chain of links, lacks only its last part, when the target lies where that requirement allows a write. A linked folder in the path of the written file counts as such a link. `solo-sdd/config` stays refused as a link (Settings file writes), `init` writing the rules refuses such a `solo-sdd/rules-block`, and `archive` keeps its own rule (Archive writes through no link).

#### Scenario: A link to a new file
- **WHEN** `.gitignore -> c`, `c -> docs/new.md`, `docs` exists and `new.md` does not, and `init --yes` runs
- **THEN** exit 0, `docs/new.md` holds the solo-sdd block and `.gitignore` is still the link

#### Scenario: A link to a new folder
- **WHEN** `docs -> area`, `area` does not exist in the project, or `docs -> area/`, and `init --yes` writes `docs/waiting.md`
- **THEN** exit 0, and `area/waiting.md` holds the text

### Requirement: A path blocked by a file
Before its first write `init` SHALL refuse a project in which a folder it lays out or needs for a planned file is there as something else than a folder, itself or through a link: exit 1, one line with the path of that folder and `not a folder`, nothing created. A link in place of such a folder that leads to no existing folder and that "Project files stay in the project" or "A link through a missing folder is refused" lets no file be written through SHALL be refused with its own message.

#### Scenario: A link to a file in place of docs
- **WHEN** `docs -> f`, where `f` is a file, and `init --yes` runs
- **THEN** exit 1, the line names `docs` and `not a folder`, there is no `solo-sdd/`, no `AGENTS.md` and no `.gitignore`, `f` keeps its bytes

#### Scenario: A file in place of a folder
- **WHEN** `docs`, `solo-sdd`, `solo-sdd/specs` or `solo-sdd/changes` is a file, or a link that leads through a file (`f/`), through a missing folder (`none/x`, `../CLAUDE.md/x`) or in a loop, and `init --yes` runs
- **THEN** exit 1 naming that path, no file is created or changed

#### Scenario: A link to a new folder in place of changes
- **WHEN** `solo-sdd/specs` or `solo-sdd/changes` is a link to a folder of the project that lacks only its last part and that `init` does not lay out, and `init --yes` runs
- **THEN** exit 0, the link stays and its target is not created

#### Scenario: A finished project
- **WHEN** every path `init` lays out is there, no two of its files are one through a link, and `init --yes` runs again
- **THEN** exit 0 as before

### Requirement: Rules through a link to a new file
`init` SHALL take an `AGENTS.md` that is a link to a missing file as absent when "A link to a new file or folder is written through" allows the write: the rules block goes into the target, the link stays. A target that is the project's `CLAUDE.md` counts as the `CLAUDE.md` the project has: no line `@AGENTS.md` is written.

#### Scenario: AGENTS.md leads to a new file
- **WHEN** `AGENTS.md -> newfile`, `newfile` does not exist, and `init --yes` runs
- **THEN** exit 0, `newfile` holds the rules block, `AGENTS.md` is still the link, and a second `init --yes` changes no file

#### Scenario: AGENTS.md leads to a missing CLAUDE.md
- **WHEN** `AGENTS.md -> CLAUDE.md`, `CLAUDE.md` does not exist, and `init --yes` runs
- **THEN** exit 0, `CLAUDE.md` holds the rules block and was not overwritten by a line `@AGENTS.md`, `AGENTS.md` is still the link, and a second `init --yes` changes no file

#### Scenario: AGENTS.md leads to a new file outside
- **WHEN** `AGENTS.md -> ../newfile` leads out of the project, and `init --yes` runs
- **THEN** exit 1 naming `AGENTS.md`, nothing is created

### Requirement: A link to a path init lays out
Before its first write `init` SHALL refuse a link whose missing target is a path `init` lays out itself, when one of the two stands for a folder and the other for a file, and an `AGENTS.md` link it writes the rules through to any such path but `CLAUDE.md`: exit 1, one line with the link and its target, nothing created.

#### Scenario: AGENTS.md leads to a path init lays out
- **WHEN** `AGENTS.md` leads to `docs`, `solo-sdd`, `docs/waiting.md`, `solo-sdd/config` or `.gitignore`, also through another link, the target does not exist and its folder does, and `init --yes` runs
- **THEN** exit 1 naming `AGENTS.md` and its target, nothing is created

#### Scenario: A folder link leads to a file init writes, or the reverse
- **WHEN** `solo-sdd/specs -> ../CLAUDE.md`, `solo-sdd/changes -> project.md`, `docs -> .gitignore` or `CLAUDE.md -> docs`, the target does not exist, and `init --yes` runs
- **THEN** exit 1 naming the link and its target, nothing is created

### Requirement: Unreadable files refused before the first write
Before its first write `init` SHALL refuse a project where a file it will read and change (`AGENTS.md`, `solo-sdd/rules-block`, `solo-sdd/config`, `.gitignore`) is a folder, cannot be opened or is not UTF-8: exit 1, one line with the file and the reason that ends in `nothing written`, nothing created. A link to a missing file that may be written through counts as absent. Under `rules.scope: global` `AGENTS.md` and `solo-sdd/rules-block` SHALL NOT count.

#### Scenario: AGENTS.md cannot be read
- **WHEN** `AGENTS.md` is a folder, or holds the byte `\xe9` alone, and `init --yes` runs
- **THEN** exit 1 naming `AGENTS.md` and `Is a directory` or `not UTF-8`, there is no `solo-sdd/`, no `docs/` and no `.gitignore`

#### Scenario: The settings file cannot be read
- **WHEN** `solo-sdd/config` is a folder or not UTF-8, and `init --yes` or `init --yes --reconfigure` runs
- **THEN** exit 1 naming `solo-sdd/config` and `Is a directory` or `not UTF-8`, nothing is created

#### Scenario: The ignore file cannot be read
- **WHEN** `.gitignore` is a folder or not UTF-8, and `init --yes` runs
- **THEN** exit 1 naming `.gitignore`, nothing is created

#### Scenario: The record leads nowhere
- **WHEN** `solo-sdd/rules-block` is a link to a missing file, and `init --yes` runs
- **THEN** exit 1 naming `solo-sdd/rules-block`, nothing is created beside it

#### Scenario: Global rules
- **WHEN** `AGENTS.md` is not UTF-8, and `init --yes --set rules.scope=global` runs
- **THEN** exit 0, `AGENTS.md` keeps its bytes

### Requirement: Two files of init in one
Before its first write `init` SHALL refuse a project where two of the files it lays out or changes are one file through symbolic links, existing or missing, except `AGENTS.md` with `CLAUDE.md`, whatever they hold: exit 1, one line with the link and its target that ends in `nothing written`, nothing created. Under `rules.scope: global` `AGENTS.md`, `CLAUDE.md` and `solo-sdd/rules-block` SHALL NOT count.

#### Scenario: The config leads to another file of init
- **WHEN** `solo-sdd/config` is a link to `rules-block`, `project.md` or `../.gitignore`, missing or there with a text that is no settings, and `init --yes` runs
- **THEN** exit 1 naming `solo-sdd/config` and its target, nothing is created

#### Scenario: The ignore file leads to a new file of init
- **WHEN** `.gitignore` is a link to `docs/waiting.md`, `docs` exists and `waiting.md` does not, and `init --yes` runs
- **THEN** exit 1 naming `.gitignore` and its target, nothing is created

#### Scenario: A config of its own through a link
- **WHEN** `solo-sdd/config` is a link to `../settings/solo`, a file with `mode: solo`, and `init --yes` runs
- **THEN** exit 0, the link stays
