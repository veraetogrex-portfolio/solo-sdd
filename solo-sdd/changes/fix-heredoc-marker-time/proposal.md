# Proposal

## Why

Measured on 38d53aac (2026-12-27, `strip_heredocs`, CPU time): one `cat` with 400, 800 and 1600 heredoc markers on its line takes 0.045 s, 0.155 s and 0.62 s: twice the markers, four times the time. At 23 KB it is under a second, at ten times that a minute, and the host ends the hook after 10 s; a `guard` that ends so refuses the call.

The cause: `global/work_hooks.py:1544` runs `quote_end` from the start of the line for every marker, `:1549-1552` walks the starts of all parts for each, and `runs_text` the rest of the pipeline (2,000 parts `cat <<'A' |` take 2.4 s).

## What Changes

- The heredoc reader walks a line once, whatever the number of markers; what it cuts stays the same.

## Capabilities

### New Capabilities

### Modified Capabilities
- `command-guards`: ADDED Time of many heredoc markers.

## Impact

`global/work_hooks.py`, `global/process-guard.py`, `tests/test_work_hooks.py`, `tests/test_process_guard.py`, `tests/stands/command-guards.py`

## Out of Scope

- The other readers of the shell block and `scripts` in command strings.
- What counts as a heredoc: no decision changes.
- The other leftovers of this plan: fix-owner-gate-config-link, fix-transfer-merged-settings, fix-land-pull-and-title, fix-init-late-refusals, fix-ignore-class-names, fix-archive-gate-launched-review, fix-planner-closed-on-remote, fix-step-file-references.

## Depends On

none

## Source

The user on 2026-12-27, asked whether to release 0.4.2, chose the button "leftovers first" (translated from Russian). The leftover as the report listed it (translated): "the guard takes quadratic time on heredoc markers"
