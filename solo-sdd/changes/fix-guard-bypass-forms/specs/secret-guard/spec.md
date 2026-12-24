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
- **THEN** the secret check (`guard_secrets_bash`) decides each within 4 s and the hook's run answers within 8 s, both of CPU time of the guard's work (a bound for these forms beside the 5 seconds of Hostile command text), never by its 10-second timeout and never naming `errors.log`: the first passes, the second and fourth are refused with the `.env` read reason, the third passes, the fifth is refused with the reason `Do not add .env to git`, the sixth passes

#### Scenario: Names kept by the faster search
- **WHEN** the agent runs `cat x=.env`, `cat (.env)`, `cat $.env`, `cat ${X}/.env`, `cat a/b/.env.local`, `cat a.env.local` or `cat .env.example`, each also behind `echo ${X}; ` (not plain), and `git add .ENV` and `git add .env/`
- **THEN** each gets the verdict it gets on main: the `cat` forms are refused except `cat a.env.local` and `cat .env.example`, which pass, in both forms; `git add .ENV` passes and `git add .env/` is refused with the reason `Do not add .env to git`

#### Scenario: A Monitor command
- **WHEN** an agent calls the `Monitor` tool with `tail -f .env`
- **THEN** the call is refused as the same Bash command is
