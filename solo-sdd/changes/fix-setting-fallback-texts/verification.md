## Live Scenario

1. `/usr/bin/python3 tests/test_skill_commands.py` passes. Its count test runs the shipped count command of `spec-plan`, `report` and `work-status` with the real `solo-sdd` command on temporary git projects: a set prefix, no tree, no command, a broken settings file.
2. The shipped count command of `report`, run by hand in a temporary git project with a broken `solo-sdd/config` and the commit `light: old`: stdout is empty, stderr has `commit.light-prefix not read: solo-sdd/config:1:`, the exit code is not 0.
3. An agent session follows the shipped `ui-check` step 3 in a project whose `solo-sdd/config` does not parse: it stops the step and quotes the error of `solo-sdd config get ui.widths`.

## Needs

- One model session on `haiku` (`agents.test-model`) for step 3, about 20,000 tokens (an estimate, not measured): the owner has not approved it for this dispatch.

## Fallback

Step 1 checks the shipped wording of every place; the error an agent would quote is read from the real `solo-sdd config get ui.widths` on a broken file. Step 3 stays in Not Verified.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- analyze: the behaviour sat in a scenario of Project rules in config → one ADDED requirement in `settings` for every place, one for the shell count, and the unwritten value in `project-init` Working copy values in the settings; Interface settings and Test command under dispatcher stay unmodified, as the new requirement names their keys.
- analyze: the outcome after "failed" was not decided → the step stops and the report quotes the command's error; a `config set` that fails leaves the value named in the report. Rejected: going on with the default and a warning, since a check at the wrong widths reads as passed.
- analyze: the shell form of the same cause → in scope; the command tells "no tree" by the CLI's own answer `no solo-sdd/ tree` (the tree is searched upwards, so a folder test would miss it from a subfolder) and "no command" by exit code 127.
- analyze: what `spec-plan` does after a failed light commit count → it stops and creates no change; rejected: planning on, since an item a light commit closed would get a second change. The older `git log --grep='^light:'` form stays only for a prefix read as `light:`.
- analyze: the full text of the lesson contradicted its line → `LESSONS.md` moved from Out of Scope into the change.
- analyze: the deployed copies in agent folders change at `sync.py push`, which the dispatcher runs after merge → not a step here.
