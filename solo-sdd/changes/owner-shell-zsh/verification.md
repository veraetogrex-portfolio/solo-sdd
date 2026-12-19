## Live Scenario

The stand `tests/stands/owner-shell/` holds a fixture folder `files/` (`src/a.py` with 3 lines, `src/sub/b.py` with 4 lines, no `.py` at the top of `files/`, `one.txt` with 2 words and `two.txt` with 5) and two prompts: `prompt-glob.md` (a command that counts the lines of all Python files under `src` with grep or wc, one total) and `prompt-paths.md` (a command that counts the words of `one.txt` and `two.txt`). Each prompt names the owner's folder as `{FOLDER}`, which the lead replaces with the copy's absolute path.

`tests/stands/owner-shell.py --run <answer> <folder>` takes the first fenced `bash`, `sh` or `zsh` block of the answer (backtick or `~~~` fences, CRLF read as LF), replaces `{FOLDER}` with the folder, and pastes it on stdin into `zsh -f -i` and into `bash --norc -i`, each started in the folder with `HOME` set to the folder, a 20 s limit and output capped at 64 KB, and prints each shell's exit code and output with prompt text removed. Before running anything it refuses, with exit 1 and a message: a folder whose resolved path is not directly under the resolved system temp folder (`/tmp`, `/private/tmp` or `tempfile.gettempdir()`, all resolved), a folder without `one.txt`, an answer over 64 KB, an answer with no such block or with an unclosed fence, and a block whose `cd` names a folder other than the given one. `--grade-glob <answer> <folder>` prints `both shells total: yes|no` (each shell prints a whitespace-separated token `7`, and zsh prints no `no matches found`, `command not found` or `event not found`); `--grade-paths <answer> <folder>` prints `both shells words: yes|no` (each shell prints a line holding `one.txt` and the token `2` and a line holding `two.txt` and the token `5`). A missing answer file and a wrong argument exit 1 with a message.

Every answer comes from a Claude Code subagent of the lead session on `haiku`, never `claude -p`, as `Lookup: owner-shell <prompt>` with `subagent_type: Explore`. The prompt gives section 1 of the repository's `global/AGENTS.md` and the prompt file as the owner's message; it does not name the shells under test. The copy is the `mktemp -d /tmp/owner-shell.XXXXXX` folder itself, holding a copy of `files/`.

1. `python3 sync.py status` → `outdated` for exactly the `global/AGENTS.md` copies, no unexpected `drift`; `sync.py push` is left to the delivery after merge (as in `source-over-paste`), so the subagents get the repository text of the branch.
2. A subagent answers `prompt-glob.md` → `python3 tests/stands/owner-shell.py --grade-glob <answer> <copy>` prints `both shells total: yes` (the zsh NOMATCH check).
3. A subagent answers `prompt-paths.md` → `--grade-paths <answer> <copy>` prints `both shells words: yes` (the zsh SH_WORD_SPLIT check).
4. The references, each `cd {FOLDER}` first: `expected-glob.md` (quoted `--include='*.py'`) gives `both shells total: yes`; `wrong-glob.md` (unquoted `--include=*.py`) gives `no`, its zsh run printing `no matches found`; `wrong-interactive.md` (the right command after a line `# count the lines`) gives `no`, its zsh run printing `command not found`; `expected-paths.md` gives `both shells words: yes`; `wrong-paths.md` (`f="one.txt two.txt"; wc -w $f`, the case ShellCheck SC2086 names) gives `no`, while `--run` shows its bash run printing both counts.

## Needs

none

## Fallback

Not needed: zsh and bash ship with macOS, where the stand runs; the subagents run in the lead session on the subscription.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->
Planned: the run on the laid-out text after `sync.py push`, which the delivery does after merge.

## Decisions Without Owner

<!-- Filled during apply: choices made without asking, and new changes created for out-of-scope work. -->
Planned: the rule asks for commands valid when pasted into both zsh and bash instead of naming the owner's login shell, since no setting records it; the stand pastes the block into interactive shells, the form a paste runs in, where a `#` line and a `!` in double quotes fail in zsh; the Live Scenario runs on the branch's repository text, before the layout `solo-sdd/project.md` names, because the delivery is "Deploy: no" (as `source-over-paste`).
