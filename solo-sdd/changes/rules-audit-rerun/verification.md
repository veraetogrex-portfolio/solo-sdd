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

<!-- Filled by /spec-next. -->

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
