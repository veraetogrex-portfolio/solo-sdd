## ADDED Requirements

### Requirement: Review rule lines named at the handback
The handback line of `skills/spec-next/SKILL.md` for the `REVIEW` field and the report form SHALL name the `skipped:` and `base not confirmed:` lines of `solo-sdd review-rules` next to `review rules: failed (exit <code>)`.

#### Scenario: A lead that reads only SKILL.md
- **WHEN** a lead under the dispatcher reads the handback line of `skills/spec-next/SKILL.md` and not `acceptance.md`
- **THEN** that line names `base not confirmed:` and `skipped:` as parts of the findings line of `REVIEW`

#### Scenario: The report form
- **WHEN** a lead without a dispatcher fills the report form of `skills/spec-next/SKILL.md`
- **THEN** the form has a place for the `skipped:` and `base not confirmed:` lines
