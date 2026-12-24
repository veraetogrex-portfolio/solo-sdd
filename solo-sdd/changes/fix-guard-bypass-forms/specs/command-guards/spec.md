## ADDED Requirements

### Requirement: Monitor commands guarded
`guard` SHALL answer a `Monitor` command as it answers the same Bash command: the secret, override, model, worktree, merge, history and archive checks run and refuse with the same reason. `solo-sdd install --hooks` SHALL put `Monitor` into the matcher of the `guard` entry of `PreToolUse` once. A `Monitor` command naming a CLAIM SHALL NOT count as the session creating that CLAIM: a watch may outlive another session's write.

#### Scenario: The refused forms
- **WHEN** the agent calls `Monitor` with `tail -f .env`, `git push --force`, `echo 'export SOLO_SDD_EXPENSIVE_OK=1' >> ~/.zshrc`, `codex exec -m gpt-6-astra 'x'` or `codex --worktree`, or, in a project with a `solo-sdd/` tree, `gh pr merge 5` or `solo-sdd archive x` of a change another session claimed
- **THEN** each call is refused with the reason the same Bash command gets

#### Scenario: A plain watch
- **WHEN** the agent calls `Monitor` with `tail -f app.log`
- **THEN** no answer comes

#### Scenario: A watch of another session's CLAIM
- **WHEN** a session calls `Monitor` with a command naming the CLAIM of change `x`, another agent then creates that CLAIM without a session id, and the first session edits a file of `x`
- **THEN** the edit is refused as another session's change

#### Scenario: Installed matcher
- **WHEN** `solo-sdd install --hooks` runs on settings with the `guard` entry of the previous release, whose matcher has no `Monitor`
- **THEN** there is one `guard` entry, its matcher holds `Monitor` once and every tool the previous release's matcher held
