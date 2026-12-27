# Verification

## Live Scenario

1. `/usr/bin/python3 tests/stands/settings-gitignore.py` from the repository root: exit code 0, an `ok` line each for the scenarios "A named class", "Many brackets" and "A class that never ends", the last line `settings-gitignore: 8 of 8 checks passed`.

## Needs

none

## Fallback

not needed: nothing outside the repository is used

## Result

<!-- Filled during apply. -->

## Not Verified

<!-- Filled during apply. -->

## Decisions Without Owner

- analyze: an unclosed `[` had no case that fails on the current code → `*[` added to the scenario and the table — git hides nothing by it, the current check refuses it.
- analyze: two messages allowed for `[\]A]GENTS.md` → the existing refusal of `\` in a path — an item with `\` never reaches `.gitignore`, so the class reader reads no escapes.
- analyze: `[A-[:x:]GENTS.md`, where the `[` ends a range, would pass by the words of the requirement → the range named in the requirement, the scenario and the generator — git closes the class at the next `]`.
- analyze: `docs/settings.md` in Impact without a task → named in task 1.2.
