## Live Scenario

1. `/usr/bin/python3 tests/stands/override-write-forms.py`: the real hook by its entry point (`work_hooks.py guard`, a PreToolUse JSON on stdin) in a temporary home refuses every form of the scenarios Sed scripts with shell signs and Redirections into odd paths and passes those of Sed that writes no carrier file; no form is run in a shell. On the pinned base 430a8ad the forms task 1.1 names as failing pass. The last line is `<n> of <n> checks passed`.

## Needs

none

## Fallback

none

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- The forms are tested as strings given to the hook, never run in a shell.
- analyze: whether zsh `>!` and `>>!` belong to the redirections → they do, named in the requirement and its scenario — zsh is the owner's shell and they write as `>|` does.
- analyze: which rows fail before the fix → named in task 1.1 — some redirections of the scenario are refused already.
- The old patterns stay beside the readers: they also see a plain form inside a quoted text, and no form refused before passes now. Their path part no longer runs over `>`, which made a run of `>` quadratic.
- Review: `sed` after a comment with an apostrophe and a `$'…'` script are read too, by dropping comments and rewriting `$'…'` before the words are split — the redirections got the same reading in place of a second pass with quotes ignored, which refused quoted text in a commit message.
- Left as on the base branch, outside this change: the time of the old `sed` pattern on hundreds of repeated `sed -i` words, of many heredoc markers and of deep `$(` nesting; the refusal of `grep sed -i` on a profile and of a write into `~/.zshrc.bak`.
