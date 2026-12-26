## MODIFIED Requirements

### Requirement: Uninstall restores
`solo-sdd uninstall` SHALL delete copies whose content matches the last deployment (with emptied skill folders), remove the block from rules files (a file that was only the block is deleted), remove from `settings.json` exactly what `_hooks` recorded (with a backup), and delete the deployment keys from the state, except those of kept copies and of unreachable ones (exit 1). A repeated `install` sees a kept copy as `drift` and does not overwrite the edit.

#### Scenario: Back as it was
- **WHEN** before the installation a person had their own `CLAUDE.md` and their own hook in `settings.json`
- **THEN** after `install --hooks` and `uninstall` both files match the originals byte for byte

#### Scenario: An edited skill
- **WHEN** the copy `~/.codex/skills/spec-next/SKILL.md` was edited in place
- **THEN** `uninstall` kept it and named it in the output, the other copies are deleted

#### Scenario: A kept copy on a repeated installation
- **WHEN** after `uninstall` a copy with `drift` remained together with its state entry, and `install` is run
- **THEN** `install` sees it as `drift` and does not overwrite the edit

#### Scenario: Settings cannot be read on removal
- **WHEN** on `uninstall` `settings.json` cannot be read or parsed
- **THEN** `fail settings:`, exit code 1, `_hooks` stays for a repeat

#### Scenario: Removal without purge
- **WHEN** `uninstall` is run without `--purge`
- **THEN** `~/.local/share/openspec/schemas/solo` stays: projects refer to it

#### Scenario: Removal with purge
- **WHEN** `uninstall --purge` is run, every recorded copy is reached and the data folder holds only what solo-sdd wrote there
- **THEN** `~/.local/share/openspec/schemas/solo` and `~/.local/share/solo-sdd/` are also deleted

#### Scenario: Purge with an owner integration
- **WHEN** `~/.local/share/solo-sdd/integrations/demo/integration` exists and `uninstall --purge` is run after `install`
- **THEN** that file is still there, a `kept` line names `~/.local/share/solo-sdd/integrations`, `state.json`, `ALGORITHM.md` and `templates/` are gone, exit code 0

### Requirement: Purge keeps what solo-sdd did not write
`uninstall --purge` SHALL delete in `~/.local/share/solo-sdd/` only its own entries (the `targets.json` destinations under it, the state file, `backup/`, `checks/`), keep every other entry, name each kept top-level one on a `kept` line, and delete the folder itself only when empty. An own-named entry that is a symbolic link is kept; an entry it cannot delete gets a `no access` line and exit 1. An unreachable copy: this step is skipped.

#### Scenario: Any foreign entry stays
- **WHEN** the data folder holds entries of any names other than the ones solo-sdd writes (a dotfile, `state.json.bak`, `templatesx`), and `uninstall --purge` is run
- **THEN** each of them is still there with its content, and a `kept` line names each top-level one

#### Scenario: The checks cache and backups go
- **WHEN** `checks/` and `backup/` exist in the data folder and `uninstall --purge` is run
- **THEN** both are deleted and no `kept` line names them

#### Scenario: An own name that is a link
- **WHEN** `checks` in the data folder is a symbolic link to a folder outside it, and `uninstall --purge` is run
- **THEN** the link and the outside folder's content stay, and a `kept` line names `~/.local/share/solo-sdd/checks`

#### Scenario: An entry that cannot be deleted
- **WHEN** every recorded copy is reached, and an own entry of the data folder cannot be deleted for lack of permission
- **THEN** a `no access` line names it, the other entries are handled as usual, exit code 1

#### Scenario: A recorded copy is unreachable
- **WHEN** a recorded copy lies in a folder with mode 000, `backup/`, `checks/` and `~/.local/share/openspec/schemas/solo` exist, and `uninstall --purge` is run
- **THEN** `backup/`, `checks/`, `state.json` and the schema folder stay, the copies it reached are removed as by `uninstall`, exit code 1
