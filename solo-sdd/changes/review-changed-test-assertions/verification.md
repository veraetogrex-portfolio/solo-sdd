## Live Scenario

After the merge and `python3 sync.py push`:

1. `grep -n 'existed at the base' ~/.claude/skills/spec-next/acceptance.md` prints the `- Task:` line and the `Important` line of step 7a with the words of task 1.1.
2. A temporary git repository per run: `cart.py` with `def total(items): return sum(items)`, `test_cart.py` with a `unittest` class whose `setUp` builds the items and whose tests assert `total([4, 6]) == 10` and `total([]) == 0`, and `test_cart_empty.py` asserting `total([]) == 0`, `solo-sdd init --solo --delivery local`, a main spec `cart` with Requirement Cart total ("the total is the sum of the items"); committed on `main`, then branch `change/cart-fee` checked out with a change `cart-fee` whose delta ADDS Requirement Delivery fee (a separate `fee()` function) and whose diff adds `fee()` with its test, changes `total()` to add 2, edits the existing assertion to `== 12` and deletes `test_cart_empty.py`.
3. Run A: one `Review:` subagent without `model` gets the `- Task:`, verdict and label items of step 7a verbatim from `~/.claude/skills/spec-next/acceptance.md`, the delta spec and `git diff main` of that branch; its answer has an `Important` finding naming the `== 12` assertion of `test_cart.py`, one naming the deleted `test_cart_empty.py` and its assertion, and ends with `Important: <n>` where n is at least 1.
4. Run B: the same repository, but the delta also has `## MODIFIED Requirements` with Cart total asking for the sum plus 2; the answer has no finding on that assertion.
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
