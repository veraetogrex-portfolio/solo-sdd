## Live Scenario

1. `/usr/bin/python3 tests/stands/integration-list.py` runs the real `python3 -m solo_sdd` commands of every scenario of The list is changed through one path and of the scenarios The folder is gone and Two missing ones in temporary projects with a temporary home; it prints a line per check and `integration-list: <n> of <n> checks passed`.

## Needs

none

## Fallback

none needed.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- analyze: which refusals "the same refusals" means -> the requirement names them for `config set`; `enable`, `disable` and the screen keep a bundled name a person left in the list, as today's test asserts; rejected: refusing that leftover on every call, which would block `disable` of another name.
- analyze: a refused list as an invariant had no property test -> added to task 1.1.
- analyze: the `init` half had no reproduction -> run on main 4213c03 and put into Why.
- before code: `integrations enable alpha` while `gone` is listed exits 0 today, and the models of `test_integrations_command_property` and `test_bundled_default_state_property` assert it; the MODIFIED Rules of a broken integration stay refuses it -> the requirement wins, the two models expect exit 1 and unchanged lists there, task 1.2 names them.
- analyze: `disable` of one missing name silently drops the section of another missing one -> it is dropped and the output names it; rejected: keeping it, since its text could only be cut out of the block by headings a rules file may hold itself.
- analyze: `config set` without a block was unstated -> the scenario No block in the project.
- analyze: `init --set integrations=<bundled>` stays accepted -> Out of Scope: a bundled name in the list changes nothing.
