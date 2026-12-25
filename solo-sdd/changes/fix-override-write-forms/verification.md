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
- Review: a `#` or an apostrophe in a comment, a `$'…'`, a `${x%% #*}` or a heredoc body moves the quotes one reading sees, so a line is read in three ways and a write any of them sees is refused; the price is two false refusals the test pins: `sed -n … ~/.zshrc # -i no`, and a quoted `>& ~/.zshrc` after a comment with an apostrophe.
- Review: a backquoted write inside a single-quoted commit message is refused → left, as the base branch refuses its `>>` form and `tee` reads backquotes the same way. The same for a commit message in a heredoc for `git commit -F -` that names a write, and for `$(grep x ~/.zshrc)` inside a `sed -i` script.
- Left as on the base branch, outside this change: the time of the old `sed` pattern on hundreds of repeated `sed -i` words, of many heredoc markers and of deep `$(` nesting; the refusal of `grep sed -i` on a profile and of a write into `~/.zshrc.bak`.
