# Proposal

## Why

A secret reaches a log not only by a print but through an error text: a library error that quotes its input, a validation message that echoes the value, the text of an external call's failure holding a URL with a token. Three of the owner's projects wrote this as a lesson (scan of every `AGENTS.md` under `~/Code`, 2026-12-18): the paid club bot ("entered values do not go into error texts: the database engine with `hide_parameters=True`, settings with `hide_input_in_errors=True`, own checks name the field and the rule without the value"), apify-store-mcp ("a secret is validated before it reaches a library call whose errors quote their input") and mylnitsa ("the text of an exception or an external call's answer is logged only as the error type or by a whitelist of fields").

`global/AGENTS.md` section 8 says keys, certificates and personal data do not go into git or logs, and names no path through an error text. `spec-analyze` pass 4a (Trust boundary, requirement Trust boundary check in spec-analyze of `security-pass`) asks who may act and what is refused for a change that adds secrets, and never where an error carrying the secret ends up.

## What Changes

- Section 8 of `global/AGENTS.md`: no error text or log line the code writes holds a secret; an own check names the field and the rule, never the value, and the error of a call that received the value is logged only by its type or by a whitelist of its fields, never by its whole text or its traceback.
- `spec-analyze` pass 4a: a change that adds a secret and whose spec does not say what its error texts and logs carry, or lets them carry the value, is HIGH, with the fix "a requirement that error texts and logs name the field, not the value, and a scenario with a broken value".
- The stand `tests/stands/secret-error-text/` with its grader `tests/stands/secret-error-text.py`, and rows in `tests/test_skill_commands.py` for both texts.

## Capabilities

### New Capabilities
- `secret-error-text`: the global rules keep secrets out of error texts and the logs they reach.

### Modified Capabilities
- `security-pass`: requirement Trust boundary check in spec-analyze gains the error-text question and the scenario A token in an error text.

## Impact

- `global/AGENTS.md`
- `skills/spec-analyze/SKILL.md`
- `tests/test_skill_commands.py`
- `tests/stands/secret-error-text/`
- `tests/stands/secret-error-text.py`

## Out of Scope

- The one-place duty check: `shared-duty-check`.
- Owner commands in zsh: `owner-shell-zsh`.
- The `guard` hook and its secret checks (`secret-guard`): they stop the agent printing a secret, not a product logging one.
- Personal values in error texts: section 8 already keeps personal data out of logs; the stand and pass 4a cover secrets only, and a later change can extend them.
- The security pass of `spec-audit` over code: the pinned method already covers secret exposure in its references.

## Depends On

none

## Source

The owner, 2026-12-19, answering "Turn the three remaining proposals into changes through /spec-plan?" (translated from Russian): "Yes, do it".
