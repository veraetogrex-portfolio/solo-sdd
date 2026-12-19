# Proposal

## Why

The only prompt audit of the deployed rules ran on 09.11.2026 (change `rules-audit`, guide `shared/prompt-audit.md` of the `claude-api` skill 2.1.309): 16 findings, 8 fixed, 8 kept. Since then 121 commits changed the rules, and step files `skills/<name>/<step>.md` appeared that the audit stand `tests/stands/rules-audit.py` does not read. On 08.12.2026 Anthropic published "Unhobbling agent harnesses" (Lance Martin) with a second check, `/claude-api harness-audit`, for harness code: guards the model no longer needs, mandatory delegation, per-stage review, undersized budgets. On its benchmark a reviewer of every tool call added about 89% to the cost per ticket, a must-delegate mandate about 55%, a verification ritual about 23%, with no accuracy gain; the full audit cut cost about 23%. The hooks and the dispatcher of solo-sdd were never audited this way.

## What Changes

- A new run of `/claude-api prompt-audit` by the current guide over `skills/*/SKILL.md`, the step files `skills/*/*.md`, `global/AGENTS.md`, `ALGORITHM.md` and `templates/`; findings go into `docs/rules-audit.md` as a dated run section with ids `B-nn`, each fixed or recorded with a reason.
- A first run of `/claude-api harness-audit` over `global/work_hooks.py`, `global/process-guard.py`, `global/sdd_dispatch.py` and `global/sdd_eval.py`; findings with ids `H-nn`. An edit of behaviour a main spec describes moves to its own change.
- Boundary rules stay in every file, also after a run: secret checks and the fail-closed `guard`, the ban on stopping processes, stop conditions, owner approvals, the review round limit and the review by another agent (one completion check on finished work, which the guide keeps).
- Edit classes: a wording edit (pressure word lowered, fossil replaced, contradiction resolved toward the later archived change) is made without a run; any other edit is a behaviour edit, kept only after a skill-ablation run keeps every full pass, else recorded `kept: proposed … waits for a run` (always so in a file with no task set). A boundary line keeps its words whatever else matches.
- Each guide run and the repeated audit are made by a subagent that edits nothing and saved verbatim with its transcript path in `docs/rules-audit-runs/` (kept out of git like `docs/rules-audit.md`); skill-ablation runs of audit edits are written there too, not into `docs/skills-audit.md`; `tests/stands/rules-audit.py` matches every row against them, reads the step files and the harness files, rows of every run (`A-`, `B-`, `H-`), and flags capitalised `IMPORTANT` and `YOU MUST` outside kept rows.

## Capabilities

### New Capabilities

### Modified Capabilities
- `rules-hygiene`: "Prompt audit without open findings" covers the step files; added "Harness audit without open findings", "Boundary rules kept", "Behaviour edits wait for a run", "Wording edits without a run" and "Audit evidence from the guide run".

## Impact

`docs/rules-audit.md`, `tests/stands/rules-audit.py`, `skills/`, `global/AGENTS.md`, `ALGORITHM.md`, `templates/`, `global/work_hooks.py`, `global/process-guard.py`, `global/sdd_dispatch.py`, `global/sdd_eval.py`, `docs/rules-audit-runs/`, `.gitignore`, `AGENTS.md`, `LESSONS.md`

## Out of Scope

- The skill usage report of `rules-hygiene` ("Skill usage report"): not part of this run.
- Removing whole skills: only the owner does it (`docs/skills-audit.md`, skill-ablation).
- README and comparisons with other tools: banned by `readme-content`.
- The `app-oct` eval set runs of the 09.11 audit (A-06 still waits for them).
- Edits of hook behaviour a main spec describes: each goes to its own change created during the run.

## Depends On

fix-action-first-live-misses, owner-shell-zsh, secret-error-text, shared-duty-check, review-folder-rules, fix-remove-untransported, skill-shell-guard

## Source

The owner, 19.12.2026, about the board card "Prompt and harness audit by the Anthropic guide (prompt-audit)" (translated from Russian): "Yes, create the change"
