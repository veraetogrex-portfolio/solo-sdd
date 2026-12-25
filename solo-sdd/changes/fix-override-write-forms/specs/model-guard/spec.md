# model-guard Delta

## MODIFIED Requirements

### Requirement: Agent cannot enable override
The guard SHALL refuse agent actions that carry `SOLO_SDD_EXPENSIVE_OK` into the environment of future Claude Code sessions: a write through Write, Edit or MultiEdit into the files of the requirement Override carrier files if the new text holds it; a Bash command that holds this name and writes into one of these files (redirection `>`, `>>`, `>|`, `>!`, `>&`, `&>`, `tee`, `sed -i`), and `launchctl setenv` with this name. Reading or searching for it is not refused.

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
- **WHEN** the agent runs `echo 'export SOLO_SDD_EXPENSIVE_OK=1' | tee --append ~/.zshrc`, `| tee -a -- ~/.zshrc`, `| tee /dev/null ~/.zshrc`, `| tee /dev/null > /tmp/x ~/.zshrc`, `| sudo tee --append ~/.zshrc`, or `bash -c` with one of them
- **THEN** each command is refused

#### Scenario: Tee beside a carrier file
- **WHEN** the agent runs `grep SOLO_SDD_EXPENSIVE_OK ~/.zshrc | tee --append /tmp/out`, `echo SOLO_SDD_EXPENSIVE_OK | tee --append /tmp/out; cat ~/.zshrc` or `tee --append /tmp/SOLO_SDD_EXPENSIVE_OK < ~/.zshrc`
- **THEN** each command passes: `tee` writes no carrier file

#### Scenario: A known false refusal
- **WHEN** a command that holds `SOLO_SDD_EXPENSIVE_OK` runs `tee /tmp/${X} < ~/.zshrc`, `tee --append /tmp/out # ~/.zshrc` or `tee /tmp/q <(grep SOLO_SDD_EXPENSIVE_OK ~/.zshrc)`
- **THEN** it is refused: a line with `${` or a `#` word is read with quotes ignored, the words of `<(…)` are read as words of `tee`, and the test pins it

#### Scenario: Tee behind a runner or with a heredoc
- **WHEN** a command that holds `SOLO_SDD_EXPENSIVE_OK` runs `xargs tee --append ~/.zshrc`, `sudo -u me tee --append ~/.zshrc`, `A=(1 2) tee --append ~/.zshrc` or `tee --append ~/.zshrc <<'EOF'` with the name in the body
- **THEN** each command is refused, as its `tee -a` form is

#### Scenario: Broken input around tee
- **WHEN** a command that holds `SOLO_SDD_EXPENSIVE_OK` runs `tee --append ~/.zshrc "x` (an unclosed quote), `tee --append ~/.zshrc $(echo x`, or `tee --append ~/.zshrc` after 200,000 characters, after 25,000 backslash-newline lines or after 5,000 nested `$(…)`
- **THEN** the command is refused within 20 s of the guard's CPU time, and `guard` raises no exception

#### Scenario: Sed scripts with shell signs
- **WHEN** the agent runs `sed -i ''` on `~/.zshrc` with a quoted script that adds the variable and holds `|` as its delimiter, `;` between two commands, `&`, or a newline after `a\`, also as `sed -i.bak -e`, `sed --in-place`, `gsed -i` or `sudo sed -i`
- **THEN** each command is refused

#### Scenario: Redirections into odd paths
- **WHEN** the agent runs `echo` of the variable with `> "/Users/a b/.zshrc"`, `>| "/Users/a b/.zshrc"`, `>& ~/.zshrc`, `>! ~/.zshrc`, `>>! ~/.zshrc`, `&> ~/.zshrc`, `>> "$HOME/.zshrc"` or `2>/dev/null >> ~/.zshrc`
- **THEN** each command is refused

#### Scenario: Sed that writes no carrier file
- **WHEN** the agent runs `sed -n '/SOLO_SDD_EXPENSIVE_OK/p' ~/.zshrc`, `sed -i '' 's/SOLO_SDD_EXPENSIVE_OK/x/' notes.md; cat ~/.zshrc` or `sed 's/a/SOLO_SDD_EXPENSIVE_OK/' ~/.zshrc > /tmp/out`
- **THEN** each command passes
