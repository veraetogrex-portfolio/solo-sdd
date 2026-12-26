
…
## Writing rules

`solo-sdd new <name>` lays out `proposal.md`, `verification.md` and `tasks.md` from templates and prints the path of the delta template; a delta goes into `specs/<capability>/spec.md` by that template. HTML comments in them are hints and never count as content. `solo-sdd validate` accepts a change by these rules:

- `proposal.md`: the sections `## Why`, `## What Changes`, `## Capabilities` (with `### New Capabilities` and `### Modified Capabilities`), `## Impact`, `## Out of Scope`, `## Depends On`, `## Source`; every one except `Capabilities` holds text. Language: English unless `solo-sdd/project.md` names another.
- Deltas: one `specs/<capability>/spec.md` per capability named in `Capabilities`. A capability without a main spec (`solo-sdd/specs/<capability>/spec.md`) starts its delta with `## Purpose` of at least 50 characters; an existing one has no `## Purpose`. `## MODIFIED Requirements` copies the whole block of the main spec under the same requirement name, with every scenario it had, and then changes it; `## REMOVED Requirements` holds one `### Requirement: <name>` per removed name; `## RENAMED Requirements` a `- FROM: ### Requirement: <old>` line and then a `- TO: ### Requirement: <new>` line.
- A change without deltas (documents only) has no `specs/` and writes a bare line `Specs: none` (not a list item) under `## Capabilities`.
- Every requirement under `## ADDED` or `## MODIFIED Requirements` has at least one `#### Scenario:` with a `- **WHEN** …` (or `GIVEN`) and a `- **THEN** …` step.
- `verification.md`: `## Live Scenario` (steps on real input, each with the command or action and the expected output, up to what the user sees), `## Needs` (access, keys, paid calls with count and cost, or `none`), `## Fallback` (how each need is replaced) hold text; `## Result`, `## Not Verified` and `## Decisions Without Owner` keep their placeholders until `/spec-next`.
- `tasks.md`: at most 10 tasks `- [ ]`, each with the test or command that proves it and doable by the agent alone; anything waiting for a person, access or a paid approval goes into `Needs`, not into a task. A requirement that states an invariant ("never", "always", "at most one", order kept), a round trip or idempotence gets a property-based test task (Hypothesis for Python, fast-check for TypeScript) named after the requirement; the task proves the test fails on a code mutation and its generator reaches the boundary states.
- The last group of `tasks.md` is `## <n>. Acceptance` with exactly two tasks: run the Live Scenario (or its Fallback) and record `Result`, `Not Verified` and `Decisions Without Owner`; then `solo-sdd validate <id>` and `solo-sdd archive <id> --yes`.

## Bug fix
…
