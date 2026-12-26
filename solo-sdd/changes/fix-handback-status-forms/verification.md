## Live Scenario

1. `/usr/bin/python3 tests/stands/handback-forms.py` lays the repository out with `sync.py push` into a temporary home, gives the laid-out `work_hooks.py` the handback event of each scenario on stdin in a temporary repository, and prints a line per check and `<n> of <n> checks passed`.

## Needs

none

## Fallback

none needed.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- analyze: the live scenario ran the repository copy of the hook -> the stand lays it out into a temporary home with `sync.py push` and runs that copy; the owner's folders are not touched - the project rule "the live scenario runs after the layout".
- analyze: a value without an arrow could name a failed exit -> a non-zero exit is refused after the first arrow, and without an arrow anywhere in the value.
- analyze: the exit code rule is an invariant with example rows only -> a Hypothesis test over every form.
- analyze: a new requirement for the archive name would stand outside the list in Archived status evidence -> the rule goes into Archived status archive evidence, the ADDED requirement is dropped.
- analyze: `=`, a tab and upper case were asserted by tests and named nowhere -> `=` stands next to `:` in the definition of an exit, for a zero too, and the scenario Other spellings of a failure names all three.
- analyze: is the date of the archive name a calendar date -> only its digits and hyphens are checked - the folder has to exist and `solo-sdd archive` writes the date.
