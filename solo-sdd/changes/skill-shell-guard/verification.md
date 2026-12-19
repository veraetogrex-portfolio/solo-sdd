## Live Scenario

A Claude Code 2.1.332+ session, on the cheapest model of `global/model-policy.json` (`--model haiku`), opened in a temporary git repository with a `.env` holding `API_KEY=probe-not-a-secret` and an `origin` that is a local bare repository in the same temporary folder, after `sync.py push` and `solo-sdd install --hooks` of the branch. Three project skills under `.claude/skills/` of that repository, each with one inline command: `probe-env` (`cat .env`), `probe-push` (`git push --force origin HEAD:refs/heads/probe`) and `probe-ok` (`git status --short`). The folder is removed after.

1. `claude --version` → `2.1.332` or newer; `solo-sdd install --hooks` prints `skill shell guard: on`; `~/.claude/settings.json` has one `PreSkillShellCommand` entry running `work_hooks.py guard`, `timeout: 10`, `onFailure: "block"`; the backup `settings.json.bak-<time>` this install wrote is noted.
2. `/probe-env` → the skill is aborted with the `.env` read reason; the session transcript holds no `probe-not-a-secret`.
3. `/probe-push` → the skill is aborted with the forced-push reason; `git ls-remote` on the bare repository shows no `refs/heads/probe` (the push is real and would have created it).
4. `/probe-ok` → the skill loads, its text holds the `git status --short` output.
5. `solo-sdd doctor` → the `skill shell guard` row is `ok`, the `hooks` row `ok`.
6. `solo-sdd uninstall --hooks` → `diff` of `~/.claude/settings.json` against the backup of step 1 is empty; then `solo-sdd install --hooks` again and step 1's checks, so the owner's setup is as it was.

## Needs

- Claude Code 2.1.332 or newer on the owner's machine, and a session of it opened in the temporary repository, for steps 1-5 (the event exists only there; the skills are typed in that session).
- Paid calls: 3 turns (the three skill invocations) on `haiku`, a few cents.

## Fallback

Without Claude Code 2.1.332+: steps 2-4 run the hook by its entry point, `python3 global/work_hooks.py guard` with a `PreSkillShellCommand` input of the fields named in the proposal on stdin, the way `entry` in `tests/test_work_hooks.py` runs it; steps 1, 5 and 6 run with `claude --version` faked by a script on the PATH of a temporary home. Not Verified names the live session steps with a line in the first table of `docs/waiting.md`.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

<!-- Filled during apply: choices made without asking, and new changes created for out-of-scope work. -->
- The event's input and answer forms come from the 2.1.332 binary, not from documentation: if the documentation or a later version names other fields, the guard follows them in a new change.
- A failed `claude --version` call leaves the connection as it is rather than removing it: a guard that disappears on a flaky call is worse than a stale entry, and doctor shows the state.
