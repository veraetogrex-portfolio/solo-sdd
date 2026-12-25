## Live Scenario

1. `/usr/bin/python3 tests/stands/guard-text-not-plain.py`: the real hook by its entry point (`work_hooks.py guard`, a PreToolUse JSON on stdin) in a temporary home. On the pinned base commit 38f61c4 it refuses the heredoc and search commands of the scenarios Text written by a heredoc and A quoted search pattern; on this tree it passes them and refuses every command of A read beside the text, Text a command may run and A heredoc the guard cannot read. The last line is `guard-text-not-plain: <n> of <n> checks passed`.
2. After the layout on this computer, a Claude Code session runs `echo "$(date)"; cat > /tmp/guard-note.md <<'EOF'` with the body `Keep keys in .env`: the call passes; `echo "$(date)"; cat .env` in an empty temporary folder is refused.

## Needs

- Step 2: the owner's `python3 sync.py push` after the merge. No paid call: the owner's own session runs it.

## Fallback

Step 2: step 1, which gives the hook the input Claude Code sends; the session check goes to Not Verified.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- analyze: the three outside reports (30 findings, many repeated) went straight to the author without the judge subagent → every CRITICAL and HIGH was taken as kept and fixed in the artifacts, except the three below.
- analyze: a heredoc body for `python3` or `node` that opens `.env` or runs `cat .env` → passes: it passes in a plain command today, the readers list is a requirement of its own, and 134 of the logged false refusals are such bodies; `docs/hooks.md` names the limit.
- analyze: the length of two MODIFIED requirements counted with their header → `solo-sdd validate` counts the text and accepts both.
- analyze: the property test does not assert that a harmless script passes → rows do; which scripts are harmless is what the guard decides, so a drawn oracle would repeat it.
- analyze: the repeat run gave 3 CRITICAL and 1 HIGH, all contradictions of wording → fixed in the deltas: the known limits are a MODIFIED Known bypasses of the Bash guard, the programs that make text count are named.
- A written file that `python3`, `make` or another program runs in the same call → a known limit, not refused: writing a script and running it is the most frequent false refusal, and `python3 x.py` of a file written earlier passes anyway.
- review: the first round found 7 Important, six of them ways to run a written text the guard did not list → the rule is turned round: a run word anywhere outside the text counts it, wherever it stands; 15 more of the logged false refusals stay for it.
- review: the second round found 3 Important (`. --`, a program path behind `env -u X`, a run word inside the pattern itself) → fixed; a program that runs its argument and is on no list stays the known limit "handed to another program than a shell".
- review: the third round found 1 Important (a written file named like a wrapper, `./timeout`) → fixed: only a program of a system folder is taken by its name.
- review: the fourth round found 1 Important, brought by that fix (`./bin/x` read as a system program) → the system folder is matched from the start of the path.
- review: a program run by its bare name through a changed `PATH` or `hash -p`, and a written list of files another program reads (`cat $(cat l)`) → known limits, named in `docs/hooks.md`; `jq` with a program from the body joins `python3` and `node` there.
- The plan and the implementation go in one PR: one change made in one session, no other change waits for its plan.
- An unquoted marker stays counted: the shell expands its body.
