## MODIFIED Requirements

### Requirement: Settings file writes
A command about to change `solo-sdd/config` (`config set` and `unset`, `integrations enable` and `disable`, the settings screen, `init`) SHALL refuse one that is a symlink, wherever it leads, before it changes any file, naming the link: exit 1, on the screen a message. It SHALL replace the file atomically: a write that fails SHALL leave the old bytes and no temporary file.

#### Scenario: A symlinked settings file
- **WHEN** `solo-sdd/config` is a symlink, dangling or to a file, and `config set dispatch.limit 3`, `integrations disable antislop`, `init --reconfigure --team` or a save on the settings screen runs
- **THEN** the write is refused naming `solo-sdd/config is a symlink`, the link and its target are as before, a dangling target is not created, `AGENTS.md` is unchanged

#### Scenario: A symlink and nothing to change
- **WHEN** `solo-sdd/config` is a symlink to a valid file that is no other file `init` lays out or changes, and `init --yes` runs without `--reconfigure`, or it is a symlink to any valid file and `config set` gives the value the file has
- **THEN** exit 0, the link and its target are as before

#### Scenario: A failed write
- **WHEN** the replacement of `solo-sdd/config` fails in `config set`
- **THEN** exit 1 with `cannot write solo-sdd/config`, the file has its old bytes, `solo-sdd/` holds no other new file
