## MODIFIED Requirements

### Requirement: Secret file reads in Bash
As an accident guard, not a boundary, `guard` SHALL refuse a Bash command that gives a `.env` file path to a program, redirects input from it, runs `source` or `.` on it, or copies or moves it. `ls`, `test`, `[`, `stat`, `touch`, `chmod`, `git check-ignore`, `grep`/`rg` with `-c`, `-q` or `-l` and an output redirect into it SHALL pass, only in a plain command: one holding `#`, `$'`, `${`, `$(`, a backquote or a backslash SHALL be refused when it names a `.env` file anywhere.

#### Scenario: Indirect reads in Bash
- **WHEN** the agent runs `python3 -c "print(open('.env').read())"`, `cp .env /tmp/e`, `source .env && echo ok`, `git diff .env` or `while read l; do echo $l; done < .env`
- **THEN** each command is refused

#### Scenario: A command that is not plain
- **WHEN** the agent runs `echo ${X:- #}; cat .env`, `echo hi # see .env` or `echo ${X:-"}" #}; env`
- **THEN** each command is refused

#### Scenario: Allowed uses
- **WHEN** the agent runs `test -f .env`, `ls -la .env`, `grep -c '^API_KEY=.' .env`, `echo 'API_KEY=' >> .env` or `cat .env.example`
- **THEN** each command passes

#### Scenario: A long token answered in time
- **WHEN** the agent runs `echo ` followed by 20,000 `$(` with no space, `$a` repeated 40,000 times followed by `; cat .env`, `git add ` followed by 20,000 `$(`, `echo ` followed by 20,000 `$(` and `.env`, `git add ` followed by 20,000 `$(` and `.env`, or `cat ` followed by `x.env.x` repeated 5,715 times
- **THEN** the secret check (`guard_secrets_bash`) decides each within 2 s and the hook's run answers within 8 s, both of CPU time of the guard's work (a bound for these forms beside the 5 seconds of Hostile command text), never by its 10-second timeout and never naming `errors.log`: the first passes, the second and fourth are refused with the `.env` read reason, the third passes, the fifth is refused with the reason `Do not add .env to git`, the sixth passes

#### Scenario: Names kept by the faster search
- **WHEN** the agent runs `cat x=.env`, `cat (.env)`, `cat $.env`, `cat ${X}/.env`, `cat a/b/.env.local`, `cat a.env.local` or `cat .env.example`, each also behind `echo ${X}; ` (not plain), and `git add .ENV` and `git add .env/`
- **THEN** each gets the verdict it gets on main: the `cat` forms are refused except `cat a.env.local` and `cat .env.example`, which pass, in both forms; `git add .ENV` passes and `git add .env/` is refused with the reason `Do not add .env to git`

### Requirement: Unreadable guard input refused
`guard` SHALL answer `deny` naming `guard input` and `~/.claude/hook-state/errors.log`, and write the error there, when stdin is not a JSON object, or a call of Bash, Read, Grep, Write, Edit, MultiEdit or NotebookEdit has a `tool_input` that is not an object or a `cwd` that is not a string. A present `command`, `file_path` or `notebook_path` that is not a string SHALL deny naming its secret check instead. Other tools pass as before.

#### Scenario: Stdin is not a JSON object
- **WHEN** `guard` gets `[1]`, an empty stdin or text that is not JSON
- **THEN** the answer is `deny` naming `guard input`, and `errors.log` holds the error

#### Scenario: A field of the wrong type
- **WHEN** `guard` gets a `Read` with `cwd` `5`, `0` or `[]`, a Read, Bash or Write call whose `tool_input` is `["README.md"]`, `0` or `[]`, a Bash call with `command` `5`, `0`, `[]` or `false`, a `Write` with `file_path` `5` or `0`, a `Read` with `file_path` `5` or `["a/.env"]`, or a `NotebookEdit` with `notebook_path` `["a.ipynb"]`
- **THEN** the answer is `deny` naming `guard input` for the `cwd` and `tool_input` cases, `guard_secrets_bash` for `command` and `guard_env_write` for the Write `file_path` and `notebook_path`, and `guard_env_read` for the Read `file_path`

#### Scenario: Absent fields and other tools
- **WHEN** `guard` gets a `Read` with `cwd` null, a Bash call with `command` null, a `Write` with `tool_input` null, or an `AskUserQuestion` with `tool_input` `0` and `cwd` `5`
- **THEN** no answer comes

#### Scenario: Hostile command text
- **WHEN** `guard` gets a Bash command with unbalanced quotes, an unterminated heredoc, nested `$(` and backquotes (1,000 levels of `$(` at most), or 100,000 characters of `\"` pairs or of `a |` inside one quoted `grep` pattern, none naming a secret
- **THEN** no answer comes, `errors.log` stays empty, and each call returns within 5 s of the guard's CPU time
