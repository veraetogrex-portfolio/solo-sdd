#!/usr/bin/env python3
"""README.md and SOURCES.md: requirements Own features first, Short README, Skills listed, Sources are shipped third-party files
and Line length."""
import json, os, re, subprocess, tempfile, unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QUICK = "## Quick start"
QUICK_MUST = ("pip install", "solo-sdd install --hooks", "solo-sdd init", "/project-init", "/spec-plan", "/spec-next")
OTHERS = re.compile(r"gsd|spec kit|spec-kit|kiro", re.I)
BLOB = "https://github.com/veraetogrex-portfolio/solo-sdd/blob/main/"


def read(rel):
    with open(os.path.join(REPO, rel), encoding="utf-8") as f:
        return f.read()


def readme_errors(text):
    """Errors of README text by Own features first; each names the line."""
    lines = text.splitlines()
    errors = []
    heads = [n for n, l in enumerate(lines, 1) if l.startswith("## ")]
    intro = "\n".join(lines[1:heads[0] - 1] if heads else lines[1:]).strip()
    sentences = len(re.findall(r"[.!?](?:\s|$)", intro))
    if not lines or lines[0] != "# solo-sdd" or not 1 <= sentences <= 2:
        errors.append("intro: `# solo-sdd` and at most two sentences before the first section, found %d" % sentences)
    quick = next((n for n, l in enumerate(lines, 1) if l == QUICK), None)
    if quick is None or quick >= 40 or heads[0] != quick:
        errors.append("quick start: the first section, heading before line 40, found at %s" % quick)
    else:
        body = "\n".join(lines[quick:]).split("\n## ", 1)[0]
        errors += ["quick start: no `%s`" % m for m in QUICK_MUST if m not in body]
    for n, line in enumerate(lines, 1):
        if OTHERS.search(line):
            errors.append("line %d names another tool: %s" % (n, line.strip()[:80]))
        if "OpenSpec" in line:
            errors.append("line %d names OpenSpec, which docs/migrate.md holds" % n)
    return errors


LIMIT_BYTES = 12000
SECTIONS = ("## Update and uninstall", "## Docs", "## Contributing", "## License")


def tracked(pattern, root=REPO):
    run = subprocess.run(["git", "ls-files", "-z", "--", pattern], cwd=root, capture_output=True, check=True,
                         stdin=subprocess.DEVNULL)
    return [f for f in run.stdout.decode("utf-8").split("\0") if f]


def section(text, heading):
    """The body of a `## ` section up to the next one, empty when there is none."""
    parts = ("\n" + text).split("\n%s\n" % heading, 1)
    return parts[1].split("\n## ", 1)[0] if len(parts) == 2 else ""


def short_errors(text, docs):
    """Errors of README text by Short README: the size, the sections and a Docs link to every tracked docs file."""
    errors = []
    size = len(text.encode("utf-8"))
    if size > LIMIT_BYTES:
        errors.append("README.md is %d bytes, over %d" % (size, LIMIT_BYTES))
    lines = text.splitlines()
    errors += ["no section %s" % h for h in SECTIONS if h not in lines]
    links = section(text, "## Docs")
    errors += ["Docs does not link %s" % d for d in docs if "(%s%s)" % (BLOB, d) not in links]
    return errors


def skills_errors(text, skills):
    """Errors of README text by Skills listed: every shipped skill once in the Skills section, no other."""
    named = re.findall(r"`/?([a-z][a-z0-9-]*)`", section(text, "## Skills"))
    errors = ["Skills does not name %s" % s for s in sorted(skills) if s not in named]
    errors += ["Skills names %s, which targets.json does not ship" % s for s in sorted(set(named) - set(skills))]
    errors += ["Skills names %s %d times" % (s, named.count(s)) for s in sorted(set(named)) if named.count(s) > 1]
    return errors


def vendor_copies(root=REPO):
    """{folder: (version, license)} of every pinned copy under integrations/, from its VERSION and LICENSE."""
    out = {}
    base = os.path.join(root, "integrations")
    for name in sorted(os.listdir(base)):
        d = os.path.join(base, name)
        if os.path.isdir(d):
            version = open(os.path.join(d, "VERSION"), encoding="utf-8").readline().split()[0]
            lic = open(os.path.join(d, "LICENSE"), encoding="utf-8").readline().split()[0]
            out["integrations/%s/" % name] = (version, lic)
    return out


def sources_errors(text, copies):
    """Errors of SOURCES text by Sources are shipped third-party files."""
    errors = []
    sections = ["## " + s for s in text.split("\n## ")[1:]]
    if len(sections) != len(copies):
        errors.append("%d sections for %d pinned copies" % (len(sections), len(copies)))
    for folder, (version, lic) in copies.items():
        own = [s for s in sections if folder in s]
        if len(own) != 1:
            errors.append("%s: %d sections name it" % (folder, len(own)))
            continue
        short = version[:7] if re.fullmatch(r"[0-9a-f]{40}", version) else version
        if short not in own[0] or lic not in own[0]:
            errors.append("%s: no version %s or license %s" % (folder, short, lic))
        if len(set(re.findall(r"\]\((https?://[^)]+)\)", own[0]))) != 1:
            errors.append("%s: one origin link expected" % folder)
    for n, line in enumerate(text.splitlines(), 1):
        if OTHERS.search(line) or "openspec" in line.lower():
            errors.append("line %d names another project: %s" % (n, line.strip()[:80]))
    return errors


class OwnFeaturesFirst(unittest.TestCase):
    """Requirement: Own features first."""

    def test_readme(self):
        errors = readme_errors(read("README.md"))
        self.assertEqual(errors, [], "\n".join(errors))

    def test_quick_start_position(self):
        """Scenario: Quick start position. A quick start after line 40 or a GSD line fails."""
        late = "# solo-sdd\n\nOne sentence.\n\n" + "\n" * 40 + QUICK + "\n" + " ".join(QUICK_MUST) + "\n"
        self.assertTrue(any("quick start" in e for e in readme_errors(late)))
        gsd = "# solo-sdd\n\nOne.\n\n" + QUICK + "\n" + " ".join(QUICK_MUST) + "\nUnlike GSD Core.\n"
        self.assertEqual(readme_errors(gsd), ["line 7 names another tool: Unlike GSD Core."])

    def test_openspec_only_in_move_document(self):
        """Scenario: OpenSpec only in the move document. Any README line naming it fails with its number."""
        head = "# solo-sdd\n\nOne.\n\n" + QUICK + "\n" + " ".join(QUICK_MUST) + "\n"
        self.assertEqual(readme_errors(head + "## Docs\nMoving from an `openspec/` tree: `solo-sdd import openspec`.\n"), [])
        self.assertEqual(readme_errors(head + "## Moving from OpenSpec\nx\n"),
                         ["line 7 names OpenSpec, which docs/migrate.md holds"])

    def test_quick_start_without_hooks(self):
        quick = "# solo-sdd\n\nOne.\n\n" + QUICK + "\n" + " ".join(QUICK_MUST).replace(" --hooks", "") + "\n"
        self.assertEqual(readme_errors(quick), ["quick start: no `solo-sdd install --hooks`"])


GOOD_SHORT = "## Update and uninstall\n## Docs\n[a](%sdocs/a.md)\n## Contributing\n## License\n" % BLOB


class ShortReadme(unittest.TestCase):
    """Requirement: Short README."""

    def test_readme(self):
        errors = short_errors(read("README.md"), tracked("docs/*.md"))
        self.assertEqual(errors, [], "\n".join(errors))

    def test_a_grown_readme(self):
        good = GOOD_SHORT
        self.assertEqual(short_errors(good, ["docs/a.md"]), [])
        grown = good + "x" * LIMIT_BYTES
        self.assertEqual(short_errors(grown, ["docs/a.md"]), ["README.md is %d bytes, over %d" % (len(grown), LIMIT_BYTES)])

    def test_an_unlinked_document(self):
        text = GOOD_SHORT
        self.assertEqual(short_errors(text, ["docs/a.md", "docs/x.md"]), ["Docs does not link docs/x.md"])
        self.assertEqual(short_errors(text.replace("## License", "## Licence"), ["docs/a.md"]), ["no section ## License"])


class SkillsListed(unittest.TestCase):
    """Requirement: Skills listed."""

    def test_readme(self):
        with open(os.path.join(REPO, "targets.json"), encoding="utf-8") as f:
            skills = json.load(f)["skills"]
        errors = skills_errors(read("README.md"), skills)
        self.assertEqual(errors, [], "\n".join(errors))

    def test_rows(self):
        text = "# x\n\n## Skills\n\n| Plan | `/spec-plan`, `spec-next` |\n\n## Docs\n`old-skill`\n"
        for skills, want in ((["spec-plan", "spec-next"], []),
                             (["spec-plan", "spec-next", "new-skill"], ["Skills does not name new-skill"]),
                             (["spec-plan"], ["Skills names spec-next, which targets.json does not ship"])):
            self.assertEqual(skills_errors(text, skills), want, skills)
        twice = text.replace("`spec-next` |", "`spec-next`, `spec-next` |")
        self.assertEqual(skills_errors(twice, ["spec-plan", "spec-next"]), ["Skills names spec-next 2 times"])

    def test_three_sentences_fail(self):
        self.assertTrue(readme_errors("# solo-sdd\n\nA. B. C.\n\n" + QUICK + "\n" + " ".join(QUICK_MUST) + "\n"))



def relative_file_links(text):
    """Link targets that are neither an address nor a heading of the same file: they break on the PyPI and npm pages."""
    return [link for link in re.findall(r"\]\(([^)\s]+)\)", text) if "://" not in link and not link.startswith("#")]


def broken_links(rel, text=None):
    """Relative links of a Markdown file that point to no file and in-page anchors that match no heading."""
    text = read(rel) if text is None else text
    anchors = {re.sub(r"[^\w\- ]", "", h.strip().lower()).replace(" ", "-")
               for h in re.findall(r"^#+ (.+)$", text, re.M)}
    bad = []
    for link in re.findall(r"\]\(([^)\s]+)\)", text):
        base = os.path.dirname(rel)
        if link.startswith(BLOB):
            link, base = link[len(BLOB):], ""
        elif "://" in link:
            continue
        path, _, anchor = link.partition("#")
        if path and not os.path.exists(os.path.join(REPO, base, path)):
            bad.append(link)
        elif not path and anchor not in anchors:
            bad.append(link)
    return bad


NEXT, DISPATCH = "skills/spec-next/SKILL.md", "skills/spec-dispatch/SKILL.md"
ACCEPT, CLOSE, MERGE = "skills/spec-next/acceptance.md", "skills/spec-next/closing.md", "skills/spec-dispatch/merge.md"
SHIP, RULES, ALGO = "skills/ship/SKILL.md", "global/AGENTS.md", "ALGORITHM.md"
LEGACY = "The project has `openspec/` and no `solo-sdd/`: stop before any change work"
FAILED_CALL = "After any other failed call this step stops and the report quotes the command's error"
# The first cell of a row of docs/stop-conditions.md -> each file the row names -> words of that file that state the
# condition itself, never the pointer of a SKILL.md to its step file; a row that joins several has a tuple.
STOPS = {
    "One run, one change": {NEXT: "**Stop.** Do not start the next change."},
    "Review: at most `process.review-rounds`, default 5": {
        ACCEPT: 'an open `Important` after the last round means the findings and "reconsider the approach" in `Not Verified`',
        ALGO: "there is no second extra round"},
    "Reviewer failure": {ACCEPT: "a second failure in the same round puts the requirements without a verdict into `Not Verified`",
                         ALGO: "two reviewer failures in one round means `Not Verified`, no archive"},
    "The same edit did not help twice": {
        RULES: "The same edit did not help twice: stop and find the cause instead of a third attempt the same way.",
        "skills/relay/SKILL.md": "The same edit did not help twice: stop and look for the cause."},
    "A running service: the second edit did not help": {
        "skills/debug-profile/SKILL.md": "A third edit the same way is forbidden.",
        ALGO: "After two failed edits, stop and analyse"},
    "The live scenario failed, no allowed Fallback": {
        ALGO: "If the mandatory live scenario did not pass and there is no allowed Fallback, there is no archive",
        CLOSE: "If the mandatory live scenario or a fallback allowed by the rules did not pass, do not archive"},
    "Open CRITICAL or HIGH findings of `spec-analyze`, or a dependency from `Depends On` not archived": {
        ALGO: "no open CRITICAL and HIGH; everything from `Depends On` is archived. Otherwise the change is not ready",
        "skills/spec-analyze/SKILL.md": "Do not bypass an unarchived dependency: the change is not ready",
        NEXT: "an unarchived dependency: do not choose another change: remove `CLAIM` and hand back `STATUS: not_ready`"},
    "The change has another agent's `CLAIM` or a `WAITING`": {
        ALGO: "A change with a `CLAIM` file (taken by another agent) or `WAITING` is skipped.",
        NEXT: "Skip a change whose folder has a `CLAIM` from another agent or `WAITING`",
        RULES: "If either is there, take another.",
        "global/work_hooks.py": "is taken by another agent: CLAIM"},
    "The dispatcher's worktree misses something": {NEXT: "Something is missing: `STATUS: blocked` with what is missing."},
    "The session ends with work left": {"global/work_hooks.py": (
        "has uncommitted edits of this session", "every task is checked but it is not archived", "is open and not merged",
        "apply to this session's edits and no run is recorded for the", "the CLAIM of change %s is still in the main folder",
        "but the session had no browser check", "The final reply is not in %s.")},
    "Interface Hard Gate FAIL": {
        "skills/ui-check/SKILL.md": "Any Hard Gate FAIL means the interface is not ready: a fix, one repeat, then the FAIL stays"},
    "A codebase map file missing or empty": {
        "skills/project-init/SKILL.md": "its subagent runs once more; still missing or empty: the report names the file as not written"},
    "A change grows past 10 tasks": {ALGO: "If it comes out bigger, it is several changes linked through `Depends On`."},
    "Orchestrators at once": {"global/sdd_dispatch_plan.py": '"dispatch.limit": ("int", None, "2", None)'},
    "Subagent depth below 2": {DISPATCH: "an orchestrator cannot launch the reviewer and search: launch nobody"},
    "An orchestrator status does not match the checks": {DISPATCH: (
        'Code 1 or 2 again: the change is "not ready"', "Continuing is possible only by the user's decision")},
    "The dispatcher's returns": {MERGE: (
        'A repeated conflict in the same files as last time, or the third for the change: "not merged: conflict"',
        'A repeated `red` means "not merged: CI"', 'a repeated one means "not merged: CI (infrastructure)"',
        'A repeated `codeql` means "not merged: CodeQL"', "The return for a build failure is one per change on all paths",
        "`land` is repeated once")},
    "Main is red after a merge, the main folder is not clean, or the branch touches an owner-only path": {
        MERGE: ("`main red: <command>`: do not launch or merge new changes, ask the user", '"not merged: main folder not clean"',
                "the branch touches, or the transfer would carry, a path of `solo-sdd config get delivery.owner-only`")},
    "The CI wait": {"global/sdd_pr.py": (
        'print(head + ("red" if test else "infra"))',
        'if verdict == "stuck" or elapsed >= timeout or no_rows_end: print(head + "infra")')},
    "A paid call, deleting or overwriting data, an action on prod": {
        ALGO: "Asking is allowed only before three things: a paid call, deleting or overwriting data, an action on prod.",
        RULES: "Ask only before: paid requests, deleting or overwriting data, actions on prod.",
        SHIP: "If it is a prod rollout, stop before this push or merge and ask"},
    "A secret in the diff": {SHIP: "Found a secret in the diff: stop and say so."},
    "A blocker without a workaround": {
        ALGO: "No workaround: what is unchecked goes into `verification.md`",
        RULES: "No workaround: record what stayed unchecked and what is needed for it"},
    "`agent-quality`": {"skills/agent-quality/SKILL.md": "the number of calls, the model, the amount, the stop condition"},
    "An enabled `gate` integration FAILs": {
        SHIP: "Code 1 (a `gate` FAIL) stops before the commit", NEXT: "Code 1 (a `gate` FAIL) holds the step as a red test does",
        ALGO: "a `gate` FAIL stops before the commit"},
    "A project with `openspec/` and no `solo-sdd/`": {
        NEXT: LEGACY, "skills/spec-plan/SKILL.md": LEGACY,
        "skills/spec-analyze/SKILL.md": "the project has `openspec/` and no `solo-sdd/`: stop before any change work",
        "skills/spec-dispatch/preparation.md": "`MAIN` has `openspec/` and no `solo-sdd/`: stop before any change work, launch nobody",
        ALGO: "a project with `openspec/` and no `solo-sdd/` stops here"},
    "The outside fact check: two passes": {
        RULES: "a second `Check:` pass gets only the fixed lines and there is no third",
        "skills/evidence-research/SKILL.md": "a second `Check:` pass gets only the fixed lines, and there is no third"},
    "The dispatcher cannot start: a needed loopback is blocked, or `solo-sdd/config` is broken": {
        DISPATCH: ("its tests need local sockets: launch nobody",
                   "a broken `solo-sdd/config` gives exit 1 with `solo-sdd/config:<line>` and the reason: the user fixes it, launch")},
    "`solo-sdd config get` fails for a reason other than no command or no tree": {
        "skills/spec-plan/SKILL.md": FAILED_CALL, "skills/spec-plan/creation.md": FAILED_CALL,
        "skills/ui-check/SKILL.md": FAILED_CALL,
        "skills/project-init/SKILL.md": "After any other failed call of `config get` this step stops"},
    "The count of light commits of `spec-plan` fails": {
        "skills/spec-plan/SKILL.md": "When the count command fails, planning stops: the report quotes its error and no change is created."},
    "A change is not issued by the plan, or its worktree cannot be made or prepared": {
        DISPATCH: ("Exactly the changes from the `launch:` line", 'the report says "not launched: worktree" with the error',
                   'the report says "not launched: worktree preparation"')},
    "`delivery.mode` `pr`: the main branch changed a planned change folder since the fork": {
        "skills/spec-plan/plan-commit.md": "a folder that `origin/<main branch>` changed since the fork point (`git diff --quiet "
                                           "HEAD...origin/<main branch> -- <folder>` exits 1) stops the step here"},
    "The target of `plan-input` is no git repository or has no `solo-sdd/` tree": {
        "skills/plan-input/SKILL.md": "or has no `solo-sdd/` tree: stop here, before any item check"},
    "A PR waits for a person, or its checks cannot be read twice": {
        SHIP: ("stop with the printed line, the PR stays open for the owner",
               "a second `checks not read` stops as not done with the gh error"),
        MERGE: ('a repeated "checks not read" means "not merged: PR"', "`waits for human merge: <url>`")},
    "The merge or PR tool refuses or fails (code 1), or a merge would overwrite ignored files": {
        SHIP: "1: stop, not done, with the printed reason",
        MERGE: ('Code 1: the script\'s line into the report: "not merged: <step>"', 'Code 1: "not merged: PR" with the step',
                'Code 1: "not merged: merge" with the reason', "any code but 0 means no merge, hand back `STATUS: not_ready`")},
    "GitHub lists fewer files of a PR than the PR changed, or their count cannot be read": {"global/sdd_pr.py": (
        "if rows < count: die(", 'die(f"{step}: PR files: count not read: "', "a person merges such a pull request on GitHub")},
    "A symlink in the main folder lies on the path of an artifact the worktree changed": {
        "global/sdd_worktree.py": 'raise RuntimeError("a symlink in MAIN, nothing transported: "',
        "global/sdd_pr.py": 'die(f"PR #{n} merged, not finished: transport: {e}", 7)'},
    "A write of a `solo-sdd` command would go through a link out of the project, into its `.git` or in a loop; "
    "an archive or a write of `solo-sdd/config` through any link": {
        "solo_sdd/settings.py": ("that leads in a loop: not written", "is a symlink to %s: not written, put the file itself in its place",
                                  '"outside the project" if below is None else "in the git folder"'),
        "solo_sdd/process_cli.py": "archive writes through no link"},
    "A new branch prefix would hide an open change's branch from the dispatcher, equal the plan prefix or start no valid "
    "branch name; a `git.ignore` value would hide a file of the process; `solo-sdd/changes` cannot be listed to check it": {
        "solo_sdd/settings.py": ("open changes still have branches under it", "a plan branch would read as a change branch",
                                 "is no valid branch name", "AGENTS.md and CLAUDE.md stay in git",
                                 "cannot list %s to check the settings")},
    "`solo-sdd validate` fails at closing": {
        ALGO: "`solo-sdd validate`, archive | Do not archive |",
        CLOSE: 'its delta error in `validate --all`, like other errors of other changes, means the status "not done"'},
    "Any other gate G0-G7 is not passed": {ALGO: (
        "| Gate | When | Who checks | What | On failure |", "Fix the project or the README |", "Split or complete the changes |",
        "Rework until the checks are green |", "Stop before the deploy |", "P0 and P1 are fixed if the task allows the fix")},
}


def stop_errors(text, stops, read=read):
    """Errors of a stop table: every row and every file it names has a phrase in `stops`, every phrase has its row and is in
    its file (whitespace collapsed)."""
    errors, found = [], set()
    for line in text.splitlines():
        if not line.startswith("|") or line.startswith("|---") or line.startswith("| Stop condition |"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 3:
            errors.append("%s: %d cells, 3 expected" % (cells[0], len(cells)))
            continue
        files = re.findall(r"`([\w./-]+\.(?:md|py))`", cells[2])
        if not files:
            errors.append("%s: no file named" % cells[0])
        found |= {(cells[0], f) for f in files}
    held = {(name, f) for name, phrases in stops.items() for f in phrases}
    errors += ["%s: no phrase for %s" % pair for pair in sorted(found - held)]
    errors += ["%s: no row names %s" % pair for pair in sorted(held - found)]
    for name, f in sorted(found & held):
        try:
            body = " ".join(read(f).split())
        except FileNotFoundError:
            errors.append("%s: no file %s" % (name, f))
            continue
        phrases = stops[name][f]
        errors += ["%s: not in %s: %s" % (name, f, p) for p in ((phrases,) if isinstance(phrases, str) else phrases)
                   if p not in body]
    return errors


class StopConditions(unittest.TestCase):
    """Requirement: Stop conditions in the README: every row's text is in the files it names; README and docs links resolve."""

    def test_the_text_is_where_the_row_says(self):
        errors = stop_errors(read("docs/stop-conditions.md"), STOPS)
        self.assertEqual(errors, [], "\n".join(errors))

    def test_a_wrong_row(self):
        """Scenario: The text is where the row says: a moved text, a missing row, phrase, file or cell fails."""
        files = {"a/SKILL.md": "Read `step.md`.", "a/step.md": "At most\n  two rounds."}
        def fake(f):
            if f not in files:
                raise FileNotFoundError(f)
            return files[f]
        head = "| Stop condition | What | Where |\n|---|---|---|\n"
        row, stops = "| Rounds | Stop | `a/%s`, step 1 |\n", {"Rounds": {"a/step.md": "At most two rounds."}}
        for text, held, want in (
                (row % "step.md", stops, []),
                (row % "SKILL.md", stops, ["Rounds: no phrase for a/SKILL.md", "Rounds: no row names a/step.md"]),
                (row % "SKILL.md", {"Rounds": {"a/SKILL.md": "At most two rounds."}},
                 ["Rounds: not in a/SKILL.md: At most two rounds."]),
                (row % "step.md", {"Rounds": {"a/step.md": ("two rounds", "no third")}}, ["Rounds: not in a/step.md: no third"]),
                ("", stops, ["Rounds: no row names a/step.md"]),
                (row % "step.md", {}, ["Rounds: no phrase for a/step.md"]),
                (row % "gone.md", {"Rounds": {"a/gone.md": "x"}}, ["Rounds: no file a/gone.md"]),
                (row % "step.md" + "| More | Stop | here |\n", stops, ["More: no file named"]),
                (row % "step.md" + "| More | a | b | `a/step.md` |\n", stops, ["More: 4 cells, 3 expected"])):
            self.assertEqual(stop_errors(head + text, held, fake), want, text)

    def test_links_resolve(self):
        for rel in ["README.md", "SOURCES.md", "CONTRIBUTING.md"] + tracked("docs/*.md"):
            self.assertEqual(broken_links(rel), [], rel)


class RegistryInstall(unittest.TestCase):
    """Requirement: Registry install documented."""

    def test_no_relative_file_links(self):
        self.assertEqual(relative_file_links(read("README.md")), [])

    def test_relative_link_found(self):
        self.assertEqual(relative_file_links("[a](docs/layout.md) [b](#quick-start) [c](%sLICENSE)" % BLOB),
                         ["docs/layout.md"])

    def test_absolute_link_to_a_missing_file_is_broken(self):
        text = "# T\n\n[a](%sno-such.md) [b](%sLICENSE)\n" % (BLOB, BLOB)
        self.assertEqual(broken_links("README.md", text), ["no-such.md"])

    def test_registry_commands(self):
        text = read("README.md")
        quick = text.split("\n## Quick start\n", 1)[1].split("\n## ", 1)[0]
        self.assertIn("pip install solo-sdd\n", quick)
        install = text.split("\n## Installation\n", 1)[1].split("\n## ", 1)[0]
        for command in ("pip install solo-sdd\n", "uv tool install solo-sdd\n", "pipx install solo-sdd\n",
                        "npm i -g solo-sdd\n", "pip install git+https://github.com/veraetogrex-portfolio/solo-sdd"):
            self.assertIn(command, install)

    def test_release_doc(self):
        text = read("docs/release.md")
        for part in ("public", "pending publisher", "NPM_TOKEN", "trusted publisher", "scripts/release_check.py", "git tag"):
            self.assertIn(part, text)


class SourcesShipped(unittest.TestCase):
    """Requirement: Sources are shipped third-party files."""

    def test_sources(self):
        errors = sources_errors(read("SOURCES.md"), vendor_copies())
        self.assertEqual(errors, [], "\n".join(errors))

    def test_the_pinned_copies(self):
        """Scenario: The pinned copies. A missing copy, a missing license or another project fails."""
        copies = {"integrations/a/": ("v1.2", "MIT"), "integrations/b/": ("c" * 40, "MIT")}
        good = "# Sources\n\n## a\n[a](https://x/a), v1.2, MIT license, `integrations/a/`.\n\n" \
               "## b\n[b](https://x/b), commit ccccccc, MIT license, `integrations/b/`.\n"
        self.assertEqual(sources_errors(good, copies), [])
        self.assertTrue(sources_errors(good.split("## b")[0], copies))
        self.assertTrue(sources_errors(good.replace("v1.2, MIT", "v1.2"), copies))
        self.assertTrue(sources_errors(good + "\n## Kiro\nIdeas.\n", copies))
        self.assertTrue(sources_errors(good.replace("MIT license, `integrations/b/`.", "MIT, `integrations/b/`, like Spec Kit."), copies))


LIMIT = 600
FENCE = re.compile(r"[ ]{0,3}(`{3,}|~{3,})(.*)$")


def long_lines(name, text, limit=LIMIT):
    """Lines of a Markdown text longer than `limit` code points outside fenced code blocks, as `name:line (length)`."""
    out, fence = [], None
    for n, line in enumerate(text.splitlines(), 1):
        m = FENCE.match(line)
        if fence is None and m and not (m.group(1)[0] == "`" and "`" in m.group(2)):
            fence = m.group(1)
            continue
        if fence and m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) and not m.group(2).strip():
            fence = None
            continue
        if fence is None and len(line) > limit:
            out.append("%s:%d (%d)" % (name, n, len(line)))
    return out


def tracked_docs(root=REPO):
    """`README.md`, `ALGORITHM.md`, `skills/*/SKILL.md` and the step files `skills/*/*.md` that git tracks under root."""
    run = subprocess.run(["git", "ls-files", "-z", "--", "README.md", "ALGORITHM.md", "skills/*/*.md"],
                         cwd=root, capture_output=True, check=True, stdin=subprocess.DEVNULL)
    return [f for f in run.stdout.decode("utf-8").split("\0") if f]


def tree_long_lines(root=REPO):
    out = []
    for rel in tracked_docs(root):
        with open(os.path.join(root, rel), encoding="utf-8") as f:
            out += long_lines(rel, f.read())
    return out


class LineLength(unittest.TestCase):
    """Requirement: Line length."""

    def test_line_length_of_the_tree(self):
        docs = tracked_docs()
        self.assertTrue({"README.md", "ALGORITHM.md", "skills/spec-dispatch/SKILL.md"} <= set(docs), docs)
        errors = tree_long_lines()
        self.assertEqual(errors, [], "lines over %d characters:\n%s" % (LIMIT, "\n".join(errors)))

    def test_a_long_paragraph(self):
        text = "# Skill\n\nShort.\n\n" + "x" * 700 + "\n"
        self.assertEqual(long_lines("skills/a/SKILL.md", text), ["skills/a/SKILL.md:5 (700)"])
        self.assertEqual(long_lines("a", "\u2192" * 600 + "\n"), [])

    def test_a_long_code_line(self):
        for fence in ("```", "~~~", "````"):
            text = "# Skill\n\n%sbash\n%s\n%s\nafter\n" % (fence, "x" * 700, fence)
            self.assertEqual(long_lines("s", text), [], fence)
        self.assertEqual(long_lines("s", "```\n```\n" + "x" * 700 + "\n"), ["s:3 (700)"])
        self.assertEqual(long_lines("s", "````\n```\n" + "x" * 700 + "\n````\n"), [])

    def test_a_long_table_row(self):
        text = "# solo-sdd\n\n| a | b |\n|---|---|\n| x | %s |\n" % ("y" * 692)
        self.assertEqual(long_lines("README.md", text), ["README.md:5 (700)"])

    def test_an_untracked_skill(self):
        with tempfile.TemporaryDirectory() as root:
            run = lambda *a: subprocess.run(a, cwd=root, check=True, capture_output=True, stdin=subprocess.DEVNULL)
            run("git", "init", "-q")
            for name, body in (("tracked", "short\n"), ("mine", "x" * 700 + "\n")):
                os.makedirs(os.path.join(root, "skills", name))
                with open(os.path.join(root, "skills", name, "SKILL.md"), "w", encoding="utf-8") as f:
                    f.write(body)
            run("git", "add", "skills/tracked/SKILL.md")
            self.assertEqual(tracked_docs(root), ["skills/tracked/SKILL.md"])
            self.assertEqual(tree_long_lines(root), [])
            run("git", "add", "skills/mine/SKILL.md")
            self.assertEqual(tree_long_lines(root), ["skills/mine/SKILL.md:1 (700)"])

    def test_a_long_line_in_a_step_file(self):
        with tempfile.TemporaryDirectory() as root:
            run = lambda *a: subprocess.run(a, cwd=root, check=True, capture_output=True, stdin=subprocess.DEVNULL)
            run("git", "init", "-q")
            os.makedirs(os.path.join(root, "skills", "spec-dispatch"))
            for name, body in (("SKILL.md", "short\n"), ("merge.md", "# Merge\n\n" + "x" * 700 + "\n")):
                with open(os.path.join(root, "skills", "spec-dispatch", name), "w", encoding="utf-8") as f:
                    f.write(body)
            run("git", "add", "skills")
            self.assertEqual(tree_long_lines(root), ["skills/spec-dispatch/merge.md:3 (700)"])


if __name__ == "__main__":
    unittest.main()
