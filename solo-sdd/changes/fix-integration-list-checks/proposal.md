# Proposal

## Why

`solo-sdd config set integrations` writes a list no check has read.

Reproduced on main 9240856 (2026-12-26): `solo-sdd config set integrations nope,antislop` in a project without an integration `nope` prints `integrations: nope, antislop`, exits 0 and writes the line; the settings screen and `solo-sdd integrations enable` go through the rules of the capability `integrations` (Explicit enablement, Broken description refused). `config unset integrations` skips them too, and neither renews the rules section in `AGENTS.md`.

Reproduced on main 4213c03 (2026-12-26): `own` with a `rules.md` is enabled, its folder is moved away, `solo-sdd init --yes` prints `updated the solo-sdd rules block in AGENTS.md`, exits 0, and the section `## Integration: own` is gone, although Rules of a broken integration stay (capability `integration-rules`) keeps the section of a broken one.

The cause: `solo_sdd/settings.py:797-814` (`run`) and `solo_sdd/integrations.py:273-274` (`rules_sections`): `config set` and `config unset` know rules only for the branch prefixes and `git.ignore`; a missing folder is read as "not enabled" instead of "broken".

## What Changes

- `config set integrations` and `config unset integrations` go through the same function as the settings screen: the same refusals, the same renewed rules section, the same lines.
- `init` with an enabled integration in no source writes nothing, prints the error `integrations list` prints and exits 1, as for a broken one.

## Capabilities

### New Capabilities

### Modified Capabilities
- `integrations`: ADDED The list is changed through one path.
- `integration-rules`: MODIFIED Rules of a broken integration stay, Integration rules in the project block.
- `settings`: MODIFIED Config command.

## Impact

- `solo_sdd/settings.py`
- `solo_sdd/integrations.py`
- `solo_sdd/init.py`
- `tests/test_integrations.py`
- `tests/test_integration_rules.py`
- `tests/stands/integration-contract.py`
- `tests/stands/integration-list.py`

## Out of Scope

- The reuse of check results (`fix-integration-record-reuse`).
- Repairing one of two broken integrations before the other can be disabled: the rule of `fix-integration-descriptions`.
- `init --set integrations=<bundled name>`: `init` writes a whole config, not the list, and a bundled name there changes nothing.

## Depends On

none

## Source

The owner, 2026-12-26 (translated from Russian): "Yes, take it", about the batch of the P2 and P3 findings of the audit of 2026-12-25 and the findings of the runs of 2026-12-25 and 2026-12-26. The finding: P2 "config set/unset integrations skips rules"; the run of 2026-12-25: an enabled integration with a gone folder loses its section in `init`.
