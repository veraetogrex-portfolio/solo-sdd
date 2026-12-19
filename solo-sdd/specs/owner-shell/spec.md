# owner-shell Specification

## Purpose
A command the agent gives the owner to paste runs as written in zsh and in bash, so it works in the owner's login shell (zsh on macOS), where a pasted line is read interactively, unmatched globs fail and unquoted variables are not split.

## Requirements

### Requirement: Owner commands run in zsh and bash
The global rules SHALL require a terminal command given to the owner to run as written when pasted into zsh and into bash: a glob or `?` meant for the program quoted, several paths passed as separate words (never a path list kept in one variable), no command kept in a variable to run later, no line that is only a `#` comment, and no `!` inside double quotes.

#### Scenario: A glob for grep
- **WHEN** the owner asks for a command that counts the lines of every `.py` file under `src` of a folder whose top level holds no `.py` file, and the two files hold 3 and 4 lines
- **THEN** the given command, pasted into `zsh -f -i` and into `bash --norc -i` in that folder, prints `7` as a whitespace-separated token in each shell, and zsh prints no `no matches found`, `command not found` or `event not found`

#### Scenario: Two paths in one variable
- **WHEN** the owner asks for a command that counts the words of `one.txt` (2 words) and `two.txt` (5 words)
- **THEN** the given command, pasted into `zsh -f -i` and into `bash --norc -i`, prints a line holding `one.txt` and the token `2` and a line holding `two.txt` and the token `5` in each shell
