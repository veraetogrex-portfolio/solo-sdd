# secret-guard Delta

## ADDED Requirements

### Requirement: Text in a command that is not plain
In a command that is not plain `guard` SHALL NOT count a `.env` name or a dump word in the body of a heredoc with a quoted marker, outside any substitution, that only Heredoc text readers get, nor a `.env` name in a `grep` or `rg` pattern that is one quoted word, piped to them only. Such text SHALL count when the call elsewhere names a word of Words that run text, runs a program by path or variable or defines a function, and wherever the guard cannot tell text from commands as the shell does.

#### Scenario: Words that run text
- **WHEN** a command holds, outside that heredoc body or pattern, in quotes, another pattern and substitutions too, a word `sh`, `bash`, `zsh`, `dash`, `ksh`, `csh`, `tcsh`, `fish`, `source`, `eval`, `alias`, `function`, `xargs`, `trap`, `builtin`, `parallel`, `script`, `stdbuf`, `setsid`, `arch`, `watch`, `noglob`, `nocorrect`, `coproc` or `repeat`, an option `-exec`, `-execdir`, `-ok` or `-okdir`, or a word `.` before a file name or `--`
- **THEN** its text counts, also where the word runs nothing: a known false refusal

#### Scenario: Text written by a heredoc
- **WHEN** the agent runs `echo "$(date)"; cat > notes.md <<'EOF'` with the body lines `Keep keys in .env` and `run env | sort`, the same with `<<"EOF"`, with `<<-'EOF'` and a tab before the closing marker, with `| tee copy.md` after the marker, or `python3 - <<'EOF'` with the body `s = "a\n.env\n"` and `echo "$(date)"` on the line after the closing marker
- **THEN** each command passes, as it does without the substitution, also with the body lines `# Title` and `in case of env`

#### Scenario: A quoted search pattern
- **WHEN** the agent runs `grep -n "\.env" docs/hooks.md`, `grep -n "\.env\|bash" docs/hooks.md`, `grep -rn 'env_file\|\.env' src | head -5`, `echo "$(date)"; rg -n -e "\.env" src` or `T="${TMPDIR:-/tmp}"; grep -n "process.env" src/main`
- **THEN** each command passes

#### Scenario: A read beside the text
- **WHEN** the agent runs `echo "$(date)"; cat > a <<'EOF'` with the body `text` and `cat .env` or `printenv` on the line after the closing marker, `echo "$(date)"; cat .env - <<'EOF'` with the body `text`, `grep "a\|b" ".env"`, `grep -e "a\|b" ".env"`, `grep -f ".env" "a\b"`, `grep --context "a\|b" ".env"` (BSD `grep` takes no next word there), `grep "a\|b" -e ".env"`, `grep -9Z "a\b" ".env"`, `echo "$(date)"; grep "$(cat .env)" f`, or, a known false refusal, `grep -n -e"\.env" f` or `X=$(grep -n "\.env" f)`
- **THEN** each command is refused

#### Scenario: Text a command may run
- **WHEN** the agent runs, after `echo "$(date)"; `, `bash <<'EOF'`, `cat <<'EOF' | sh`, `bash -s $(true; cat f) <<'EOF'`, `cat <<'EOF' > >(sh)`, `cat <<'EOF' | tee >(sh)`, `(cat <<'EOF'` closed by `) | sh`, `cat $(cat <<'EOF'` closed by `)`, `cat() { sh; }; cat <<'EOF'`, `alias cat=sh; cat <<'EOF'`, `cat > x <<'EOF'` followed by `sh x`, `source x`, `. x`, `sudo -u a sh x`, `echo "$(sh x)"`, `MSG="a b" bash x`, `A+=1 ./x`, `ls x | xargs -n1 bash`, `find . -name x -exec {} \;`, `trap '. ./x' 0`, `. -- ./x`, `env -u HOME ./x`, `exec -a n ./x`, `./x` or `$X`, each with the body `cat .env`, or `grep -o "cat .env" f | sh`, `grep "\.env" f | xargs cat` or `grep -oh "cat .env" f > x; sh x`
- **THEN** each command is refused, as are `(echo done; cat <<'EOF'` closed by `) | awk 1`, `if cat <<'EOF'` closed by `then :; fi | awk 1` and `cat <<'EOF' | { cat; } | awk 1` with the body `.env`: a compound command and a pipe into another program than a text reader anywhere in the call

#### Scenario: A heredoc the guard cannot read
- **WHEN** a command that is not plain has `cat .env` on a line of its own after a line with `# <<'E'`, `echo "a <<'E'`, `echo \<<'E'`, `cat <<'A-B'`, `cat <<'E'x`, `cat <<E`, `cat f # <<'E'`, `echo 'a <<"E"'`, a vertical tab or a no-break space between `<<` and `'E'`, a `<<` split by a backslash and a newline, `echo $((1<<'E'`, `echo ${X:-"}" <<'E'` or `cat <<'E' \`, or its heredoc has no closing marker
- **THEN** each command is refused

#### Scenario: The commands the shell runs
- **WHEN** bash runs a script that is not plain, its first line `echo "$(date)"`, of lines drawn from heredoc openings, closing markers, comments, open and closed quotes, substitutions, groups, pipes, a redirect into a file, `cat .env` and a last `sh` of that file, and prints the `.env` file
- **THEN** `guard` refuses the script

#### Scenario: Long text answered in time
- **WHEN** a command that is not plain holds 2,000 heredocs, 150 heredocs in one pipeline, a body of 100,000 lines, an unterminated heredoc of 100,000 lines, 1,000 nested `$(` in a body, or a quoted pattern of 100,000 characters
- **THEN** `guard` answers within 5 s of its CPU time and `errors.log` stays empty

## MODIFIED Requirements

### Requirement: Secret file reads in Bash
Against accidents, `guard` SHALL refuse a Bash command that gives a `.env` file path to a program, redirects input from it, runs `source` or `.` on it, or copies or moves it. `ls`, `test`, `[`, `stat`, `touch`, `chmod`, `git check-ignore`, `grep`/`rg` with `-c`, `-q` or `-l` and an output redirect into it SHALL pass, only in a plain command: one holding `#`, `$'`, `${`, `$(`, a backquote or a backslash SHALL be refused when it names a `.env` file outside Text in a command that is not plain.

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

### Requirement: Environment dumps refused
Against accidental dumps, `guard` SHALL refuse a Bash command that runs `env` or `printenv` without arguments, `set` without arguments, `export -p` or `declare -p`, alone or in a pipe, and a command that is not plain and holds such a word outside a heredoc body of Text in a command that is not plain, a quoted argument of `grep` or `rg` free of `$(` and a backquote, or an `env` at a command position with its options, values, assignments, a literal nested `env` and a program that is no dump word.

#### Scenario: A shell dump
- **WHEN** the agent runs `set | grep -i api` or `export -p`
- **THEN** the command is refused

#### Scenario: A dump word in a search pattern
- **WHEN** the agent runs `grep -n "secret\|printenv\|env |echo \$" skills/debug-profile/SKILL.md` or `grep -n "foo\|env\[" global/sdd_eval.py`
- **THEN** the command passes

#### Scenario: env runs a program next to a substitution
- **WHEN** the agent runs `[ -n "$(git status --short)" ] && echo yes; (cd /tmp && env -i HOME=$HOME PATH=/usr/bin:/bin python3 report.py < /dev/null | tail -4)`, `echo "$(date)"; env X=1 python3 -V`, `echo "$(date)"; env -u HOME python3 -V`, `echo "$(date)"; env -C /tmp python3 -V`, `echo "$(date)"; env LC_ALL=C grep "printenv" f` or `echo "$(date)"; env -u HOME grep "printenv" f`
- **THEN** the command passes

#### Scenario: Dumps still refused
- **WHEN** the agent runs `env`, `env | grep TOKEN`, `printenv`, `grep x "$(env)"`, `echo "$(date)"; env -i HOME=$HOME printenv`, `echo "$(date)"; env -u X printenv`, `echo "$(date)"; env X=1 xargs printenv`, `echo "$(date)"; env -C /tmp printenv`, `echo "$(date)"; env X=1 e""nv`, `echo "$(date)"; env p""rintenv`, `echo "$(date)"; env -u HOME /usr/bin/env`, `echo "$(date)"; env -u HOME "env"`, `echo "$(date)"; env -S "X=1 printenv"`, `echo "$(date)"; env -u printenv`, `echo "$(date)"; grep -o "printenv" f | sh`, `echo "$(date)"; grep x f | xargs "printenv"`, `echo "$(date)"; grep "${HOME}env" f`, `echo "$(date)"; env Y="$(env -u X printenv)" sh -c 'echo $Y'`, `echo "$(date)"; rg --pre "printenv" x f`, `echo "$(date)"; rg "--pre=printenv" x f`, `echo "$(date)"; rg --hostname-bin "printenv" x f`, `echo "$(date)"; env A-B=1`, `echo "$(date)"; env -i 'A B=1'`, `echo "$(date)"; { grep -o "printenv" f; } | sh`, `echo "$(date)"; (grep -o "printenv" f) | sh`, `echo "$(date)"; grep -o "printenv" f | tee >(sh)`, `echo "$(date)"; grep -o "printenv" f | python3 -`, `echo "$(date)"; sudo -u grep "env"`, `echo "$(date)"; env X=1 /usr/bin/e[n]v`, `echo "$(date)"; env A.B=1 >/dev/null`, `echo "$(date)"; env A-B=1 2>&1 | head`, `echo "$(date)"; env A.B=1 > /tmp/x`, `echo "$(date)"; env -i 'A B=1' 2>&1`, `echo "$(date)"; grep -o "printenv" f | sudo -u cat sh`, `echo "$(date)"; grep -o "printenv" f | env -u tee sh`, `echo "$(date)"; grep -o "printenv" f | exec -a cat sh`, `echo "$(date)"; grep -o "printenv" f | >cat sh`, `echo "$(date)"; exec -a grep "env"`, `echo "$(date)"; time -o grep "env"`, `echo "$(date)"; caffeinate -t grep "env"`, `echo "$(date)"; env A.B=1 >& 2`, `echo "$(date)"; env A.B=1 2>& 1`, `echo "$(date)"; env A.B=1 >& /tmp/x`, `echo "$(date)"; env A.B=1 <& 0`, `echo "$(date)"; env A.B=1 {fd}>/tmp/x`, `echo "$(date)"; env A.B=1 {fd}>&1`, `echo "$(date)"; env >! /dev/stdout`, `echo "$(date)"; env A.B=1 >! /tmp/x`, `echo "$(date)"; env A.B=1 >>! /dev/stdout`, `echo "$(date)"; env A.B=1 >&! /tmp/x`, `echo "$(date)"; env A.B=1 &>! /tmp/x`, `echo "$(date)"; >! grep "printenv"`, `echo "$(date)"; >| grep "printenv"`, `echo "$(date)"; A=1 &>| grep "printenv"`, `echo "$(date)"; 2>| rg "printenv"`, `echo "$(date)"; >&| grep "printenv"`, `echo "$(date)"; grep -o "printenv" f \>|sh`, `echo "$(date)"; grep -o "printenv" f \>| sh`, `echo "$(date)"; grep -o "printenv" f x\>|sh`, `echo "$(date)"; grep -o "printenv" f \>|& sh`, `echo "$(date)"; rg -o "printenv" f \>|sh`, `echo "$(date)"; env LC_ALL=C grep -o "printenv" f \>|sh`, `echo "$(date)"; grep -o x f \>& "printenv"` or `echo "$(date)"; grep -o x f \<& "printenv"`
- **THEN** each command is refused: a program word is a dump word when `DUMP_WORDS` finds one in it with its quotes removed, a word with `=` is an assignment of `env`, a redirection (its fd, `{name}` fd, `>&`/`<&` operator and target) is no word, a redirection before the program word stops the cut of its command, an escaped `\>` or `\<` is no redirection, an option before the program stops the cut, an `env` option outside its table or a glob keeps the `env` counted, and a pipe into a program that is not a text reader (an interpreter included) or a `>(…)` anywhere keeps every search counted

#### Scenario: Other programs' scripts are not text
- **WHEN** the agent runs `echo "$(date)"; sed 's/.*/env/e' f` or `echo "$(date)"; awk 'BEGIN{"env" | getline x; print x}' /dev/null`
- **THEN** each command is refused

#### Scenario: Shell forms the exemption cannot read
- **WHEN** the agent runs `echo ${X:-"a b"}; grep "x env" f`, `echo "$(date)"; grep "env x`, `echo "$(date)"; grep "a\\" ; env ; "x"`, `echo "$(date)"; grep x f # it's`, a newline, `printenv; echo 'y'`, or `echo "$(true "; grep "; env; true "x")"`
- **THEN** each command is refused: a `#`, a form of `UNCUT`, a heredoc whose body stays counted or `case` anywhere in the command outside a heredoc body that does not count, an open quote or a trailing backslash leaves the whole command counted, and the inside of `$(…)`, `${…}` and a backquote is read with its own quotes and never cut; `echo "$(date)"; grep "x` passes, as it holds no dump word

#### Scenario: A wrapper option with a value
- **WHEN** the agent runs `env -u X printenv`, `env -C /tmp printenv`, `env -P /usr/bin printenv`, `/usr/bin/env -u X printenv`, `timeout 5 env -u X printenv`, `sudo -u root printenv`, `sudo -u root env`, `sudo -u root printenv GITHUB_TOKEN`, `env -u X sh -c env`, `sudo -u root sh -c printenv`, `caffeinate -t 5 printenv`, `caffeinate -w 1 printenv`, `exec -a NAME printenv`, `npx -p x printenv`, `npx --package x printenv`, `time -o /tmp/x printenv`, `/usr/bin/time -f %e printenv`, `time --output /tmp/x printenv` or `/usr/bin/time --format %e printenv`
- **THEN** each command is refused, and `env -u HOME python3 -V`, `env -C /tmp ls`, `env -u X sh -c ls`, `sudo -u root ls`, `caffeinate -t 5 ls`, `npx -p x eslint .`, `time -o /tmp/x ls`, `time --output /tmp/x ls` and `env -u X printenv HOME` pass

#### Scenario: A dump nested past the parsed depth
- **WHEN** the agent runs `eval eval eval eval env` or `eval eval eval eval printenv`
- **THEN** each command is refused: a text that `eval` or a shell's `-c` string hands on past three levels counts by any dump word in it; `eval eval eval eval ls` and `eval eval eval env X=1 python3 -V` pass, as the third level's program word is still read

#### Scenario: env runs env
- **WHEN** the agent runs `env env`, `env -i env`, `env -u X env`, `env FOO=1 env`, `env env -i`, `/usr/bin/env env`, `env /usr/bin/env`, `sudo env env`, `timeout 5 env env`, `env "env"`, `env -- env`, `env -uX env`, `env --unset=X env`, `printf x | env env`, `env -S env`, `echo "$(date)"; env "$(xargs printenv)"/env ls`, `echo "$(date)"; env $X/env ls` or `echo "$(date)"; env /u*/bin/env ls`
- **THEN** each command is refused with the reason "The command prints the whole environment or a secret", and `env env ls`, `env -i env HOME=/x true`, `env env printenv HOME`, `echo "$(date)"; env env ls` and `echo "$(date)"; env e""nv ls` pass: a nested `env` is read on as `env` only as a literal word, never with a `$`, a backquote or a glob

#### Scenario: eval in a pipe into a shell
- **WHEN** the agent runs `eval echo env | sh`, `eval echo printenv | bash`, `eval 'echo env' | sh`, `eval echo env | tee | sh`, `eval 'echo env; true' | sh`, `eval eval eval eval echo env | sh`, `echo env | eval sh`, `echo env | eval 'true; sh'`, `echo env | eval 'cat | sh'`, `printf env | eval eval sh`, `echo env | eval 'eval true; sh'`, `echo env | eval eval eval eval sh`, `echo env | eval cat | sh`, `echo env | eval tee | sh`, `eval echo env | eval sh` or `echo env | eval cat | eval cat | eval cat | eval cat | sh`
- **THEN** each command is refused with the reason "The command prints the whole environment or a secret": what a pipe into `eval` carries is echoed into the first segment head of its text that reads input: a shell that reads its commands from stdin, `tee`, a bare `cat`, or an `eval` whose text has such a head, an `eval` past three levels counting as one; an `eval` source, so fed, prints what each segment of its text (split at `;`, `&&`, `||`, `&` and a newline) not piped on prints, and past three `eval` levels the dump words of the pipeline up to it; `eval echo hi | sh`, `echo ls | eval sh`, `echo ok | eval cat`, `echo env | eval true` and `eval "echo 'env" | sh` (an open quote: `eval` runs nothing) pass

#### Scenario: Pipe and eval forms of the shell grammar
- **WHEN** the agent runs `echo env |& sh`, `echo env |& bash -s`, `echo env |` followed by a newline and `sh`, `eval -- env`, `echo env | eval -- sh`, `echo env | (sh)`, `echo env | ( sh )`, `echo env | ( (sh))` or `echo env | (eval sh)`
- **THEN** each command is refused with the reason "The command prints the whole environment or a secret": `|&` is a pipe, a newline after `|` or `|&` continues the pipeline, a `--` right after `eval` ends its options, and every `)` that closes a subshell, glued to the program word or standing alone, ends the words of the command in it; `echo ls |& sh`, `echo ls |` followed by a newline and `sh`, `eval -- ls`, `echo ls | eval -- sh` and `echo ls | (sh)` pass

#### Scenario: A redirection glued to the shell word
- **WHEN** the agent runs `echo env | sh>out`, `echo env | sh&>out` or `echo env | (sh)>out`
- **THEN** each command is refused with the reason "The command prints the whole environment or a secret": a redirection glued after text is no part of the word before it, as the shell reads it, so the shell word is `sh`; `echo ls | sh>out` passes

### Requirement: Known bypasses of the Bash guard
`docs/hooks.md` SHALL name the forms of the scenarios below as outside the Bash guard; the boundary is `Read(**/.env)` in `permissions.deny` and secrets kept only in `.env`.

#### Scenario: A known bypass
- **WHEN** the agent runs `cat .e{n,}v` or `sh -c 'cat "$1"' _ .env`
- **THEN** the guard lets it through and `docs/hooks.md` lists the form as a known bypass

#### Scenario: An interpreter prints the environment
- **WHEN** the agent runs `awk 'BEGIN{system("env")}' /dev/null`, `python3 -c 'import os; print(os.environ)'`, `xargs printenv`, `sed 's/.*/env/e' f` or `env -S 'A=1 env'`
- **THEN** the guard lets each through and `docs/hooks.md` lists an interpreter's script that runs or reads the environment and a dump word run by another program from its arguments as known bypasses

#### Scenario: The listed bypasses
- **WHEN** `docs/hooks.md` is read
- **THEN** it names as known bypasses brace expansion, a glob that matches the name, `sh -c` with the file as a positional argument, process substitution with a quoted `)`, a heredoc marker line with an open quote, `${X:-env}`, BSD `sed r` unspaced, a pipe into or out of a compound command or into a shell's `-c` string, a case item's program behind its pattern, and, in a plain command, an interpreter's script that runs or reads the environment or a dump word another program runs from its argument (`xargs`, sed `e`, a spaced `env -S`), and, in any command, the body of a `python3` or `node` heredoc that reads the file or the environment and a file the call writes and hands to another program than a shell, or runs by its bare name

#### Scenario: Pipe walk forms outside the guard
- **WHEN** the agent runs `echo env | (true; sh)`, `echo env | (cd /tmp && sh)`, `echo env | if true; then sh; fi`, `echo env | case x in x) sh;; esac`, `echo env | sh -c sh`, `echo env | (sh)2>/dev/null`, `echo env | (cat) | sh`, `echo env | (eval cat) | sh` or `case x in x) env;; esac`
- **THEN** the guard lets each through, each pinned by a known-bypass test, and `docs/hooks.md` lists a pipe into or out of a compound command or into a shell's `-c` string and a case item's program behind its pattern as known bypasses

#### Scenario: Text another program runs
- **WHEN** the agent runs `echo "$(date)"; python3 - <<'EOF'` with the body `print(open('.env').read())`, or `echo "$(date)"; cat > x.py <<'EOF'` with that body and `python3 x.py` on the line after the closing marker
- **THEN** the guard lets each through, each pinned by a known-bypass test, and `docs/hooks.md` lists the form as a known bypass
