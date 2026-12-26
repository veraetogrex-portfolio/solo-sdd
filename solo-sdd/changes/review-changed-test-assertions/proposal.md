# Proposal

## Why

The rule that an existing test changes only by a requirement is held by the planner and the author, but the independent reviewer of step 7a is not told to check it, so a rewritten assertion passes acceptance as a green test.

- Superpowers measured this failure on 2026-12-21 (commit 5575428 on branch `fixed-request-work`, obra/superpowers): on one-shot unattended repairs, stock Superpowers solved 57% of 42 issues against 64% for plain Codex, and "Agents rewrote existing tests to match their change". Its new skill `implementing-a-fixed-spec` adds a closing check: every removed or changed line of a pre-existing test file in `git diff <base> --diff-filter=MDR` is backed by the words of the spec, or the original line is put back. Three versions of that wording averaged 10.6 passes per draw on 25 hard issues against 7.6 for stock (the commit message; not released, not on `main` or `dev` on 2026-12-26).
- solo-sdd holds the same rule in three places: `solo-sdd/specs/test-growth/spec.md` Requirement Tests change only by a requirement ("`spec-plan` SHALL hold this rule for tasks, `spec-next` step 5 for the code it writes and `global/AGENTS.md` for all work"), `skills/spec-plan/SKILL.md:52` and `skills/spec-next/SKILL.md:26`. All three bind the author.
- The reviewer's task in `skills/spec-next/acceptance.md` (step 7a, the `- Task:` item) asks for requirement verdicts, edits no requirement requires, shape tests and repeated scenarios; it does not name changed or deleted assertions of tests that existed at the base. `grep -n assertion skills/spec-next/acceptance.md` finds nothing (main 27b0c8b, 2026-12-26). An author who edits a test to green breaks the rule and is graded by no one but itself.

## What Changes

- The `Review:` task of step 7a also lists every assertion of a test that existed at the base and that the diff changes or deletes, a deleted or renamed test file and an assertion that stays but no longer runs included. Such an assertion is an `Important` finding unless a delta spec of the change MODIFIES or REMOVES the requirement it checks; an edit of a test's setup, cost or layout that keeps every assertion running on the same input gives no finding.
- `ALGORITHM.md` step 7 names the check next to "edits the spec does not require".

## Capabilities

### New Capabilities

### Modified Capabilities
- `spec-next`: ADDED requirement Review of changed test assertions.

## Impact

- `skills/spec-next/acceptance.md`
- `ALGORITHM.md`
- `tests/test_skill_commands.py`

## Out of Scope

- A script that finds the changed assertions mechanically (`git diff --diff-filter=MDR` filtered to test files): which files are tests depends on the project; the reviewer already gets the whole diff from the base. A change of its own if review runs show the reviewer misses them.
- The rest of `implementing-a-fixed-spec` (literal named checks, the owning function, no design documents when nobody answers): solo-sdd already runs unattended under the dispatcher by `spec-next`; a check of those parts is a hypothesis in the weekly review of 2026-12-26, not this change.
- `solo-sdd/specs/test-growth/spec.md`: its requirement keeps naming the author's places; the reviewer's check lives in `spec-next`, where the review requirements are.

## Depends On

none

## Source

The owner, in the weekly competitor review task (translated from Russian): "Whatever is better than what we have now, add it to the changes, or what you consider better in terms of functionality." The finding: Superpowers commit 5575428 (2026-12-21, branch `fixed-request-work`), checked against `skills/spec-next/acceptance.md`, `skills/spec-next/SKILL.md:26`, `skills/spec-plan/SKILL.md:52` and `solo-sdd/specs/test-growth/spec.md` on main 27b0c8b, 2026-12-26.
