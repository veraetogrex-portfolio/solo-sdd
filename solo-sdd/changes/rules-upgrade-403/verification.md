## Live Scenario

Read-only against the real private repository on GitHub Free; nothing there is merged or written.

1. From the bot project folder (its `delivery.require-ci: off`), `python3 <checkout>/global/sdd_pr.py wait https://github.com/veraetogrex-portfolio/kreator-soberis-bot/pull/62 --interval 2` with the code before the fix → `warning: branch rules not read, required checks not checked`, `CI: infra`, `no checks`, code 4 (the base).
2. The same command with the fixed code → `PR #62 … CI: none`, no warning, code 0.
3. After the merge and `python3 sync.py push`, the same command through the deployed `~/.local/bin/sdd-pr.py` → the same as step 2.
4. From this repository's main checkout (a public repository, rulesets readable), `python3 global/sdd_pr.py wait <a merged PR of veraetogrex-portfolio/solo-sdd>` → no rules warning: the readable rules path is unchanged.

## Needs

none

## Fallback

The merge path on the real repository is not run (nothing is merged there); `tests/test_sdd_pr.py` covers `merge` on the fake gh with the same 403 text.

## Result

2026-12-23, branch `change/rules-upgrade-403` from main c1a2466a, `/usr/bin/python3` for the tests.

- Step 1 (base, code of c1a2466a): `warning: branch rules not read, required checks not checked`, `PR #62 … CI: infra`, `no checks`, code 4, 3 min 5 s.
- Task 1.1: `test_ci_optional_with_rulesets_not_in_the_plan` and `test_rulesets_not_in_the_plan_keeps_classic` fail on the old code (the plan 403 gives `infra` and the warning).
- Task 1.2: both pass; `MergeGateSettings` and `RequiredChecks` → 26 tests OK.
- Task 1.3: `tests/run.py --jobs 5 --tier slow` → `files: 42, failed: 0, seconds: 372.0`; after the lesson edit `--affected AGENTS.md LESSONS.md global/sdd_pr.py tests/test_sdd_pr.py …` → `files: 14, failed: 0`; lint prints nothing; `solo-sdd validate --all` → `0 errors`.
- Step 2 (fixed code): `PR #62 https://github.com/veraetogrex-portfolio/kreator-soberis-bot/pull/62 CI: none`, no warning, code 0, 3 min 12 s (the 180 s no-checks limit of the bot project).
- Step 4: `gh api repos/veraetogrex-portfolio/solo-sdd/rules/branches/main` reads (0 rules); `wait …/solo-sdd/pull/142` → `CI: green`, no warning, code 0.

## Not Verified

- `merge` on the real private repository: nothing is merged there; the fake gh test covers it with the same 403 text.

## Decisions Without Owner

- The plan 403 is matched by status and message (`upgrade to github <plan> or make this repository public`, case-insensitive), as `SCAN_OFF` matches the code scanning 403; a 403 with another message, and the same message with another status, stay unread.
- The classic protection of `branches/<branch>` is still read after the plan 403, so a classic required check still counts.
- The change folder and the code go in one PR: the fix is two files and the reproduction is in Why.
