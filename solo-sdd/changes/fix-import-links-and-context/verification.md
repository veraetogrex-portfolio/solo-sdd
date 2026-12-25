## Live Scenario

1. In a temporary repository with an `openspec/` tree: a linked `spec.md` gives exit 1 naming it and no `solo-sdd/`; with a real file in its place `import openspec --write` creates the tree and `solo-sdd validate --all` gives `0 errors`.
2. The same tree with `context` as a double-quoted value over two lines: `solo-sdd/project.md` holds both lines. The stand `tests/stands/openspec-import.py` holds both steps and prints every check passed.

## Needs

none

## Fallback

none

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

<!-- Filled during apply: choices made without asking, and new changes created for out-of-scope work. -->
