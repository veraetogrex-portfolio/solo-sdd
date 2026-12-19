## Live Scenario

The real `doctor` of the branch on the owner's machine, with solo-sdd hooks connected (`solo-sdd status` lists them); no file under `~` changes, nothing is installed.

1. `env -u CLAUDE_CONFIG_DIR python3 -m solo_sdd doctor; echo "code $?"` prints `ok claude-config-dir: ~/.claude`; its exit code is the baseline for step 4.
2. `CLAUDE_CONFIG_DIR="$HOME/.claude" python3 -m solo_sdd doctor | grep claude-config-dir` prints a line starting with `ok claude-config-dir:`.
3. `ln -s "$HOME/.claude" "${TMPDIR:-/tmp}/cc-link"; CLAUDE_CONFIG_DIR="${TMPDIR:-/tmp}/cc-link" python3 -m solo_sdd doctor | grep claude-config-dir` prints a line starting with `ok claude-config-dir:`; the link is removed after.
4. `CLAUDE_CONFIG_DIR=/tmp/cc-alt python3 -m solo_sdd doctor; echo "code $?"` prints `fail claude-config-dir: CLAUDE_CONFIG_DIR=/tmp/cc-alt: …` naming `~/.claude/settings.json` and `~/.claude/CLAUDE.md`, and `code 1`; the other lines are the same as in step 1, so the code comes from this line when step 1 gave `code 0`.
5. `CLAUDE_CONFIG_DIR='~/.claude' python3 -m solo_sdd doctor | grep claude-config-dir` prints a `fail` line holding `CLAUDE_CONFIG_DIR=~/.claude` and `~ is not expanded`.
6. `shasum ~/.claude/settings.json` before step 1 and after step 5 print the same hash.

## Needs

none

## Fallback

none needed: every step runs locally. Without connected hooks on the machine, step 4 prints `warn` and `code 0`, and the `fail` case is proven by its row in `tests/test_cli.py`.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

<!-- Filled during apply: choices made without asking, and new changes created for out-of-scope work. -->
- An empty `CLAUDE_CONFIG_DIR` counts as unset: no source read says what Claude Code does with an empty value; the usual reading of an empty path variable is "not set".
- The line names the Claude Code version (2.1.348) for the instructions file and does not run `claude --version`: `doctor` stays off subprocess calls for this check; on an older Claude Code the hooks are still not loaded, which alone is the `fail`.
- The `hooks`, `process guard` and `sandbox read` rows stay unchanged and keep reading `~/.claude/settings.json`; the new line is the signal next to them.
- spec-analyze (independent subagent, 2026-12-19): H1 run row proved nothing because other rows fail in a temporary home → `rows` patched to the new line, exit 1 and 0 both asserted; H2 invariant without a property test → task 1.2; M1-M7, L1-L3 taken into the artifacts.
