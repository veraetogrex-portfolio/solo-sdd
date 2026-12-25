## Live Scenario

1. In a temporary repository with an `openspec/` tree: a linked `spec.md` gives exit 1 naming it and no `solo-sdd/`; with a real file in its place `import openspec --write` creates the tree and `solo-sdd validate --all` gives `0 errors`.
2. The same tree with `context` as a double-quoted value over two lines, with a blank line and a `\n` in it: `solo-sdd/project.md` holds the whole text, a single line break read as a space, the blank line and the `\n` as line breaks. The stand `tests/stands/openspec-import.py` holds both steps and prints every check passed.

## Needs

none

## Fallback

none

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- `fix-writes-through-links` is merged: its `link_refusal` is reused with an optional path argument, no second link check; the import walks each tree from the top and passes every folder and file to it before entering or reading it, so no part of a path is a link. Its softer sibling `link_out` allows a link inside the project; not used alone, since a link to an ignored `.env` would publish it.
- A folded block is folded as YAML folds it: before, its line breaks were kept.
- analyze: a project imported before with a folded, cut or empty context, or with a link → a repeat now exits 1 by the existing rule (differs from the plan, or the link), nothing written; `docs/migrate.md` says so — rewriting an owner's `project.md` silently is worse.
- analyze: "any form YAML gives" against the refused anchor and tag → a finite list of forms, YAML 1.2; the rest is refused.
- analyze: `Language:` and `Mode:` lines inside a folding form → such a source line keeps its line breaks, the rest folds — read strictly, the project mode would be lost without a word.
- analyze: the stand crashed before its first step (`git archive` of a commit this history no longer has) → it builds its tree from `examples/demo`. `tests/stands/change-format.py` reads the history the same way and is left as it is: outside this change.
- review I1: a link in `openspec/` outside `config.yaml`, `analyze.md`, `specs/` and `changes/` (an old `openspec/AGENTS.md`) is not refused: the import does not read it; the spec and the documents say so.
- review nits dropped: blank lines at the start of a block indented deeper than its text are kept, not refused (no text is lost); a key written with escapes (`"cont\u0065xt"`) is not recognised; `test_linked_folder_refused` stays, an existing assertion.
- `context: null` is no context; a number or a boolean is kept as its written text.

<!-- Filled during apply: choices made without asking, and new changes created for out-of-scope work. -->
