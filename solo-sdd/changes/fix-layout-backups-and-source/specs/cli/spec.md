## MODIFIED Requirements

### Requirement: Uninstall restores
`solo-sdd uninstall` SHALL delete copies whose content matches the last deployment (with emptied skill folders), remove the block from rules files (a file that was only the block is deleted), remove from `settings.json` exactly what `_hooks` recorded (with a backup), and delete the deployment keys from the state, except those of kept copies and of copies it cannot reach; one it cannot reach is named with exit 1. A repeated `install` sees a kept copy as `drift` and does not overwrite the edit.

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
- **WHEN** `uninstall --purge` is run and the data folder holds only what solo-sdd wrote there
- **THEN** `~/.local/share/openspec/schemas/solo` and `~/.local/share/solo-sdd/` are also deleted

#### Scenario: Purge with an owner integration
- **WHEN** `~/.local/share/solo-sdd/integrations/demo/integration` exists and `uninstall --purge` is run after `install`
- **THEN** that file is still there, a `kept` line names `~/.local/share/solo-sdd/integrations`, `state.json`, `ALGORITHM.md` and `templates/` are gone, exit code 0
