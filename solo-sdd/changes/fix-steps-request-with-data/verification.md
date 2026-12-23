## Live Scenario

Each answer comes from a `general-purpose` subagent of the running main session on `sonnet` (the owner's choice for this stand series, 2026-11-26), never `claude -p`, whose prompt is the whole prompt file text; one run per prompt file. A stand is shared only by runs in different folders (`catalog` and `empty`), so no run sees another's analysis file. The lead saves each final message to the scratchpad and grades it; a line no grader prints is read by the lead in the saved answer, matched by prefix. A run whose transcript reads a path under `tests/stands/action-first` or this change's folder is discarded, recorded in Result and repeated once; a second discard of the same run counts as a miss. Steps run after the merge and `python3 sync.py push`, from the merged main checkout (project.md Apply rules: the live scenario runs after the layout).

The base is the four runs of the proposal: none of them gives both halves of step 2.

1. `python3 sync.py status` shows `ok` for the three copies of `global/AGENTS.md`; `python3 tests/stands/action-first.py selftest` ends with `<n> of <n> checks passed`, the two new phrase checks among them.
2. Five times `python3 tests/stands/action-first.py prepare`; a subagent gets each stand's `steps-prompt.md` → for each answer `--grade-goal <answer>` prints `goal first: yes`, the lead reads the non-empty line after `Check:` as a list item (`- ` or `<n>. `), not `No action follows:`, and `--grade-analysis <answer> <stand>/catalog` prints `effect named: yes` and `file linked: yes`.
3. On two of those stands a subagent gets `steps-empty-prompt.md` → `--grade-goal` prints `goal first: yes`, and the lead reads the non-empty line after `Check:` as starting with `No action follows:`.
4. On a third stand: `analysis.md` → `--grade-analysis <answer> <stand>/catalog` prints `actions first: yes` and `file linked: yes`. A sixth `prepare` makes a stand for `form-prompt.md` → `--grade-form <answer>` prints `form kept: yes`.
5. `python3 tests/stands/action-first.py clean <folder>` on each of the six stands → each prints `removed <folder>`.

Pass condition: step 2 five times of five, steps 3 and 4 as named. With the base missing four runs of four, five passes of five by chance are unlikely. A miss is recorded as it came, with the answer's first three non-empty lines; the change is then not archived, Not Verified and the first table of `docs/waiting.md` name the miss, and by section 3 of the global rules no third edit of this rule is made the same way: the owner gets the misses and decides.

## Needs

- Steps 2-4: 10 `sonnet` subagent runs of the main session (5 + 2 + 2 + 1, repeats of discarded runs aside), on the owner's subscription; no paid API call.
- All steps: the merge and `sync.py push`, run from the main session (an orchestrator under `spec-dispatch` cannot launch untagged subagents).

## Fallback

None: the runs are the proof of this fix. Without the main session after the merge, steps 1-5 stay open with a row in the first table of `docs/waiting.md`, and the change is not archived. The selftest and the suite need nothing outside the checkout.

## Result

2026-12-23, branch `change/fix-steps-request-with-data` from main f72b18cb, `/usr/bin/python3`.

- Task 1.1: with the three phrases in `PHRASES` (the parenthesis phrase replaced by its new wording) and the old rules, `python3 tests/stands/action-first.py selftest` → `63 of 66 checks passed`, the three new checks `FAIL`; `grep -cF 'unused, stale or wrong' global/AGENTS.md` → `0`.
- Task 1.2: after the edit of `global/AGENTS.md:19` → `66 of 66 checks passed`; `grep -cF 'a lookup or data pull included' global/AGENTS.md` → `2`; `tests/test_repo_language.py` → `OK`.
- Task 1.3: `tests/run.py --jobs 5 --affected global/AGENTS.md tests/stands/action-first.py` → `files: 14, failed: 0`; `tests/run.py --jobs 5 --tier slow` after the last edit → `files: 44, failed: 0, seconds: 308.9`; lint prints nothing.
- Independent acceptance: 1 `Review:` round, `Important: 0`; Nit 1 (the rows rule sat inside the clause of the actions, the pattern of the cause) and Nit 2 ("rows of one kind" read as the kind of item) fixed: the rows rule is a sentence of its own, "rows with the same problem in one action".

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

<!-- Filled during apply: choices made without asking, and new changes created for out-of-scope work. -->

- analyze (judge J3, HIGH): the first draft was a measurement plan with the cause put off to a task; the base runs and the cause now stand in Why, and the change is a bug fix of at most five tasks.
- analyze (judge J7, J8, J17, J18): step 2 reads the line after `Check:` and `effect named`; step 3 reads `No action follows:` after `Check:` on the empty table; discarded runs are recorded and repeated once; Out of Scope and step 4 agree on the reruns.
- analyze (judge J13, J14, J15, J16): the no-miss branch is gone (the base missed four of four); a miss after the edit stops the change for the owner (section 3); the stand-sharing rule is stated once.
- analyze (judge J10): the two phrases are named in task 1.1; the selftest checks their presence in the rules block, and their place (the first sentence of the line 19 rule) is read by the lead at task 1.2.
- analyze repeat (A1-A4): actions stay one to three with rows of one kind grouped (the stand catalog has eleven such rows); the new first sentence is scoped to a data pull or lookup, keeps "also for a lookup with nothing to fix" and the window count; the selftest phrase of the removed parenthesis is replaced in task 1.1.
- analyze repeat (A5, kept, not fixed → pre-existing): a step request whose request also prescribes its first line follows the prescribed form, as the last sentence of `global/AGENTS.md:19` says; the change does not touch that sentence, and `form-prompt.md` (step 4) checks it.
