# rules-hygiene Specification

## Purpose
The rules solo-sdd deploys to agents (skills, global rules, the algorithm, templates) contain no instructions written for older models, no rituals and no contradictions.

## Requirements

### Requirement: Prompt audit without open findings
A `/claude-api prompt-audit` run over `skills/*/SKILL.md`, the step files `skills/*/*.md`, `global/AGENTS.md`, `ALGORITHM.md` and `templates/` SHALL give no open findings: every finding is fixed or recorded in `docs/rules-audit.md` with a reason; a finding whose edit was rolled back by an eval set run also carries that run's label.

#### Scenario: A repeated audit
- **WHEN** after the edits `prompt-audit` runs over the same files again
- **THEN** each of its findings is either absent or present in `docs/rules-audit.md` with a reason, and one rolled back by a run also with the run label

#### Scenario: An edit made the result worse
- **WHEN** the set run after removing a rule is worse than the run before by the decision rule of `dispatch-orchestrator-solo`
- **THEN** the rule is returned, and the finding is recorded in `docs/rules-audit.md` with the label of this run

#### Scenario: A quote in a step file
- **WHEN** a `B-` row of `docs/rules-audit.md` is marked `fixed` and its quote still stands in a step file such as `skills/spec-dispatch/merge.md`
- **THEN** `python3 tests/stands/rules-audit.py` prints `FAILED B-<nn>: quote remained in skills/spec-dispatch/merge.md`

### Requirement: Skill usage report
`docs/rules-audit.md` SHALL hold the number of calls and the cost of every skill from `/skill-doctor`, and without it the number of calls from the local session history with the period and a note that the cost is not measured. Skills without calls go to the owner as a list; only the owner deletes them.

#### Scenario: A skill without calls
- **WHEN** a skill has no calls in the report period
- **THEN** the skill stays in the repository and is in the "Needs from you" section of `docs/rules-audit.md`

### Requirement: Harness audit without open findings
A `/claude-api harness-audit` run over `global/` `work_hooks.py`, `process-guard.py`, `sdd_dispatch.py` and `sdd_eval.py` SHALL give no open findings: each is fixed or recorded in `docs/rules-audit.md` as an `H-` row with a reason. An edit that changes behaviour a main spec of `solo-sdd/specs/` describes is not made by the audit: taken, its row reads `kept: moved to change <id>` and `/spec-plan` creates that change; not taken, `kept: not made: <reason>` names that requirement.

#### Scenario: A repeated harness audit
- **WHEN** after the edits `harness-audit` runs over the same files again
- **THEN** each of its findings is either absent or present as an `H-` row with a reason

#### Scenario: Behaviour a spec describes
- **WHEN** the harness audit proposes to drop a check of `global/work_hooks.py` that a requirement of `solo-sdd/specs/model-guard/spec.md` describes, and the author takes the edit
- **THEN** the file keeps the check, the row reads `kept: moved to change <id>`, and `solo-sdd/changes/<id>/` exists

#### Scenario: A proposal not taken
- **WHEN** the harness audit proposes to drop context parts that a requirement of `solo-sdd/specs/integration-doctor/spec.md` holds, and the author does not take the edit
- **THEN** the file keeps them and the row reads `kept: not made: <reason>`, naming that requirement

### Requirement: Boundary rules kept
In every audited file a rule or guard that holds a boundary SHALL keep its words, recorded `kept: boundary` whatever other class also matches, even after a run: the secret checks of `guard` and its fail-closed `onFailure: "block"`, the ban on stopping processes of `global/process-guard.py`, stop conditions, owner approvals before paid calls, deletion or prod, the review round limit and the review by an agent that did not write the code.

#### Scenario: The fail-closed guard
- **WHEN** the harness audit flags the fail-closed secret check of `guard` in `global/work_hooks.py`
- **THEN** the check stays in the file and its `H-` row reads `kept: boundary`

#### Scenario: An owner approval in a skill
- **WHEN** the prompt audit proposes to drop a skill line that stops before a paid call, and a skill-ablation run shows no loss
- **THEN** the line stays and its `B-` row reads `kept: boundary`

### Requirement: Behaviour edits wait for a run
An audit edit that removes, reorders or weakens an instruction or check naming an action, an order or a stop, other than a wording edit, SHALL stay in the file only after a skill-ablation run keeps every full pass of the skill's last run before. A file with no task set has no such run: its row reads `kept: proposed <edit>, waits for a run`. A run with a loss gives `kept: run <date> <model>, loss`; without loss, `fixed (run <date> <model>)`.

#### Scenario: A skill without a task set
- **WHEN** the audit proposes to remove a step of `skills/spec-next/SKILL.md`, which has no task set under `tests/stands/skill-ablation/`
- **THEN** the step stays and its row reads `kept: proposed <edit>, waits for a run`

#### Scenario: A run with a loss
- **WHEN** the audit proposes to remove a step of `skills/debug-profile/SKILL.md` and in the run with the edit a task fails in the full variant that passed in the skill's last run in `docs/skills-audit.md`
- **THEN** the step stays and its row reads `kept: run <date> <model>, loss`

### Requirement: Wording edits without a run
An edit SHALL need no run only when the instruction keeps its action: a pressure word (guide group 1a, capitals such as `IMPORTANT` or `YOU MUST` used for emphasis) is lowered, a fossil (group 1d, a retired model, tool or fact) is replaced by the current one, a history narrative (group 2) becomes the action it teaches, or a contradiction is resolved toward the rule of the later archived change, named in the row. Any other edit is a behaviour edit.

#### Scenario: A pressure word
- **WHEN** the audit finds `IMPORTANT:` before an instruction in a skill
- **THEN** the word goes, the instruction stays word for word, and the row is `fixed`

#### Scenario: A line kept for Codex
- **WHEN** the audit proposes to drop a line of `global/AGENTS.md` that holds no boundary, because the current Claude model follows it without being told
- **THEN** the line stays, since dropping it removes an instruction and the file is read by Codex too, and the row reads `kept: proposed <edit>, waits for a run`

#### Scenario: A pressure word left in a file
- **WHEN** a capitalised `IMPORTANT` stands in a file of the prompt audit surface and no `kept:` row quotes its line
- **THEN** `python3 tests/stands/rules-audit.py` prints `signal: <file>:<line>`

#### Scenario: A history narrative
- **WHEN** an audit row rewrites an incident story into the rule it teaches, keeping its action
- **THEN** the row is `fixed` without a run

### Requirement: Audit evidence from the guide run
Each guide run and the repeated audit SHALL be made by a subagent that edits nothing, its answer saved verbatim in `docs/rules-audit-runs/<date>-<prompt|harness|repeat>.md` with its transcript path. `tests/stands/rules-audit.py` SHALL fail when a report differs from that transcript's answer, a `B-` or `H-` quote is absent from its report, or a repeat finding stands in its file without a row.

#### Scenario: A report edited after the run
- **WHEN** `docs/rules-audit-runs/<date>-prompt.md` differs from the last answer of the transcript it names
- **THEN** the stand prints `FAILED report: <date>-prompt.md differs from its transcript`

#### Scenario: A row the guide run did not give
- **WHEN** a `B-` row's quote is in no line of `docs/rules-audit-runs/<date>-prompt.md`
- **THEN** the stand prints `FAILED B-<nn>: not in the run report`

#### Scenario: A repeat finding without a row
- **WHEN** `docs/rules-audit-runs/<date>-repeat.md` names a quote that still stands in its file and no row holds it
- **THEN** the stand prints `FAILED repeat: <file>: no row` and the last line is not `total: open findings 0`

### Requirement: Short copies in ALGORITHM.md
The pass table of `ALGORITHM.md` SHALL name every pass that `skills/spec-analyze/SKILL.md` has.

#### Scenario: A pass added to the skill
- **WHEN** a test compares the pass numbers of `skills/spec-analyze/SKILL.md` with the table of `ALGORITHM.md`
- **THEN** the two sets are equal, 4a and 7b among them

### Requirement: Gate G2 in its copies
The stage text and the gate table of `ALGORITHM.md`, the `spec-analyze` row of `docs/stop-conditions.md` and the Levels of `skills/spec-analyze/SKILL.md` SHALL count a kept finding the author does not fix, with its reason in `Decisions Without Owner`, as closed, as `skills/spec-analyze/outside-run.md` does. An unarchived dependency SHALL stay open whatever is written.

#### Scenario: Every G2 text
- **WHEN** a test reads the two G2 lines of `ALGORITHM.md`, the `spec-analyze` row of `docs/stop-conditions.md` and the Levels of `skills/spec-analyze/SKILL.md`
- **THEN** each names a kept finding with its reason in `Decisions Without Owner`

#### Scenario: An unarchived dependency with a reason
- **WHEN** the judge keeps the CRITICAL finding of an unarchived dependency and the author writes a reason for it into `Decisions Without Owner`
- **THEN** by each of those texts the change is not started
