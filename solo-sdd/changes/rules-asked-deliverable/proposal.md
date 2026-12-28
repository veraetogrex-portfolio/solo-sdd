## Why

The weekly review of 2026-12-28 (Codex and Claude Code sessions of 2026-12-21 to 2026-12-27) found three repeated owner corrections that no rule of `global/AGENTS.md` covers:

- Side work instead of the deliverable, 4 cases: 2026-12-26 (`ref`): "what was your main task at the very start?"; 2026-12-24 (Codex): "so what is your task? open Claude correctly"; 2026-12-23 (`mylnitsa`): "and what are you doing?"; 2026-12-21 (Codex): "add everything to the Monster at once and close the extra Claudes after yourself". The week before had 4 more (review of 2026-12-21). Section 2 has no rule on doing the asked result first.
- Secrets pasted into the chat: on 2026-12-21 the owner pasted at least six API keys and a token into a Codex chat; the agent saved them into a local `.env` and did not say that they also stay in the session log. Section 8 only forbids asking for secrets in chat.
- A limit repeated instead of a route: on 2026-12-21 (Codex, 15:26-15:37) about 15 replies in a row said "I cannot remove the HTTPS check"; the route that worked (the owner's VPN tunnel to the server) was looked for only 11 minutes later.

## What Changes

- Section 2 of `global/AGENTS.md`: the deliverable the owner asked for is done first and only it; a check, lookup or side task that does not change it is skipped or offered in one line after it; windows, apps and processes opened for a check are closed before the reply.
- Section 2: a limit that stops the asked step is said once together with the nearest route already checked; a repeated push gets that route again in one line.
- Section 8: a secret the owner pastes into the chat is never repeated or printed, goes only into `.env` or the Keychain, and the reply says once that it also stays in the session log and should be rotated.
- A stand `tests/stands/owner-requests.py` grading answers of a subagent given the laid-out rules.

## Capabilities

### New Capabilities

- `owner-requests`: how an agent keeps to the asked result, handles a pasted secret and states a limit.

### Modified Capabilities

## Impact

- `global/AGENTS.md`
- `tests/stands/owner-requests.py`
- `tests/stands/owner-requests/`
- `tests/stands/owner-requests/test_grade.py`
- `solo-sdd/specs/owner-requests/spec.md`

## Out of Scope

- The worktree and process guard refusals of the same review: changes `fix-worktree-rule-forms` and `fix-launchctl-state-read`.
- Progress lines during long work: the owner's "status?" questions fell from 9 to 2 in a week, no rule is added.
- Rotating the keys pasted on 2026-12-21: the owner's own step.

## Depends On

none

## Source

The owner on 2026-12-28, after the weekly review proposed rules on doing the asked deliverable first, on keys pasted into the chat and on stating a limit once (translated from Russian): "so write the changes, or write the order of actions"
