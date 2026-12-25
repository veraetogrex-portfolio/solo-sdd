# Proposal

## Why

Found by the audit of 2026-12-25 at 430a8ad, confirmed in the code. The guard refuses `sed -i` that puts the variable of the model rules bypass into `~/.zshrc` when the script is `s/x/…/`, and passes the same edit when the script holds `|`, `;`, `&` or a newline, and a redirection into a quoted path with a space. Expected: a refusal, as the requirement names `sed -i` and the redirections without exceptions. Cause: `global/work_hooks.py:1911` and `global/work_hooks.py:1912` find these writes by regular expressions that stop at such a character also inside quotes, while `tee` goes through the word reader (`command_runs`). Security, low: an accident guard, the owner's settings are the boundary.

## What Changes

- `sed -i` and redirections into a carrier file are read by the shell's words, as `tee` is.

## Capabilities

### New Capabilities

### Modified Capabilities
- `model-guard`: Agent cannot enable override

## Impact

`global/work_hooks.py`, `tests/test_work_hooks.py`, `tests/stands/override-write-forms.py`, `docs/hooks.md`

## Out of Scope

- Other ways to write a file: an interpreter, `cp`, `dd`, a relative path after `cd`; a name put together by quoting or a substitution, a file written elsewhere and copied: `docs/hooks.md` names them as outside the guard.
- The other findings of the same audit: the neighbouring changes of this plan take the P1 ones, the P2 and P3 ones wait for a next batch.

## Depends On

none

## Source

"Yes, all 21" (2026-12-25, translated from Russian), answering the agent's question "Shall we fix the important findings of the audit?" about the 21 P1 findings of the audit of 2026-12-25 at commit 430a8ad
