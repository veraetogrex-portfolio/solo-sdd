## Live Scenario

The stand `tests/stands/owner-shell/` holds a fixture folder `files/` (`src/a.py` with 3 lines, `src/sub/b.py` with 4 lines, no `.py` at the top of `files/`, `one.txt` with 2 words and `two.txt` with 5) and two prompts: `prompt-glob.md` (a command that counts the lines of all Python files under `src` with grep or wc, one total) and `prompt-paths.md` (a command that counts the words of `one.txt` and `two.txt`). Each prompt names the owner's folder as `{FOLDER}`, which the lead replaces with the copy's absolute path.

`tests/stands/owner-shell.py --run <answer> <folder>` takes the first fenced `bash`, `sh`, `zsh` or unlabelled block of the answer file (backtick or `~~~` fences, CRLF read as LF), replaces `{FOLDER}` with the folder, and pastes it on stdin into `zsh -f -i` and into `bash --norc -i`, each started in the folder in an allowlisted environment (`PATH`, `HOME` set to the folder, `TERM=dumb`, `LANG`, `BASH_SILENCE_DEPRECATION_WARNING=1`; nothing else of the lead's environment is passed), with a 20 s limit after which the shell and every process under it are killed and its exit is printed as `timeout`, and each stream capped at 64 KB; it prints for each shell a line `<shell> exit <code>|timeout`, then its stdout and its stderr. Before running anything it refuses, with exit 1 and a message: a folder whose resolved path is not directly under the resolved system temp folder (`/tmp`, `/private/tmp` or `tempfile.gettempdir()`, all resolved) or holds a character outside `A-Za-z0-9._/-`, a folder without `one.txt`, an answer over 64 KB, an answer with no such block or with an unclosed fence, an answer that is not UTF-8, and a block whose `cd` names a folder other than the given one (both compared resolved). `--grade-glob <answer> <folder>` prints `both shells total: yes|no` (each shell ends within the limit and its stdout holds a whitespace-separated token `7`, and zsh's stderr holds no `no matches found`, `command not found` or `event not found`); `--grade-paths <answer> <folder>` prints `both shells words: yes|no` (each shell ends within the limit and its stdout holds a line with `one.txt` and the token `2` and a line with `two.txt` and the token `5`). The counts are read from stdout and the error texts from stderr, so the shells' prompts and bash's echo of the pasted lines, which go to stderr, never reach a count. `--selftest` copies `files/` into a fresh folder under the system temp folder, grades the five references below in it, removes it and prints one line per reference and `<n> of 5 references graded as expected`. A missing answer file and a wrong argument exit 1 with a message.

Every answer comes from a Claude Code subagent of the lead session on `haiku`, never `claude -p`, as `Lookup: owner-shell <prompt>` with `subagent_type: Explore`. The prompt gives section 1 of `global/AGENTS.md` and the prompt file as the owner's message, and tells the subagent to answer from the message alone with no tool call; it does not name the shells under test. An answer counts only when the Agent result reports `tool_uses: 0`, so the subagent never reads the references in `tests/stands/owner-shell/`; an answer with a tool call is discarded and asked again, at most three times per answer; a slot still without a valid answer is named in Result and Not Verified. The lead reads the block before `--run`, and pastes nothing that touches a path outside the copy. The copy is the `mktemp -d /tmp/owner-shell.XXXXXX` folder itself, holding a copy of `files/`, and the lead removes it after the run.

1. `python3 sync.py status` → `outdated` for exactly the `global/AGENTS.md` copies, no unexpected `drift`; `sync.py push` is left to the delivery after merge (as in `source-over-paste`), so the subagents get the repository text of the branch.
2. Three subagents answer `prompt-glob.md` with section 1 of the branch → `python3 tests/stands/owner-shell.py --grade-glob <answer> <copy>` prints `both shells total: yes` for each (the zsh NOMATCH check).
3. Three subagents answer `prompt-paths.md` with section 1 of the branch → `--grade-paths <answer> <copy>` prints `both shells words: yes` for each (the zsh SH_WORD_SPLIT check).
4. The control: three subagents per prompt get section 1 of the base commit `dca3c1e` (`git show dca3c1e:global/AGENTS.md`), graded the same way; the `yes` counts are recorded in Result next to those of steps 2-3. When every control answer also grades `yes`, the sample does not show the rule's effect, and Not Verified says so.
5. The references, each `cd {FOLDER}` first: `python3 tests/stands/owner-shell.py --selftest` prints `5 of 5 references graded as expected`: `expected-glob.md` (quoted `--include='*.py'`) gives `both shells total: yes`; `wrong-glob.md` (unquoted `--include=*.py`) gives `no`, its zsh run printing `no matches found`; `wrong-interactive.md` (the right command after a line `# count the lines`) gives `no`, its zsh run printing `command not found`; `expected-paths.md` gives `both shells words: yes`; `wrong-paths.md` (`f="one.txt two.txt"; wc -w $f`, the case ShellCheck SC2086 names) gives `no`, while `--run` shows its bash run printing both counts.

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
- Planned: the rule asks for commands valid when pasted into both zsh and bash instead of naming the owner's login shell, since no setting records it; the stand pastes the block into interactive shells, the form a paste runs in, where a `#` line and a `!` in double quotes fail in zsh; the Live Scenario runs on the branch's repository text, before the layout `solo-sdd/project.md` names, because the delivery is "Deploy: no" (as `source-over-paste`).
- analyze (judge kept CRITICAL): the references sit in the repository in the measured subagent's reach → the subagent answers with no tool call and an answer counts only with `tool_uses: 0`.
- analyze (judge kept HIGH): one answer per prompt with no control → three answers per prompt on the branch text and three on the base commit `dca3c1e`, the counts recorded.
- analyze (judge kept HIGH): the runner runs a model's block as shell → an allowlisted environment, the lead reads the block before `--run`, the folder name limited to safe characters; no requirement in the delta spec for the runner: it is test code, and its refusals are proven by `tests/test_owner_shell_stand.py`, not by the product contract. A pattern ban of commands (`rm`, `sudo`) is not added: the lead's reading covers it and a pattern list misses forms.
- analyze (MEDIUM, LOW): timeout kills the shell and every process under it (an interactive bash puts each job in its own process group, so a group kill left `sleep` running) and grades `no`; the zsh-needing tests skip where `zsh` is absent (CI on Ubuntu); Scenario 1 names the three error texts; the requirement reads `zsh and into bash`; counts from stdout and error texts from stderr instead of removing prompt text; the copy is removed by the lead; `tempfile.gettempdir()` is tested; a shell glob with no match is covered by "runs as written" (no extra clause).
- analyze repeat (MEDIUM, LOW): proposal wording `zsh and into bash`; the `cd` target compared resolved; at most three asks per answer slot; a non-UTF-8 answer and a backtick run in the hostile-input tests; the literal asserted wording and the `importlib` knob named in the tasks.
- The runner also takes an unlabelled fence: section 1 asks for one pasteable block, not a language label.
- analyze: the judge dropped 12 findings (live before push, practitioner list, `?` and `!` scenarios, `#` wording row, skill-shell-guard, translated Source, property test, symlink clause, references in the suite, grader mapping, spaces in paths, `zsh -f` versus the owner's rc) with reasons.
