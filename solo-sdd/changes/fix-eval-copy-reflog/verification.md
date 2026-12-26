## Live Scenario

1. `/usr/bin/python3 tests/stands/eval-copy-history.py` runs `setup` of the real `global/sdd_eval.py` on a temporary project, without starting a model, and runs the git commands of the three scenarios in it; it prints a line per check and `eval-copy-history: <n> of <n> checks passed`.

## Needs

none

## Fallback

none needed.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- analyze: the objects scenario read only commits → every object type, against `git rev-list --objects <base>` — later trees and blobs are the finished work itself.
- analyze: the reflog scenario said "the oracle commit or a later one" → every printed hash is in the base history — a side-branch commit merged by the oracle is neither.
- analyze: `max_examples=15` by hand → `marks.examples(15)` — requirement Example budgets of `test-cost`.
- analyze: tasks 1.2 and 1.3 and the Live Scenario name their proofs, the stand is in Impact, copies made earlier are named in Out of Scope.
- analyze: a fetch from a shallow project refuses its boundary silently → the fetch takes the boundary over (`--update-shallow`), and shallow projects and both object formats are shapes of the property test — the old clone worked on them.
