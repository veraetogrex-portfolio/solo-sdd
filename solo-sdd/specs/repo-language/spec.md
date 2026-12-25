# repo-language Specification

## Purpose
The contract words of solo-sdd are English: the AGENTS.md headings and items that scripts read, the lines they print for skills and tests and the role tags; a project with the old Russian words is told how to migrate instead of being ignored silently, and the reply language is checked only when the owner asks for it.

## Requirements

### Requirement: English keyword set
Scripts that read a project's `AGENTS.md` SHALL recognise only the English headings and items listed in scenario «Mapping». Lines that scripts print for skills or tests SHALL use the English words of the same list.

#### Scenario: Mapping
- **WHEN** a script reads or prints a keyword
- **THEN** it uses only: sections `## Working copy`, `## Delivery`, `## Commands`; items `Paths:`, `Prepare:`, `After refresh:`, `Shared:`, `Orchestrators:`, `Orchestrator: solo`, `Mode:`, `Merge:`, `PR title:`, `Deploy:`, `Owner only:`, `Loopback: needed`; the commands table row `Tests`; plan lines `limit:`, `loopback:`, `launch:`, `waiting:`, `together:`; role tags `Review:`, `Implement:`, `Lookup:`; the report field `Needs from you` read by `sdd-eval.py`

#### Scenario: English section is read
- **WHEN** `AGENTS.md` has `## Working copy` with `- Orchestrators: 3`
- **THEN** `sdd-dispatch-plan.py` prints `limit: 3` on its first line

#### Scenario: Plan output words
- **WHEN** a change waits because of the limit
- **THEN** the plan prints a `waiting:` line with the reason `limit`, and no Cyrillic letter

### Requirement: Old keywords are named, not ignored silently
When a script, `solo-sdd config` or `solo-sdd doctor` finds a pre-English heading or item from the migration table in `AGENTS.md`, it SHALL print one line naming the file and the command `solo-sdd migrate-agents`. The old item SHALL NOT take effect.

#### Scenario: Old project
- **WHEN** `AGENTS.md` has the pre-English Working copy heading with the pre-English orchestrator limit item set to 3
- **THEN** the plan uses the default limit 2 and prints a line with the path of `AGENTS.md` and `solo-sdd migrate-agents`

#### Scenario: Old owner-only item
- **WHEN** `AGENTS.md` of the main folder has the pre-English owner-only item and a branch is merged by `sdd-pr.py` or `sdd-dispatch.py land-local`
- **THEN** its paths are not read, and the merge waits for the owner (code 8) with `AGENTS.md (pre-English «Owner only:» item: run solo-sdd migrate-agents)`

#### Scenario: Doctor
- **WHEN** `solo-sdd doctor` runs in such a project
- **THEN** a `warn agents:` line names the old keywords found by their English names and the migrate command

#### Scenario: The config command
- **WHEN** `solo-sdd config get delivery.mode` or `config list` runs in a project whose `AGENTS.md` has the pre-English mode item and whose `solo-sdd/config` does not set the key
- **THEN** stdout is as without the item (the default value; for `list` with its source), stderr has once the line with `AGENTS.md` and `solo-sdd migrate-agents`, and the exit code is 0

### Requirement: AGENTS.md migration
`solo-sdd migrate-agents [folder]` SHALL print a unified diff that renames the pre-English headings and items of the migration table in `<folder>/AGENTS.md` to English and SHALL change the file only with `--write`. Other text SHALL stay byte for byte. A second run SHALL report no changes.

#### Scenario: Dry run and write
- **WHEN** the owner runs `solo-sdd migrate-agents .` and then `solo-sdd migrate-agents . --write`
- **THEN** the first run prints the diff and leaves the file; the second rewrites only the mapped headings and items

#### Scenario: Idempotent
- **WHEN** `migrate-agents --write` runs on an already migrated file
- **THEN** it prints that nothing changed and the file is unchanged

#### Scenario: Table without Cyrillic in the repository
- **WHEN** the migration table is read in the source
- **THEN** its old keywords are `\u` escapes, and the source file contains no Cyrillic letter

### Requirement: Reply language check
The Stop hook SHALL check the language of the final reply only when the reply language (`reply.language` of `solo-sdd/config`, else `SOLO_SDD_REPLY_LANG`) is `ru` or `en`: `ru` rejects a reply with a Cyrillic share under 0.3, `en` rejects a reply with a Latin share under 0.7, both over at least 80 letters outside code, links, paths, `:::writing` blocks and lines starting with `>`. Unset or any other value SHALL mean no check.

#### Scenario: Not set
- **WHEN** `SOLO_SDD_REPLY_LANG` is unset and the reply is in English
- **THEN** the hook does not block the stop

#### Scenario: Owner wants Russian replies
- **WHEN** `SOLO_SDD_REPLY_LANG=ru` and the reply is in English
- **THEN** the hook asks to rewrite the reply in Russian, as before this change

#### Scenario: A draft in a writing block
- **WHEN** the reply language is `ru`, and the reply is two Russian lines and a 300-letter English draft between `:::writing` and `:::`
- **THEN** the hook does not block the stop

#### Scenario: Quoted English lines
- **WHEN** the reply language is `ru`, and the reply quotes 200 English letters in lines starting with `>` and comments them in two Russian lines
- **THEN** the hook does not block the stop

### Requirement: No Cyrillic in the repository
No tracked file SHALL contain a Cyrillic letter (U+0400–U+04FF), with no exceptions. `tests/test_repo_language.py` SHALL fail and name every file and line that does. Data that tests Unicode handling SHALL use non-Cyrillic non-ASCII text.

#### Scenario: New Russian line
- **WHEN** a commit adds a Russian sentence to `skills/spec-next/SKILL.md`
- **THEN** `tests/test_repo_language.py` fails and names the file and line

#### Scenario: Archive and vendor are covered
- **WHEN** a file under `solo-sdd/changes/archive/` or `vendor/` holds a Cyrillic letter
- **THEN** the test fails the same way

#### Scenario: Escapes are not letters
- **WHEN** the migration table of `english-keywords` holds the old keywords as `\u` escapes
- **THEN** the test passes

### Requirement: Requested translation passes
The Stop hook SHALL skip the reply language check when the last message the user wrote in the session holds, ignoring case, `translat` (translate, translation), `in English` or the Russian stem for "English" (angl-) or for "translate" (perevod-, pereved-). Tool results, hook messages, harness messages (another session, a usage-limit continue, an interrupt marker) and earlier user messages SHALL NOT count.

#### Scenario: Translation asked in Russian
- **WHEN** the reply language is `ru`, the last user message is the Russian "translate into English", and the reply is a 400-letter English text
- **THEN** the hook does not block the stop

#### Scenario: An earlier request does not count
- **WHEN** the reply language is `ru`, the translation was asked two user messages ago, the last user message is a Russian question, and the reply is in English
- **THEN** the hook asks to rewrite the reply in Russian

#### Scenario: A tool result is not the user
- **WHEN** the last user-role entry of the transcript is a tool result that holds the word `translate`, and the reply is in English under `ru`
- **THEN** the hook asks to rewrite the reply in Russian

### Requirement: Question window language
The `guard` hook SHALL check an `AskUserQuestion` call with the reply language check on its questions, option labels and option descriptions taken together; a mismatch SHALL deny the call with a line asking to rewrite the questions and options in that language. The reply language off, under 80 letters or an input it cannot read SHALL let the call through; an internal error is logged (fail-open).

#### Scenario: An English window for a Russian owner
- **WHEN** the reply language is `ru` and the window asks "Roll out the change to the agent folders now?" with the options "Yes, roll out" and "Not now" and English descriptions, over 80 letters in all
- **THEN** the call is denied and the reason asks to rewrite the questions and options in Russian

#### Scenario: A Russian window
- **WHEN** the reply language is `ru` and the questions and options are in Russian with a file path in backquotes
- **THEN** the call passes

#### Scenario: The check is off
- **WHEN** `reply.language` is `off` and `SOLO_SDD_REPLY_LANG` is unset
- **THEN** an English window passes

#### Scenario: A broken input
- **WHEN** the `questions` field of the call is a string, not a list
- **THEN** the call passes and no exception leaves the hook

#### Scenario: A translation request does not open the window
- **WHEN** the reply language is `ru`, the last user message asks to translate into English, and the window is in English
- **THEN** the call is denied: the questions stay in the owner's language

### Requirement: Question guard registration
`solo-sdd install --hooks` SHALL put `AskUserQuestion` into the matcher of the `guard` entry of `PreToolUse` exactly once, keeping the tools already there; a repeated install SHALL change nothing.

#### Scenario: A repeated install
- **WHEN** `solo-sdd install --hooks` runs twice on settings without `AskUserQuestion` in the matcher
- **THEN** the `guard` matcher holds `AskUserQuestion` once and still holds `SubagentHandback` once
