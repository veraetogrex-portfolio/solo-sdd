# Moving from OpenSpec

A project that keeps its process in `openspec/` moves with one command, history included:

1. `solo-sdd import openspec`: prints the plan (the counts of specs, open and archived changes, every file it would create) and writes nothing.
2. `solo-sdd import openspec . --write`: creates `solo-sdd/`. `specs/` and `changes/` with the archive are copied byte for byte without the `.openspec.yaml` files; `project.md` gets the `context` of `openspec/config.yaml` with the `Language:` and `Mode:` lines first; `openspec/analyze.md` becomes `solo-sdd/analyze.md`; a change whose `.openspec.yaml` has `skip_specs: true` gets `Specs: none` under `## Capabilities`; `CLAIM` and `WAITING` stay.
3. `solo-sdd validate --all`, then delete `openspec/` yourself: the import never touches it.

A repeat prints `nothing to import`. A non-empty `solo-sdd/` that differs from the plan (a changed, extra or missing file) is refused with exit code 1 and the first differing path, nothing written; so is a file that is not UTF-8 text where the import reads it. Any link in `openspec/` or `solo-sdd/`, these folders themselves included, is refused wherever it leads: put the file or folder itself in its place. A `context` the import cannot read (a list, a mapping, an anchor, an alias, a tag, an unclosed quote, a colon in a text without quotes) is refused too: write it as a block, `context: |`. A folded or quoted `context` is folded as YAML folds it, only a `Language:` or `Mode:` line keeps its own line, so a repeat over a `solo-sdd/` an earlier version made from such a `context` is refused at `project.md`; nothing is written in any of these cases. The `operations` of `config.yaml` and the `openspec` words inside the texts are not converted.
