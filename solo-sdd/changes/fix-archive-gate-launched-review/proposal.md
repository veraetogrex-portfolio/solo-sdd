# Proposal

## Why

Reproduced on 38d53aac (2026-12-27) with the transcript lines of a real session. In a main session the `Agent` tool runs in the background: its tool result comes at once, `Async agent launched successfully`, with `toolUseResult.isAsync: true` and `status: async_launched`, and is not an error. `guard` takes it for the review's result, so `solo-sdd archive` passes while the reviewer still works. All 243 launches of one session of 2026-12-26 have that shape. Expected: Review before archive waits for the review's end.

The cause: `global/work_hooks.py:1381` counts every tool result without `is_error`; `transcript_events` (`:3340`) gives no sign of a launch and skips the notice of the end, a `<task-notification>` with the `<tool-use-id>` of the call and `<status>completed</status>`, which the host writes in a `user` line with `origin.kind` `task-notification` or an `attachment` of type `queued_command` with `commandMode` `task-notification` (counted over the same session: every one of its 212 agents has such a line; a `queue-operation` line names no writer, a typed message has the same shape).

## What Changes

- A `Review:` agent launched in the background counts for the archive only once its completed notice is in the transcript.

## Capabilities

### New Capabilities

### Modified Capabilities
- `work-hooks-subagents`: ADDED A review launched in the background; MODIFIED Review before archive.

## Impact

`global/work_hooks.py`, `global/sdd_eval.py`, `tests/test_work_hooks.py`, `tests/stands/archive-gates.py`, `docs/hooks.md`, `skills/spec-next/acceptance.md`

## Out of Scope

- Whether the review found nothing: the gate never read the findings.
- The other roles.
- The speed of the heredoc reader: fix-heredoc-marker-time.
- The other leftovers of this plan: fix-owner-gate-config-link, fix-transfer-merged-settings, fix-land-pull-and-title, fix-init-late-refusals, fix-ignore-class-names, fix-planner-closed-on-remote, fix-step-file-references.

## Depends On

none

## Source

The user on 2026-12-27, asked whether to release 0.4.2, chose the button "leftovers first" (translated from Russian). The leftover as the report listed it (translated): "the archive gate opens on 'Async agent launched', before the review ends"
