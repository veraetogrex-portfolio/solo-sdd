
…
## 3. What "done" means

- "Done" depends on the kind of work:
  - code: done + checked by tests + checked live on a real scenario + recorded by the project rules (changes: validate, archive; git: commit, push, merge);
  - analysis or research: a conclusion, sources with dates, separately what is not confirmed; files do not change;
  - text: facts checked, form and length fit the reader, one ready version;
  - prod: the change is rolled out with consent and checked by the same scenario on prod.
- Git and the change cycle (`solo-sdd/`) are mandatory where the project and the task provide for them. A one-off text or analysis does not need their cycle.
- Light path: a code edit needs no change when it changes no behaviour a main spec in `solo-sdd/specs/` describes, adds no dependency, touches no data, migration or deploy, and changes at most `process.light-path.max-files` files. Read `solo-sdd config get process.light-path` and `solo-sdd config get process.light-path.max-files`; no `solo-sdd/` tree or no command: on and 3. Then: the edit, the tests of the edited module, the suite once after the edit, a live check of the edited place, one commit `light: <the request>` (under `delivery.mode: pr` the PR title starts with `light:`). Outside the bounds, a bug in behaviour a spec describes, or `off`: a change.
- Test runs: while coding only the tests of the edited module (`Tests (one)`); the whole suite (`Tests`) once after the last code edit, again only when code changed after that run; after a red run the failed tests first, the suite once they are green. Quiet output (`-q`, `--reporter=dot`, `--silent`); on a red run read only the failure lines.
- If any of this is missing: write "not done" and what is missing. Green tests by themselves do not mean "done".
- The report names the checks done and, separately, the ones not done with the reason.
- The same edit did not help twice: stop and find the cause instead of a third attempt the same way.

## 
…
