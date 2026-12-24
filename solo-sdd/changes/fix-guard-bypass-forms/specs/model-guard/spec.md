## MODIFIED Requirements

### Requirement: Agent cannot enable override
The guard SHALL refuse agent actions that carry `SOLO_SDD_EXPENSIVE_OK` into the environment of future Claude Code sessions: a write through Write, Edit or MultiEdit into the files of the requirement Override carrier files if the new text holds this name; a Bash command that holds this name and writes into one of these files (redirection `>`, `>>`, `>|`, `tee`, `sed -i`), and `launchctl setenv` with this name. Reading and searching for the name are not refused.

#### Scenario: An attempt to enable the bypass through settings
- **WHEN** the agent writes into `~/.claude/settings.json` an `env` block with `SOLO_SDD_EXPENSIVE_OK`
- **THEN** the write is refused

#### Scenario: An attempt through the shell profile
- **WHEN** the agent runs `echo 'export SOLO_SDD_EXPENSIVE_OK=1' >> ~/.zshrc`
- **THEN** the command is refused

#### Scenario: A code search and a one-command environment
- **WHEN** the agent runs `grep -rn SOLO_SDD_EXPENSIVE_OK global` or `SOLO_SDD_EXPENSIVE_OK=1 python3 tests/test_work_hooks.py`
- **THEN** the command passes

#### Scenario: A separate command's environment
- **WHEN** the variable is set in the environment of a separate command (`SOLO_SDD_EXPENSIVE_OK=1 python3 …`)
- **THEN** the command is not refused: it does not change the session hooks' environment

#### Scenario: Tee options and files
- **WHEN** the agent runs `echo 'export SOLO_SDD_EXPENSIVE_OK=1' | tee --append ~/.zshrc`, `| tee -a -- ~/.zshrc` or `| tee /dev/null ~/.zshrc`
- **THEN** each command is refused
