## Live Scenario

1. `python3 tests/test_skill_commands.py` passes, its new tests included: the plan line step, the listing, the skill's own grep command on a line with `'`, the next-up escape.
2. `python3 tests/stands/plan-input.py selftest` prints `<n> of <n> checks passed`.
3. A subagent follows the edited `skills/plan-input/SKILL.md` on the stand `tests/stands/plan-input.py` (`prepare`, one run, `--grade`): the grade has `plan line: yes`, `not checked: yes`, `not decided: yes` and `report counts: yes`.
4. A subagent follows the edited `skills/next-up/SKILL.md` in a project whose open issue is titled `a | b`: the queue row reads `a \| b` and has five cells.
5. After the merge and `python3 sync.py push`, `python3 sync.py status` shows no `outdated`, `missing`, `first` or `drift` line for `plan-input`.

## Needs

- The owner's consent to the paid model runs of steps 3 and 4: one subagent run each, 2 in all, on the session's subscription; not given for this dispatch.
- The merge and the layout for step 5: done by the dispatcher.

## Fallback

Steps 3 and 4: steps 1 and 2 plus the reviewer's reading of both skill texts. Step 5: `python3 -m solo_sdd validate --all` and the suite before the merge. The change is archived with steps 3-5 under Not Verified.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- analyze (plan run, HIGH 1, live step on the edited skill) → steps 3-5 of the Live Scenario with Needs and a Fallback: paid runs have no consent in this dispatch.
- analyze (plan run, MEDIUM 2-5, LOW 6) → fixed: the escape is one added requirement `Table cells escaped` for every table; the quoted-line scenario moved out of `Items checked against the repository` into the added requirement `Quoted lines searched whole` (`Failed check named` is near the 500 char limit and stays as it is); the line file is temporary, outside the target; Out of Scope names the neighbouring changes; the counts of `docs/layout.md` are in task 1.2.
- analyze (own run, HIGH J1: no check of the plan line without a `Not decided` item and of the counts) → named in task 1.1 and Live Scenario step 3.
- analyze (own run, HIGH J3: a multi-line or empty quote passes a pattern file search) → every non-empty line is searched on its own, a quote with none counts as no quote; `grep -x` rejected: it would refuse a quote of part of a line.
- analyze (own run, MEDIUM J2, J4-J8) → fixed: the failed grep, the temporary file's life, a path outside the target, the five-cell template row, the plan line in step 10 and not in the per-section step 6.
- analyze (repeat run, HIGH R1-R3, MEDIUM R4-R5, LOW R6) → fixed: a deployed copy is replaced by its source before the path check; the path check stands before every `git` call; paths go quoted in steps 4 and 5; an already escaped pipe stays.
