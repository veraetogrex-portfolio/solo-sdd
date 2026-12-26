## Live Scenario

1. `/usr/bin/python3 tests/stands/open-fence.py` runs the real `python3 -m solo_sdd validate`, `archive` and `import openspec` in temporary projects through the scenarios, prints a line per check and `<n> of <n> checks passed`.
2. `python3 -m solo_sdd validate --all` in this repository prints `0 errors`: no spec here has such a fence.

## Needs

none

## Fallback

none needed.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- analyze: a change folder with `CLAIM` or `WAITING` and no Markdown file → left out with its marks — a mark of a change without text holds nothing; rejected: keeping the marks alone. The rule of Import project files covers the imported changes.
- analyze: does `archive` refuse for a fence in the main spec the delta updates → yes, and `validate <id>` reports it — without it the merge drops the fence silently; the cost is that the main spec is closed by hand first.
- analyze: the universal "every Markdown artifact" → a Hypothesis test in task 1.1.
- analyze: `Source` holds the owner's quote and then the finding it covers → left, the form of the other open changes.
- analyze: a line that starts with a one-line span of three backticks → stays an opening fence for the reader — today it hides the rest of the file silently, now the error names its line; a change of the reader's grammar is out of scope.
- analyze: `validate --all` with open changes that update a main spec with such a fence → the line is printed once.
- The start line of an open fence comes from the scan of `fence_mask` itself, in the block `global/sdd_dispatch.py` holds a copy of: one reader, no second scan.
