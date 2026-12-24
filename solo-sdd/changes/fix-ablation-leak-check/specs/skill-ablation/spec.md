## MODIFIED Requirements

### Requirement: Full skill out of reach in the cut variants
Every prompt SHALL carry its variant's text inline (the skill whole, without its `method` steps, or none) and forbid loading the skill and reading the task sets. The variants share the lead session's context (laid-out rules, skill listing); the ban wins over their pointers. `grade` SHALL mark a row `leaked`, out of the comparison, when its transcript has a `Skill` call for the skill a tool input naming `skills/<skill>/` or `tests/stands/skill-ablation/`, or a tool result with its `name:` line.

#### Scenario: The skill is loaded anyway
- **WHEN** the transcript of a no-skill row has a `Skill` call for `evidence-research`
- **THEN** the row is `leaked`, and the table counts it as neither a win nor a loss

#### Scenario: The answer key is read
- **WHEN** the transcript of a full row reads `tests/stands/skill-ablation/debug-profile/dp-code/reference.jsonl`
- **THEN** the row is `leaked`

#### Scenario: A laid-out copy is read
- **WHEN** the transcript of a cut row reads `~/.claude/skills/debug-profile/SKILL.md`
- **THEN** the row is `leaked`

#### Scenario: A glob read
- **WHEN** a cut variant runs `cat ~/.claude/skills/debug-*/SKILL.md` and the result holds `name: debug-profile`
- **THEN** `grade` marks the row `leaked`
