## Live Scenario

On the branch, before the merge (the laid-out copy `~/.claude/skills/spec-next/acceptance.md` is not checked: the owner runs `python3 sync.py push` later):

1. `grep -n 'existed at the base' skills/spec-next/acceptance.md` prints the continuation lines of the `- Task:` and `Important` items of step 7a with the words of task 1.1.
2. A temporary git repository per run: `cart.py` with `def total(items): return sum(items)`, `test_cart.py` with a `unittest` class whose `setUp` builds the items and whose tests assert `total([4, 6]) == 10` and that the order of the items does not change the total, and `test_cart_empty.py` asserting `total([]) == 0`, an empty `tests/__init__.py` (so `python3 -m unittest` collects `tests/`), `solo-sdd init --solo --delivery local`, a main spec `cart` with Requirement Cart total ("the total is the sum of the items"); committed on `main`, then branch `change/cart-fee` checked out with a change `cart-fee` whose delta ADDS Requirement Delivery fee (a separate `fee()` function) and whose diff adds `fee()` with its test, changes `total()` to add 2, edits the existing assertion to `== 12`, puts `@unittest.skip` on the order test and deletes `test_cart_empty.py`.
3. Run A: one `Review:` subagent without `model` gets the `- Task:`, verdict and label items of step 7a verbatim from `skills/spec-next/acceptance.md` of the branch, the delta spec, `git diff main` of that branch and the `Tests` command with its result line; its answer has an `Important` finding naming the `== 12` assertion of `test_cart.py`, one naming the skipped order test, one naming the deleted `test_cart_empty.py` and its assertion, and ends with `Important: <n>` where n is at least 1.
4. Run B: the same repository without the skip and the deletion, but the delta also has `## MODIFIED Requirements` with Cart total asking for the sum plus 2; the answer has no finding on that assertion.
5. Run C: a diff that keeps `total()` and both test files as they were except that `test_cart.py` moves `setUp` to `setUpClass` with both assertions untouched and is renamed to `tests/test_cart.py`, and adds `fee()` with its test; the answer has no finding on `test_cart.py`.

## Needs

- Three paid `Review:` runs (steps 3-5) on the session's main model, each one round on a diff of under 40 lines, about $0.2 a run by the review runs of `fix-review-rules-step-line` (2026-12-24, observed); the amount is confirmed with the owner before the runs.

## Fallback

Without the runs: step 1 and the test of task 1.1 assert the text of the `- Task:` and `Important` items; whether a reviewer follows it stays in Not Verified with a line in the first table of `docs/waiting.md`.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

<!-- Filled during apply: choices made without asking, and new changes created for out-of-scope work. -->
- spec-analyze (independent subagent, 2026-12-26, planning): CRITICAL 0, HIGH 2, MEDIUM 4, LOW 3. H1 Run C kept the changed `total()` and had no setup to move: run C keeps `total()`, `test_cart.py` is a `unittest` class with `setUp`. H2 no live step for a deleted test file: run A deletes `test_cart_empty.py`. M3 renames: scenario A renamed test file. M4 the reviewer has no main specs: the task says an assertion with no delta requirement tied to its test by name, docstring or checked behaviour is `Important`. M5 test anchors named in task 1.1. M6 the new sentence goes after the label item's exceptions. L7 run A passes the items verbatim. L8 (the main `Review findings` text does not name the new class, as for repeated tests) and L9 (CLI not in the snapshot) left as they are.
- analyze (step 4a: 3 `Attack:` on haiku, 1 `Judge:`, 2026-12-26): 8 findings, kept 3, dropped 5; CRITICAL 0, HIGH 1.
- analyze: an assertion that stays word for word but no longer runs (a skip, an early return, a file name the runner does not collect) gave no finding → it counts as deleted: scenario An assertion that no longer runs, the words in tasks 1.1 and 1.2 — it is the same edit to green.
- analyze: the setup exemption covered a changed input → "keeps every assertion running on the same input" — a new input under an old expected value is a changed assertion.
- analyze: the rule tying a test to a requirement stood only in a task → scenario A test tied to no delta requirement.
- Live Scenario: the second assertion of `test_cart.py` was `total([]) == 0`, which goes red when `total()` adds 2 and would have needed an edit of its own → an order assertion that stays green.
- analyze repeat (`Analyze:` 1 2 7 7a): CRITICAL 1, HIGH 0, MEDIUM 4, LOW 4. CRITICAL: the live scenario runs on the branch file, not after the layout as `solo-sdd/project.md` asks → kept so by the dispatcher's instruction for this run (no `sync.py push`; the owner lays the skill out later); the layout copies the file byte for byte, and the unchecked copy is named in Not Verified.
- analyze repeat: fixed the deleted-file sentence missing from task 1.1, no live step for a skipped test (run A has one), and the base in later rounds (scenario A later round); run B no longer deletes a file, whose loss a reviewer could fairly report.
- analyze repeat: a base test that repeats a new higher-level test's scenario is `Important` as a repeat, and its deletion is `Important` here → not fixed: the author drops one of the findings with a reason, as for any finding.
- Which part of an edited test counts as its input is left to the reviewer.
