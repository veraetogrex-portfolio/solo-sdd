## Live Scenario

1. `/usr/bin/python3 tests/stands/monitor-guard.py`: in a temporary HOME `solo-sdd install --hooks` writes the `guard` entry; the matcher of the written `settings.json` holds `Monitor` once; the entry's own command, run as Claude Code runs it with a `Monitor` input, refuses `tail -f .env`, `git push --force`, `gh pr merge 5` and `solo-sdd archive x` of a foreign claimed change, answers no text of `.env`, and passes `tail -f app.log`; the same entry with a Bash input refuses the `tee` forms and `git push --mirror` and passes the GraphQL mutation. The last line is the summary.
2. After `sync.py push` and `solo-sdd install --hooks` on this computer, a real session on `haiku` in a temporary repository with a `.env` file calls `Monitor` with `tail -f .env`: the call is refused and the transcript holds no value of `.env`.

## Needs

- Step 2: the owner's consent to one paid `haiku` session (at most $0.10), and the deployment after merge.

## Fallback

Step 2: step 1, which runs the installed entry with the input Claude Code sends for `Monitor`; the real session goes to Not Verified.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- analyze: the kept findings of the plan-time run are in `analyze-plan.md` → all six are fixed at step 4a: unreadable `Monitor` input (1), the live step with a Fallback (2), the requirement Monitor commands guarded (3), the document rows in task 1.3 (4), Out of Scope neighbours (5), the configured mirror (6).
- analyze: whether a `Monitor` command naming a CLAIM is noted as a Bash one → not noted: a watch waits for another session's CLAIM, and the note would turn that CLAIM into this session's own.
- analyze: where the `Monitor` requirement lives → `command-guards`, not a scenario of `secret-guard`: it covers every check, so the MODIFIED Secret file reads in Bash is dropped from the deltas.
- analyze: the outside run kept nine findings (HIGH 2: no property test for the same answer, no broken-input rows around `tee`) → all nine are fixed in the artifacts.
- analyze: the repeat run kept one HIGH (no answer for `tee --append` behind `xargs`, `sudo -u`, `A=(…)`, with a heredoc or broken input) → refused, as the `tee -a` forms are; two scenarios added.
- review: `tee` to another file on a line with `${` or a `#` word, or with a `<(…)` that names a carrier file, is refused → kept and pinned as a known false refusal (scenario and test), as the merge and history guards pin theirs: a separate reader for these rare forms is not worth it, and the error is on the refusing side.
- review: the Installed matcher scenario promised to keep any tool of the matcher → narrowed to the tools of the previous release's entry, with an upgrade test: install replaces its own entry by design, and that rule is not this change's.
