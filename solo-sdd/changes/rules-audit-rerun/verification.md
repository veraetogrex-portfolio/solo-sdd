## Live Scenario

On the owner's computer, in Claude Code, after the changes in `Depends On` are archived.

1. `git check-ignore -q docs/rules-audit-runs` → exit 0. `python3 tests/stands/rules-audit.py` from the repository root → the summary counts the `A-`, `B-` and `H-` rows, every self-check line prints `caught`, and the last line is `total: open findings 0`.
2. `grep -nE '\bIMPORTANT\b|YOU MUST' skills/*/*.md global/AGENTS.md ALGORITHM.md templates/*/*` → no line, or only lines whose quote is a `kept:` row of `docs/rules-audit.md`.
3. `ls docs/rules-audit-runs/` → `<date>-prompt.md`, `<date>-harness.md`, `<date>-repeat.md`; `docs/rules-audit.md` → a `Run of <date>` section naming the guide versions, the `B-` and `H-` tables, `Classes fixed:`, and a list for the owner of every `kept: proposed … waits for a run` and `kept: moved to change <id>` row.
4. `docs/rules-audit-runs/<date>-ablation-<skill>.md` → a `compare:` line for each skill step 1.6 measured, or no such file when no proposed edit fell into a skill with a task set; `docs/skills-audit.md` gets no new `### Run` block from this change.
5. `python3 tests/run.py --jobs 5 --tier slow` → exit code 0; `python3 -m solo_sdd validate --all` → passes.
6. After merge: `python3 sync.py push`, then `python3 sync.py status` → the edited skills and hooks `ok`, no `drift`; `diff ~/.claude/skills/spec-next/SKILL.md skills/spec-next/SKILL.md` and the same for every edited skill → no output.

## Needs

- The guides `shared/prompt-audit.md` and `shared/harness-audit.md` of the installed `claude-api` skill (present on 19.12.2026 under `~/.claude/plugins/`).
- Step 1.6: at most 12 subagent calls on the session's main model (2 skills, one run each, 2 tasks × 3 variants), on the Claude Code subscription; no API calls. It needs a main session: under `/spec-dispatch` its Fallback applies.

## Fallback

- No `claude-api` guides: a reviewer with a clean context on the main model goes through the files by the ten anti-pattern sections of the 08.12.2026 article, its report is saved in `docs/rules-audit-runs/` the same way; Result says the audit ran without the guides.
- No subagent runs for step 1.6, or the change runs under the dispatcher: every behaviour edit stays `kept: proposed … waits for a run`; the change archives with them listed for the owner.

## Result

2026-12-23, branch `change/rules-audit-rerun` from main c1a2466a, the main session (not under the dispatcher), `/usr/bin/python3`. Guides: `shared/prompt-audit.md` and `shared/harness-audit.md` of the `claude-api` skill, marketplace `anthropic-agent-skills` commit 719bc4d (2026-12-22).

- Task 1.1: `python3 tests/stands/rules-audit.py` reads `skills/*/*.md`, rows `A-`, `B-`, `H-` and `R-`, the reports of `docs/rules-audit-runs/` against their transcripts, and flags capitalised `IMPORTANT`/`YOU MUST`; every self-check line prints `caught` (a returned `B-` quote in a step file, a report edited after its run, a row missing from its report, a repeat finding without a row, a capitalised `IMPORTANT` without a kept row, a moved row naming no change, a transcript outside the project's `subagents` folder or one its session does not name, a transcript with an edit call, an unreadable repeat quote or row, a `not made` row naming a requirement its spec lacks; and a `not made` row naming a real requirement stays clean). `git check-ignore -q docs/rules-audit-runs` exits 0; the folder is a Working copy path of `AGENTS.md`.
- Task 1.2: the prompt audit ran as a subagent on the main model that edited nothing (transcript `/Users/korat/.claude/projects/-Users-korat-Code-tools-sdd-solo-sdd/67601c07-4493-4aaf-9b92-34a103a9fd95/subagents/agent-ac476bf8b607b8506.jsonl`), 45 files, 32 findings; saved verbatim as `docs/rules-audit-runs/2026-12-23-prompt.md`.
- Task 1.3: nine wording edits (B-04, B-05, B-10-B-13, B-29-B-31: a fossil fact or model name, a history narrative, a booster); every other `B-` row is `kept:` with a reason (boundary, the owner decides, waits for a run, or a trigger eval).
- Task 1.4: the harness audit ran the same way (transcript `/Users/korat/.claude/projects/-Users-korat-Code-tools-sdd-solo-sdd/67601c07-4493-4aaf-9b92-34a103a9fd95/subagents/agent-ab99eb7ad4e5d63b8.jsonl`), 4 files, 21 findings, saved as `-harness.md`. Boundary rows: H-08, H-10, H-13, H-17, H-18. H-07 (the cut tail of `sdd-dispatch.py`, which Requirement Status comparison of `dispatch-tool` describes) reads `kept: moved to change fix-dispatch-cut-marker`, created by `/spec-plan`; the proposals of H-05 (Requirement Subagent project context; the line is true for `Explore` subagents, which load no CLAUDE.md, and redundant for `general-purpose` ones), H-06 (the `project.md` text, which Requirement Process root of `process-tree` holds on every SessionStart source), H-16 (a route `history-guard` names) and the `land-local` half of H-07 read `kept: not made: <reason>`, the outcome Requirement Harness audit without open findings now names; H-10 is a boundary (the owner's approval of an expensive model, which Requirement Owner-only expensive override words); H-03 and H-04 touch no stated requirement and wait for a run.
- Task 1.5: H-11 amended (the usage line of `sdd-dispatch.py accept` names the "status not archived" case of exit 2); the rest are measurements or owner decisions.
- Task 1.6: no skill-ablation run: no behaviour edit was applied to `debug-profile` or `evidence-research` (Decisions Without Owner), so no `-ablation-` file; `docs/skills-audit.md` gets no `### Run`.
- Task 1.7: the repeat audit, a subagent with a clean context and both guides, over the edited tree (transcript `/Users/korat/.claude/projects/-Users-korat-Code-tools-sdd-solo-sdd/67601c07-4493-4aaf-9b92-34a103a9fd95/subagents/agent-afb87456275b2a40f.jsonl`), 33 findings saved as `-repeat.md`; 14 hold quotes of `A-`, `B-` or `H-` rows, 18 got `R-` rows (R-15, R-16 fixed: migration-relative phrasing); the stand prints `repository: rows A 16, B 32, H 21, R 18; fixed 20, kept with a reason 67, open 0` and `total: open findings 0`.
- Task 1.8: `Classes fixed:` names pinned facts or models, history narratives, a booster, a usage line and migration phrasing; all are the class of the refined `## Lessons` line `bulk-wording` (rule text states the action now, with no incident story, booster or value the code or a setting holds); the section keeps 20 lines.
- Live step 2: `grep -nE '\bIMPORTANT\b|YOU MUST' skills/*/*.md global/AGENTS.md ALGORITHM.md templates/*/*` → no line.

## Not Verified

<!-- Filled by /spec-next. -->

## Decisions Without Owner

- analyze: seven Depends On changes are open (judge J-04, CRITICAL) → kept as Depends On; /spec-next takes this change only after all seven are archived — the audit has to read their final text.
- analyze: a removed side of a contradiction or a lowered "do not stop" was both a wording edit and a behaviour edit (J-19) → "Wording edits without a run" keeps the action word for word or resolves toward the later archived change; anything else, and any line dropped only for Claude in a file Codex reads, is a behaviour edit — A-06 stays.
- analyze: "no loss" had no measure and cited the eval-set rule (J-17) → the measure is the skill-ablation `compare:` full passes against the last run before; the eval-set rule stays only in the copied main scenario.
- analyze: the boundary keep rule covered only the harness files (J-16) → own requirement "Boundary rules kept" over every audited file, naming the fail-closed guard and process-guard.
- analyze: audit rows were evidence the agent writes itself (J-09) → each guide run and the repeat saved verbatim in `docs/rules-audit-runs/` before the edits, and the stand matches rows against them.
- analyze: hook edits had no gate (J-22) → an edit of behaviour a main spec describes goes to its own change; only unspecified, non-boundary hook edits are made here.
- analyze: no task ran the measuring runs (J-01) → task 1.6 with the label `run <date> <model>`.
- analyze repeat: a boundary line matched several classes (R-03) → boundary wins and keeps its words; the Codex scenario names a non-boundary line instead of "do not stop".
- analyze repeat: no run exists for files without a task set, and resolving a contradiction removed an instruction (R-04, R-05) → behaviour edits there stay proposed; a contradiction resolved toward the later archived change is a wording edit, excepted by name.
- analyze repeat: raw pass counts hid a lost task, and audit runs would count toward `candidate to cut` (R-06, R-07) → every task passed before must pass again; audit runs go to `docs/rules-audit-runs/`, not `docs/skills-audit.md`.
- analyze repeat: reports were written by the author before its own edits (R-10) → each run is a subagent that edits nothing; the stand compares each report with its transcript's answer.
- analyze repeat: code lines with `scratchpad` would fail the prompt signals (R-09) → signals run only on the prompt surface; harness files are matched by rows.
- analyze repeat: the lessons task has no delta requirement (R-12) → kept: section 15 of the global rules requires it; no requirement is added.
- analyze repeat: the copied main scenario cites the eval-set rule (R-14) → it applies only to an eval set run, which this change does not make.
- Rows of findings only the repeat audit gave are `R-` rows, read by the stand against the repeat report (the requirement names `A-`, `B-`, `H-`; a `B-` row for them would fail "not in the run report").
- The orchestrator wording (B-11, B-29, B-30) names the setting instead of Opus; `ALGORITHM.md:118` drops the model to stay under the 600-character line limit of `tests/test_readme.py`, and line 131 still names `agents.orchestrator-model`.
- Task 1.6 ran no skill-ablation run: of the two skills with a task set, `evidence-research` has B-03 (one or 3-5 options, the owner picks) and description rewrites B-24 and R-18, `debug-profile` the description rewrite B-27; a run measures the skill body on its tasks, not triggering, and B-03 has no chosen text to measure, so no edit was applied and none waits in the files.
- B-31 drops a booster sentence whole and B-10 points the map writers at `agents.lookup-model`: both keep the instruction's action (a pressure sentence lowered, a pinned model replaced by the setting that holds it), so they are wording edits; `settings` does not list `project-init` among the readers of `agents.lookup-model`, a gap of that spec, not a new behaviour.
- The `bulk-wording` lesson took in the class "rule text states the action now": both causes are rewrites of rule text, and the section is at its 20-line limit.
- Review round 1: the stand reads table cells by markdown rules (unescaped `|` and `\"`, one outer quote pair), fails a repeat quote it cannot find in its file or a fixed row, matches each row against every report of its kind, and accepts a transcript only from this project's `subagents` folder with no edit tool call.
- Review round 3: a proposal that would change behaviour a main spec describes and is not taken reads `kept: not made: <reason>` naming that requirement; the delta requirement Harness audit without open findings and its new Scenario A proposal not taken say so where the rule is read, and Scenario Behaviour a spec describes names an edit the author takes. The stand also requires the transcript's own session file in the project folder to name its agent, holds a repeat finding only by a row of the same file, and fails a repeat table row it cannot read. A subagent that writes through Bash is not seen by the edit-tool check; the three real transcripts hold only Read, read-only Bash and SubagentHandback calls (review round 1 and 2 read them).
- Review round 4: each `Requirement <name> of \`<capability>\`` after `not made:` is checked against the `### Requirement:` headers of that main spec; requirement names in other statuses (R-08, R-09, H-10) and in the owner list are not checked (review round 5 Nit), and no planted case covers a `not made` row with no requirement or a missing spec file.
- Review: 5 rounds; round 1 `Important: 3`, round 2 `Important: 1`, round 3 `Important: 2`, round 4 `Important: 1`, round 5 `Important: 0`; no extra round.
