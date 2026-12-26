## ADDED Requirements

### Requirement: Settings of a merged carried AGENTS.md
When the transfer would write `AGENTS.md`, another spelling of it or a file the main `AGENTS.md` leads to, the owner checks of `land` and `land-local` SHALL also compare the settings of the text it would write with those of the main one; keys count as in "Owner check of settings in AGENTS.md". A difference SHALL give code 8 naming the file and keys before the merge, 7 for a merged PR, nothing carried; `land --after-merge` carries and names it. A text that cannot be computed is a failed check.

#### Scenario: A setting neither copy has
- **WHEN** git ignores `AGENTS.md`, neither copy gives `worktree.prepare`, and their text merge does
- **THEN** `land-local` and `land` give code 8 naming `AGENTS.md` and `worktree.prepare`, the main folder's `AGENTS.md` keeps its bytes, nothing is merged

#### Scenario: A PR already merged
- **WHEN** the same with a merged PR
- **THEN** `land` with a merge method gives code 7 naming `AGENTS.md` and `worktree.prepare`, nothing is carried; `land --after-merge` gives code 0 and names them in "transport carries owner paths:"

#### Scenario: The ignored target of a link
- **WHEN** the main `AGENTS.md` is a link to `docs/rules.md`, git ignores `docs/rules.md`, and the merge of its two copies gives a setting
- **THEN** code 8 names `docs/rules.md` and the key

#### Scenario: A merge that keeps the settings
- **WHEN** both copies got lines in other sections, and the merged text gives the settings of the main one
- **THEN** code 0, the main copy holds the lines of both

#### Scenario: The text cannot be computed
- **WHEN** `sdd-worktree.py` next to the script does not give the text (an older one, or git fails)
- **THEN** `land` of an open PR and `land-local` give code 1, `land` of a merged PR code 7 "merged, not finished: transport", nothing is carried

#### Scenario: A text conflict
- **WHEN** the two copies changed the same line
- **THEN** the result is as before: code 6 of `land-local`, code 7 of `land`, nothing carried
