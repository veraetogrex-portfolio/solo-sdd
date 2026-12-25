# worktree-env Delta

## ADDED Requirements

### Requirement: Links in the main folder
`sdd-worktree.py plan`, `transport` and `refresh` SHALL neither read nor write an artifact whose path in `MAIN` is a symlink or runs through one: `refresh` SHALL name it on stderr and go on with the others, `plan` and `transport` SHALL end with code 1 naming each such path that WORKTREE changed, before any file of `MAIN` changes, and `land` and `land-local` SHALL then merge nothing. An unchanged artifact under such a link SHALL not stop them.

#### Scenario: A link of the change leads to an owner-only folder
- **WHEN** `delivery.owner-only` is `secret/**`, `worktree.paths` has `notes`, the branch commits the link `notes/s` to `../secret`, and WORKTREE has a real folder `notes/s` with `new.md` behind `skip-worktree`
- **THEN** `land-local` and `land` give a non-zero code naming `notes/s/new.md`, and `secret/` of `MAIN` is as before

#### Scenario: A link that stood in the main folder
- **WHEN** `MAIN` has `notes/out`, a link to a folder outside the project or a broken link, and WORKTREE changed `notes/out/a.md`
- **THEN** `transport` gives code 1 naming the path, nothing outside is written

#### Scenario: Nothing changed under the link
- **WHEN** `MAIN` has the link `notes/out`, and WORKTREE changed only `notes/b.md`
- **THEN** `transport` carries `notes/b.md`, code 0
