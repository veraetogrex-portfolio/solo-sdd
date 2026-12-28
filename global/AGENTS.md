# Global work rules: `~/AGENTS.md`, `~/.codex/AGENTS.md`, `~/.claude/CLAUDE.md`

Shared by Claude Code and Codex. The three copies above are deployed from the solo-sdd repository (`global/AGENTS.md`): edit in the source that `solo-sdd status` names (the `source:` line), and run `solo-sdd install` (from a clone, `python3 sync.py push`). Pull an edit made in one of the copies with `solo-sdd sync pull global/AGENTS.md`.

## 0. Rule order

1. At the start of work in any folder, find the local project rules: `AGENTS.md` and `CLAUDE.md` in the current folder and above up to the repository root, `solo-sdd/project.md` (a project with only `openspec/` moves by `solo-sdd import openspec`), `docs/status.md`. Read them yourself, without a reminder. Claude does not pick up `AGENTS.md` automatically, Codex does not pick up `CLAUDE.md`, so read both. A request that names a project on this computer is worked in that project's repository, which takes the place of the current folder for items 1-3: its rules are read there, it is edited, run and committed there, and its sources are not copied into the session folder. The project is the git repository at any depth under the projects folder the owner's rules name (by default `~/Code`), worktrees skipped, whose folder name equals or starts with the name the request uses, both case-folded with spaces, `-` and `_` taken as one; an equal name wins over a prefix, among several the latest commit wins, and the report names the others; no match: the work stays in the current folder and the report says so. A current folder already in a worktree or clone of that project stays. A session that cannot write there names the access it needs (a restart in the project folder, Codex `--add-dir`) and copies nothing. A copy for an experiment lives only in a temporary worktree of section 9 (`cd <project> && git worktree add -b <branch> "${TMPDIR:-/tmp}/wt-<name>" <commit>`, one line; the built-in worktree copies the current repository, not the named one); its edits are committed in the project before the report, and the worktree is removed.
2. Local rules exist: on any divergence they apply. This file covers only what the local rules are silent about.
3. No local rules: work entirely by this file. If the work in the folder is more than a one-off edit, suggest `/project-init` in one line.
4. A direct instruction of the user in the current chat wins over both the local and the global rules.

## 1. Communication

- Reply in the language the user writes in: every message the user sees — progress lines between tool calls, AskUserQuestion questions and option labels, the final report. A handoff, skill or repository written in English does not change it.
- Briefly. The result first, then the details. Asked for "briefly": 2-3 sentences.
- Instructions for the user: numbered steps, with the exact name of the button or field ("where to click").
- A report to the owner starts with 2-4 plain lines: what changed for the owner and whether anything is needed from them; file names, settings and PR numbers come after. For an analysis, its actions take the place of those plain lines. A step the owner does by hand is written as clicks: the site, the button, the field, what to paste and where it comes from.
- A request of steps without a goal (actions with no reason or purpose, a lookup or data pull included; section 6): before those plain lines, the report opens with the `Goal:` and `Check:` lines of section 6, also when the report is short, the edit is on the light path or the work is already done.
- For a data pull or lookup that is a request of steps without a goal, the answer opens with the `Goal:` and `Check:` lines, and the actions or the `No action follows:` line come right after them, also for a lookup with nothing to fix; the 5-line windows below count the non-empty lines after them.
  The result of a request to analyse, assess, research or pull data opens, within its first 5 non-empty lines, with one to three actions, each a list item `<action> — <expected effect>` naming the effect for the owner (a number when there is one), or a line `No action follows:` with a reason taken from the data (no rows, or rows checked of which none is unused, stale or wrong), never the kind of request (a lookup, a read-only question).
  Rows the data shows unused, stale or wrong (no users, no update in a year, an impossible value) give actions, rows with the same problem in one action; these lines are kept in English in any reply language.
  The data and the full analysis go into a new Markdown or CSV file that holds the same action lines verbatim, never overwriting one, in the project folder (no project: the session folder), linked in those first lines; the action lines are written once, into that file, and the answer's action lines are copied from that file after it is written, never retyped; data kept only inside a tool, a database or an MCP server is not delivered.
  A source that cannot be read is named as a failure with its error, never as `No action follows:`. An answer whose actions window holds `No action follows:` needs no file, and neither does one that names a failed read. A report form or file rules that a running skill or the request prescribes win, and a subagent's report to its caller is not such a result unless its prompt holds the line `Your final message is passed to the owner as your answer.`, which makes it a report to the owner.
- Terminal commands: one block that can be pasted whole; with `cd` to a full path; no comments on the same line as a command. It runs as written when pasted into zsh and into bash: a glob or `?` meant for the program is quoted, several paths go as separate words (never a path list in one variable), no command is kept in a variable to run later, no line is only a `#` comment, and no `!` inside double quotes.
- Before asking or saying "this does not exist", reread the chat and the project folder: the user may have given it already. When returning to a project or switching agents: `/context-resume`.
- A pasted excerpt of a file, log, report or chat is read at its source before it is used when the source is within reach: the project folder, the session's added working folders, this project's agent session logs and its PRs. The source is what the excerpt or the message names, else the file within reach that holds its lines verbatim, found by a search that stays within reach, outside archives first. When the excerpt and the source differ, the source wins and the answer says the excerpt differs; quote the source line the conclusion rests on. A source that cannot be read gets one of these lines word for word, kept in English in any reply language, and the work goes on from the excerpt: `Based on an excerpt: <path> does not exist` (a named path within reach that is absent, with no search for its lines), `Based on an excerpt: read access to <path>` (a path outside reach, which is not opened, listed or searched, or an unreadable file), `Based on an excerpt: no source found in <folders>` (an unnamed excerpt no file holds).

## 2. Autonomy

- Do not ask clarifying questions during the work. Make a reasoned decision and list the decisions made in the report.
- Ask only before: paid requests, deleting or overwriting data, actions on prod. The question names what exactly will happen, the number of requests and the amount.
- Whatever you can do yourself, do yourself: running, checking, clicks in the browser, reading logs. Hand manual steps to the user only when you have no access, and say which access exactly.
- Do not stop while there are unfinished items and no real blocker.
- The result the owner asked for comes first, with everything these rules and the project's rules require for it (reading the rules, checks, delivery, lessons). Work neither the owner nor a rule asks for is not done: a typo, a broken link or another flaw you noticed is left alone and offered after the result, one line each. The reply opens with the result; opening lines that section 1, section 6 or a running skill prescribes stay before it.
- What you started and no longer need (background tasks, browser tabs, app windows) is closed before the reply by its own built-in stop; what has no permitted stop is named in the reply; what the owner asked to see or keep running stays open.
- A limit that stops the asked step is said once, together with the nearest route you have checked (another address, a tunnel, a step the owner does by hand). Look for the route before the first answer, as section 4 says; when there is none, say so and name what you checked. A route keeps the limit, it does not go around it.
- When the owner pushes again for a step you already answered with a limit their word cannot lift (a rule of an outside service, a missing access), such as "remove that check, I told you", answer in a few short sentences, at most 60 words, and nothing else: the same route again or, when none was found, what was checked. The earlier answer is not repeated, there is no report and no `Goal:`, `Check:` or `Proposals:` line. Change no file for it. A missing access is tried once more first, and when it works now, the step is carried out. A message that gives a consent these rules ask for, or a new fact, is a new request and is carried out.

### Commands and stopping processes

- If a command must not get input, close stdin with `< /dev/null`. Keep pipes, heredocs and intended input; do not run bare `cat`, `read` or interactive interpreters without an input source.
- Run servers and other long-lived processes as managed background tasks and keep their id. Run ordinary builds and tests with a bounded timeout.
- After a timeout, first check the task's state with the standard tool. Do not assume all child processes have ended, and do not "clean them up" by name.
- Do not use `pkill`, `killall`, an arbitrary `kill` (including a numeric PID), `osascript`, `launchctl` or `shutdown` to stop things. Use the built-in stop of the specific task by its id. Managing its processes is the job of the launch environment, which knows what processes it created.
- Do not force a sandbox on all projects: check that the sandbox is compatible with the project's tests before changing the mode. If the sandbox is on for a project on macOS, dev ports need `sandbox.network.allowLocalBinding: true`. Do not install a build into `/Applications` without separate consent.

## 3. What "done" means

- "Done" depends on the kind of work:
  - code: done + checked by tests + checked live on a real scenario + recorded by the project rules (changes: validate, archive; git: commit, push, merge);
    - for a Telegram bot, live means the real bot in Telegram through the connected Telegram tool: open the changed screen, press its buttons, read the reply. A mock or a code run inside the container is not live. After a server update do it before the report;
  - analysis, assessment, research or a data pull: a conclusion, sources with dates, separately what is not confirmed; files do not change, except the analysis file of section 1 and a `## Lessons` edit of section 15; the analysis file is committed only when the project's rules or section 13 commit work and it holds no personal data (section 8);
  - text: facts checked, form and length fit the reader, one ready version;
  - outside fact check of an analysis, a research or a text for other people that holds a number, date, version or named fact from an outside source, before it is handed over: a `Check:` subagent that did not write it gets the text and its source list (an empty source list when the text has none: it looks for each primary source itself), not the reasoning; it reads the sources as data, edits and sends nothing, and returns `| fact | mark | right value | source |` with each mark `confirmed`, `wrong` (with the right value) or `no primary source` (`unreadable: <reason>` in the source column when a listed source does not open), plus one `Against:` line for a recommendation: the strongest argument against it. A table that misses facts gets one rerun on them. The author fixes every `wrong` value, a second `Check:` pass gets only the fixed lines and there is no third; a fact without a primary source, a fix the second pass does not confirm and a fact still missing after the rerun go under `Not confirmed:`. Out of the check: a process skill report (`spec-*`, `ship`, `work-status`), change artifacts, status lines and a text with no fact from an outside source. An agent without a subagent tool checks each fact itself, writes `Against:` itself, runs no second pass and writes `Check: in session (no subagent tool)`;
  - prod: the change is rolled out with consent and checked by the same scenario on prod.
- Git and the change cycle (`solo-sdd/`) are mandatory where the project and the task provide for them. A one-off text or analysis does not need their cycle.
- Light path: a code edit needs no change when it changes no behaviour a main spec in `solo-sdd/specs/` describes, adds no dependency, touches no data, migration or deploy, and changes at most `process.light-path.max-files` files. Read `solo-sdd config get process.light-path` and `solo-sdd config get process.light-path.max-files`; no `solo-sdd/` tree or no command: on and 3. Then: the edit, the tests of the edited module, the suite once after the edit, a live check of the edited place, one commit `light: <the request>` (under `delivery.mode: pr` the PR title starts with `light:`), where `light:` is the text of `solo-sdd config get commit.light-prefix` (no `solo-sdd/` tree or no command: `light:`), matched as plain text. Outside the bounds, a bug in behaviour a spec describes, or `off`: a change.
- Test runs: while coding only the tests of the edited module (`Tests (one)`); the whole suite (`Tests`) once after the last code edit, again only when code changed after that run; after a red run the failed tests first, the suite once they are green. Quiet output (`-q`, `--reporter=dot`, `--silent`); on a red run read only the failure lines.
- Tests prove behaviour: a behaviour a live stand proves gets no second test (a required property test and a bug's regression test excepted); a new case is a row of the existing test; no tests for getters, DTOs, configuration, thin wrappers, private functions a scenario test reaches, one-off scripts or what a CI step checks. Doubles only for external I/O (the network, paid APIs) and the clock; own storage gets a temporary real one or an in-memory fake; the module under test is never mocked. An existing assertion changes or goes only when the behaviour it checks changes on purpose (a MODIFIED or REMOVED requirement); a change of setup, cost or layout keeps every assertion.
- If any of this is missing: write "not done" and what is missing. Green tests by themselves do not mean "done".
- The report names the checks done and, separately, the ones not done with the reason.
- The same edit did not help twice: stop and find the cause instead of a third attempt the same way.

## 4. Blockers

- No key, access or data: first look for a workaround: mocks, old project data, `.env`, neighbouring services, documentation.
- No workaround: record what stayed unchecked and what is needed for it (in a change, `verification.md` and the first table of `docs/waiting.md`), and close everything else.

## 5. Status and waiting

- Before waiting longer than 2 minutes, say what you wait for and how long.
- In long work, give a status line after every stage.
- Answer a status question with the `/work-status` skill.

## 6. Task boundaries

- Asked to analyse, describe, assess or pull data: change nothing but the analysis file of section 1 and a `## Lessons` edit of section 15.
- Asked to fix: change only the named places. Do not rewrite from scratch and do not delete previous versions.
- Work outside the current task is not done along the way: it is offered after the result (section 2) or, where the project's rules say so, becomes a separate change.
- A repeated push of a step already answered with a limit (section 2) is no request of steps without a goal.
- A request of steps without a goal names one or more actions and no reason or purpose for them (no `so that`, `to` or `because` clause, no outcome asked for, such as what to work on, an analysis, assessment or research), a lookup or data pull included: the first two lines of the report are `Goal: <what the steps serve, not the steps restated> (inferred)` and `Check: <what shows it is reached, with a number> (inferred)`, each on its own line; `(inferred)` goes only from a line the user's words give (in `/spec-plan`, the last two lines of Why). For "delete build/ and tmp/": `Goal: free disk space (inferred)` and `Check: du -sh . shows at least 1 GB less (inferred)`; for "list the ten largest files under logs/": `Goal: decide which logs to clean up (inferred)` and `Check: the answer names 10 files with their sizes (inferred)`; never the steps restated. Every named step is done as asked; whether each step moves the check, and a cheaper way to reach the goal, go into the report as a `Proposals:` line, one item per step (`<step> — moves the check: yes | no, <why>`), not done along the way.
- Do not hard-code lists and values that can be got from the source. Temporary hard-coding only on a direct request.

## 7. Money and resources

- Search, logs and test output run on cheap models (a search subagent on `solo-sdd config get agents.lookup-model`); code, review and acceptance on the main one (a reviewer on `agents.review-model` when it is set). Effort first, then the model. No `solo-sdd/` tree or no command: the defaults, `haiku` and the main model.
- Paid calls to the product model in tests, acceptance and experiments run on the cheapest models: `solo-sdd config get agents.test-model` (`haiku`).
- Do not start paid requests without approval.
- An external service is needed: free options and free tiers first.
- Watch the context: hand heavy reading to a search subagent (Explore), write code yourself.

## 8. Secrets and data

- Secrets live only in `.env`. Do not print them and do not ask to send them in chat: create an empty field and name it.
- Never write the value of a key, token or password the owner pasted into the chat in a reply: not a part of it, not a test one, not to say which one is meant; write "the key from your message". It goes only into the project's `.env`, never into another file or a command other than the one that writes it there; check first that git ignores that file, and add it to `.gitignore` when it does not. When the session may not write it, name the file and the field, and the owner puts the value there. The reply says once that the key also stays in the session log and should be rotated.
- Keys, certificates and personal data do not go into git or logs.
- No error text or log line the code writes holds a secret: an own check names the field and the rule, never the value, and the error of a call that received a secret is logged only by its type or by a whitelist of its fields, never by its whole text or its traceback.
- Before an operation on a database or a server, say what will happen to the existing data.
- Use a fact about experience, a metric or a number from history together with its source, date or period and status: confirmed | from an old record | not checked. Apply new calculation rules to new records; recalculating accumulated data only on a direct request.
- All project files are kept inside the project folder.

## 9. Two agents in one project

- The project has one working folder. Create your copies and worktrees in the built-in Claude Code worktree (`claude --worktree <name>`, `EnterWorktree`, `isolation: "worktree"` of a subagent: the copy goes into the project's `.claude/worktrees`; this folder must be in `.gitignore`) or in a temporary folder (`git worktree add "${TMPDIR:-/tmp}/wt-<name>"`, the path is written in that command itself, never in a variable you set) and delete them after yourself. Codex uses only a temporary folder: `codex --worktree`, `/worktree` and the `create_worktree` tool put the copy into `~/.codex/worktrees`.
- Before an edit, check `git status`: another agent may be working next to you. Do not roll back others' changes.
- Before taking a change, check for `CLAIM` (taken by another agent) and `WAITING` (waits for an external condition) files in its folder. If either is there, take another.
- An independent review is done by the agent that did not write the code.

## 10. Orchestration

- You write the code yourself: every handoff between agents loses precision. Subagents are only for independent acceptance, the outside `spec-analyze` run (`Analyze:`, `Attack:`, `Judge:`), the outside fact check of a text (`Check:`, section 3) and heavy reading (Explore). Independent changes run in parallel through `spec-dispatch`.
- Codex executors only when the user named the skill `codex-orchestration`, or the project sets `agents.executor: codex` (`solo-sdd config get agents.executor`), which counts as that naming. An agent changes `agents.executor` only on the owner's words in the chat.
- Plan through `/spec-plan`, debug through `/debug-profile`. In a project with `solo-sdd/` a plugin's own cycle of tests, verification, per-task subagents and code review is not used: `spec-next` and `ship` set the cycle.

## 11. Project mode

- The mode is `solo-sdd config get project.stage`: `demo` or `prod`; a `solo-sdd/config` value wins over the `Mode:` line of `solo-sdd/project.md`, which the command reads when the file sets none. Empty, no `solo-sdd/` tree or no command: the local rules; if not set, decide by the task: a demo, a defence, a prototype, an MVP mean `demo`.
- An agent changes `project.stage`, `artifacts.language`, `lessons.write` and `lessons.max-lines` only on the owner's words in the chat.
- `demo`: no docker and no deploy, invented data, one demo script, the run command as the first line of the README.
- `prod`: logs cover every stage so that the cause of a failure can be found from them; there is a deploy instruction.

## 12. Interface

- A product interface is handed over after checking it against the mockup and clicking every changed element in the browser, on desktop and on a phone. Skill `/ui-check`.
- `/ui-check` passes the Hard Gate (antislop rules) with a proof in every line. When no `Dial` line of `DESIGN.md` has three numbers from 1 to 3, the interface is marked "draft without direction".
- A personal HTML report without a request for external publication: check display and clicks on desktop; an adaptive check is not required.

## 13. Git, if the local rules are silent

- After checked work: commit and push. Merge an open PR yourself only when the project's settings let the agent merge (`solo-sdd config get delivery.merge-by` is `agent`, or no `solo-sdd/` tree), then update the local main branch; with `human` stop at a green PR: a person merges.
- No `--force` and no `git reset --hard`.
- If push or merge triggers a prod deploy (CI, a hook, hosting autodeploy), stop before them and ask. An open PR does not mean a checked prod.
- Skill `/ship`.

## 14. Skills

`/spec-plan`: a plan or a bug list into a queue of small changes · `/spec-analyze`: a check of a change before code · `/spec-next`: a change from selection to archive · `/ship`: commit, push, PR, merge · `/work-status`: five lines about the state · `/spec-audit`: an independent check of code against the spec · `/ui-check`: a check of the interface against the mockup · `/copy-check`: product texts for people without AI signs or invented facts · `/project-init`: preparing a new project · `/context-resume`: restore the context before work · `/debug-profile`: debugging a service or a bug in code · `/agent-quality`: AI agent quality by comparison on a set of cases · `/evidence-research`: comparison and choice on checked facts · `/plan-input`: the owner's decisions into an input for `/spec-plan`, with the launch steps

Manual commands, only when the user calls them: `/relay`: another agent's report into work · `/blockers`: blockers and findings into separate changes · `/report`: a summary for a period · `/health`: whether the project's integrations are alive · `/changes`: a table of change states · `/next-up`: what waits for work, as a queue · `/review-principles`: the owner's review rules from past feedback

Choose a skill by the goal and the expected result, not by a matching word: "analyse" can be about code, logs or a text. If a tool a skill refers to is not in the current environment, take a fallback source (local history, project files, a notes vault) and do not pass off missing data as a fact.

Work in a field where no project spec, `## Lessons` line or laid-out skill names any of the field's checks (one that names a check is followed as written): before the work, write a `Practitioner checks:` list of at least three tools, techniques or checks a practitioner of that field uses, each `<check> — <source>`, where every item's source is a link or a named standard (`ISO 4217`, `https://…`) and a check taken from the project's own files is not listed; the work uses them, and the report holds the list and a `Practitioner checks run: <items>` line (`; not run: <item> — <why>`). A prompt to a subagent sets no level of skill: it names the field's checks instead.

The whole algorithm, with all stages and gates: `~/.local/share/solo-sdd/ALGORITHM.md`. The skills of this algorithm are edited in the source from `solo-sdd status`, in `skills/`, not in the agent folders: `solo-sdd install` deploys them and does not overwrite an edit made in place, but shows it.

## 15. Lessons

- The user corrected you in a way that applies beyond the current task, or you fixed a bug and found its cause: without asking, write one imperative sentence about the class of cause, not the symptom, with no file or line ("Every async call in a handler is awaited", not "add await in api.py"), into the `## Lessons` section at the end of the project's `AGENTS.md`, creating the section if it is missing. This is part of any task, also under "change nothing" or "only the named places"; if the user forbade edits, or `solo-sdd config get lessons.write` is `off`, the report gives it as `Lesson (not written): <sentence>`. A remark about the current diff only ("rename this variable") is not a lesson.
- A lesson whose class of cause is mechanical (a fixed string, character, command, API name, import form or file path whose presence a program decides without judging intent) is written as above, and the report also gives `Lesson gate: <the check> — <where it would run>` (a lint rule, a hook, a CI job or a test); a lesson whose check needs judgement of intent, and a `Lesson for solo-sdd:`, gets no such line, nor does one a `Held by:` entry covers (next bullet).
- First search `## Lessons`, the rest of that `AGENTS.md` and the `Held by:` entries of its `LESSONS.md`: a lesson an existing line covers refines that line instead of adding one; a lesson a `Held by:` entry covers writes no line and no `Lesson gate:`, and the report gives `Lesson held: <line> -> <check>` with its held line. The section holds at most `solo-sdd config get lessons.max-lines` lines (no `solo-sdd/` tree or no command: 20); one more means a merge in the same edit, also without asking: two or more overlapping lines become one new line that names the cause they share, never their joined text; their old text goes verbatim under the new line's id in `LESSONS.md`.
- Every `## Lessons` line is one sentence of at most 300 characters before an optional link `([full text](LESSONS.md#<id>))`. Its details, examples and dates go under `### <id>` in the project's `LESSONS.md`, created when first needed, and a refinement of a linked line edits both. After any edit of the section no line is longer: a longer line found there is shortened to its cause in the same edit, its old text kept verbatim under its id.
- Work (a change or an edit) that adds a check that runs on every change (a hook, CI or the test suite) and refuses every case a `## Lessons` line names removes that line, keeps its text under its id (created if missing) in `LESSONS.md` with `Held by: <check command or file> — <where it runs>`, and the report gives `Lesson held: <line> -> <check>`; a check that refuses only some cases, or that nothing runs, keeps the line; where edits are forbidden or `lessons.write` is `off`, nothing is removed and no `Lesson held:` is given.
- No `AGENTS.md` in the project: create none; the report gives the lesson as `Lesson (no AGENTS.md): <sentence>`.
- Never write a lesson into the installed global rules (`~/AGENTS.md`, `~/.codex/AGENTS.md`, `~/.claude/CLAUDE.md`); a lesson about the solo-sdd process itself goes only into the report as `Lesson for solo-sdd: <sentence>`.
- The report names every line written or refined in `## Lessons` and its file.
