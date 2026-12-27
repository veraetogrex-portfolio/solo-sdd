#!/usr/bin/env python3
"""sdd-pr.py: PRs for spec-dispatch: open, wait (CI and code scanning alerts), merge, ship, land, promote.
Every gh call goes by the PR URL."""
import collections
import json
import os
import re
import shlex
import subprocess
import sys
import time
import unicodedata
from urllib.parse import quote

USAGE = """usage:
  sdd-pr.py open <WORKTREE> <main branch> <title>
  sdd-pr.py wait <url> [--timeout <sec>] [--interval <sec>] [--stuck <sec>]
  sdd-pr.py merge <url> <squash|merge|rebase> <hash> [--title <title>]
  sdd-pr.py ship <MAIN> <WORKTREE> <main branch> <title>
  sdd-pr.py land <MAIN> <WORKTREE> <url> <squash|merge|rebase>
  sdd-pr.py land <MAIN> <WORKTREE> <url> --after-merge
  sdd-pr.py promote <from> <to>
  sdd-pr.py overwrites <WORKTREE> <ref>
  overwrites changes nothing: code 1 «merge would overwrite ignored files in WORKTREE: <paths>» when merging <ref>
    writes over an untracked WORKTREE file, «<step>: <reason>» when a git step fails; no output and code 0 otherwise
  delivery.merge-by: human in solo-sdd/config: merge and land never merge (code 8 «waits for human merge: <url>»);
    land --after-merge, after a person merged, pulls, transports and removes the worktree; an open PR: code 8
  checklist.<name>.paths and .file of solo-sdd/config: open and ship add «## Checklist: <name>» with the file's items
    to a PR touching the paths; merge and land: code 8 «checklist <name>: <n> open items» while an item is unticked,
    then «checklist <name>: no approval on <sha>» until another account than the PR author approved the head commit
  delivery.base of solo-sdd/config in the main folder replaces <main branch>; broken settings: code 1
  promote opens (or prints the open) PR <from> -> <to> and never merges it; <to> `release/*`: the newest release/ branch
  delivery.ci-timeout, .ci-stuck and .ci-no-checks of the main folder's solo-sdd/config set the wait limits (a flag wins);
    delivery.require-ci: off gives CI: none (code 0) and merges a PR without checks while the base requires none;
    delivery.code-scanning: warn prints the alerts as green, off asks for none; delivery.delete-branch: off keeps the
    branch, and merge and land never delete delivery.base, a delivery.promote branch or the default one;
    delivery.draft: on opens a draft PR and marks it ready right before the merge request
  wait codes: 0 green or none, 3 red, 4 infra, 8 codeql (checks passed, code scanning alerts are open)
  merge codes: 0 merged, 1 error, 5 main moved ahead (PR is behind), 8 waits for the owner (delivery.owner-only paths, .github/workflows or solo-sdd/config), a human merge or checklist items
  ship codes: 0 green or none, 1 step failed, 3 red, 4 infra, 6 conflict, 8 codeql
  land codes: 0 all done, 1 merge failed, 5 main moved ahead, 7 merged, a step after merge failed, 8 waits for the owner (delivery.owner-only paths, .github/workflows or solo-sdd/config), a human merge or checklist items"""
SIGNS = ("FAIL:", "ERROR:", "FAILED", "AssertionError", "failed")
REVIEWS_SEC = 60
LOG_LINES = 20
LOG_RETRY_SEC = 5
SCAN_OFF = re.compile(r"advanced security|code scanning", re.I)  # 403 of disabled scanning
RULES_OFF = re.compile(r"upgrade to github \w+ or make this repository public", re.I)  # 403 of rulesets not in the plan
SCAN_UNCHECKED = "code scanning alerts not checked"
CI_PATTERN = ".github/workflows/**"
OWNER = "Owner only:"
HUMAN = "waits for human merge"
AFTER = "--after-merge"
LINE_BRANCH = "kept: a line branch"
CHECKLIST = "## Checklist:"
ITEM = re.compile(r"\s*[-*]\s+\[([ xX])\]\s+(.*)")
HEADING = re.compile(r"#{1,6}(?:\s|$)")
OLD_OWNER_HIT = "AGENTS.md (pre-English «Owner only:» item: run solo-sdd migrate-agents)"


# keywords:begin
# Pre-English AGENTS.md headings and items -> English. The old names live only here, as \u escapes,
# so the repository holds no Cyrillic letter. Scripts read only the English names.
OLD_SECTIONS = {
    "\u0420\u0430\u0431\u043e\u0447\u0430\u044f \u043a\u043e\u043f\u0438\u044f": "Working copy",
    "\u041f\u043e\u0441\u0442\u0430\u0432\u043a\u0430": "Delivery",
    "\u041a\u043e\u043c\u0430\u043d\u0434\u044b": "Commands",
}
OLD_ITEMS = {  # English section -> ((old item, English item), ...)
    "Working copy": (
        ("\u041f\u0443\u0442\u0438:", "Paths:"),
        ("\u041f\u043e\u0434\u0433\u043e\u0442\u043e\u0432\u043a\u0430:", "Prepare:"),
        ("\u041f\u043e\u0441\u043b\u0435 \u043e\u0431\u043d\u043e\u0432\u043b\u0435\u043d\u0438\u044f:", "After refresh:"),
        ("\u041e\u0431\u0449\u0438\u0435:", "Shared:"),
        ("\u041e\u0440\u043a\u0435\u0441\u0442\u0440\u0430\u0442\u043e\u0440\u043e\u0432:", "Orchestrators:"),
        ("\u041e\u0440\u043a\u0435\u0441\u0442\u0440\u0430\u0442\u043e\u0440: \u0441\u0430\u043c", "Orchestrator: solo"),
    ),
    "Delivery": (
        ("\u0420\u0435\u0436\u0438\u043c:", "Mode:"),
        ("\u0417\u0430\u0433\u043e\u043b\u043e\u0432\u043e\u043a PR:", "PR title:"),
        ("\u0414\u0435\u043f\u043b\u043e\u0439:", "Deploy:"),
        ("\u0422\u043e\u043b\u044c\u043a\u043e \u0432\u043b\u0430\u0434\u0435\u043b\u0435\u0446:", "Owner only:"),
    ),
    "Commands": (("\u0422\u0435\u0441\u0442\u044b", "Tests"),),  # row of the commands table
}


def migrate_agents(text):
    """(text with the old headings and items renamed to English, English names found in order).

    Items are renamed only inside their section, at the start of a list item or a table row;
    every other byte stays as it was."""
    out, found, section = [], [], None
    for line in re.split(r"(?<=\n)", text):  # lines end only at \n, as in the file
        if line.startswith("## "):
            title = line[3:].strip()
            if title in OLD_SECTIONS:
                line = line.replace(title, OLD_SECTIONS[title], 1)
                title = OLD_SECTIONS[title]
                found.append(title)
            section = title
        else:
            for old, new in OLD_ITEMS.get(section, ()):
                m = re.match(r"(\s*(?:[-*]\s+|\|\s*))" + re.escape(old) + r"(?!\w)", line)
                if m:
                    line = m.group(1) + new + line[m.end():]
                    found.append(new)
                    break
        out.append(line)
    return "".join(out), list(dict.fromkeys(found))


def migrate_hint(path, found):
    """One line for a reader of an AGENTS.md with old keywords: the file, what was found, the command."""
    return "%s: pre-English keywords (%s) are ignored; run: solo-sdd migrate-agents %s" % (
        path, ", ".join(found), os.path.dirname(os.path.abspath(path)))
# keywords:end


# settings:begin
# solo-sdd/config: one `key: value` per line, lines starting with # are comments, list values are separated by commas.
SETTINGS_FILE = "solo-sdd/config"
# key -> (type: choice | exts | int | ints | lang | list | model | names | paths | text, allowed values (None: any), default, default under `mode: team` (None: the same));
# a key with the default "" takes an empty value, read as "not set"
REGISTRY = {
    "mode": ("choice", ("solo", "team"), "solo", None),
    "delivery.mode": ("choice", ("local", "pr"), "local", "pr"),
    "delivery.merge": ("choice", ("squash", "merge", "rebase"), "squash", None),  # a pull request
    "delivery.local-merge": ("choice", ("merge", "squash", "rebase"), "merge", None),  # sdd-dispatch.py land-local
    "delivery.merge-by": ("choice", ("agent", "human"), "agent", "human"),  # who merges into the base
    "delivery.base": ("choice", None, "", None),  # "": the remote's default branch
    "delivery.promote": ("list", None, "", None),  # branches after the base in order; `release/*`: the newest by version
    "delivery.pr-title": ("text", None, "the change name", None),  # the PR title rule ship and spec-dispatch follow
    "delivery.deploy": ("text", None, "no", None),  # what a push or merge deploys, and where
    "delivery.owner-only": ("paths", None, "", None),  # globs a merge waits for the owner on, besides .github/workflows/**
    "delivery.ci-timeout": ("int", None, "1200", None),  # seconds sdd-pr.py wait gives CI as a whole
    "delivery.ci-stuck": ("int", None, "300", None),  # seconds a required check may stay missing or not started
    "delivery.ci-no-checks": ("int", None, "180", None),  # seconds a PR may show no checks at all
    "delivery.require-ci": ("choice", ("on", "off"), "on", None),  # off: a PR without checks merges (CI: none)
    "delivery.code-scanning": ("choice", ("gate", "warn", "off"), "gate", None),  # open alerts: code 8, a warning, not asked
    "delivery.delete-branch": ("choice", ("on", "off"), "on", None),  # off: a merged PR keeps its branch
    "delivery.draft": ("choice", ("on", "off"), "off", None),  # on: a PR opens as a draft, marked ready before the merge
    "delivery.branch-prefix": ("choice", None, "change/", None),  # a change branch is <prefix><id>
    "delivery.plan-prefix": ("choice", None, "plan/", None),  # the spec-plan branch is <prefix><first id>
    "dispatch.limit": ("int", None, "2", None),
    "dispatch.shared": ("paths", None, "", None),  # sdd-dispatch-plan.py: paths changes may share without a conflict
    "dispatch.loopback": ("choice", ("on", "off"), "off", None),  # on: the project's tests need local sockets
    "dispatch.check-timeout": ("int", None, "600", None),  # seconds of each land-local command; SDD_DISPATCH_TIMEOUT wins
    "worktree.paths": ("paths", None, "", None),  # sdd-worktree.py: git-ignored paths copied into a worktree
    "worktree.prepare": ("text", None, "", None),  # the command setup runs in a new worktree
    "worktree.after-refresh": ("text", None, "", None),  # the command refresh runs after a transfer without conflicts
    "worktree.links": ("paths", None, "node_modules, .venv", None),  # folders linked from the main folder
    "process.review-rounds": ("int", None, "5", None),
    "process.light-path": ("choice", ("on", "off"), "on", None),  # off: every code edit goes through a change
    "process.light-path.max-files": ("int", None, "3", None),
    "process.max-tasks": ("int", None, "10", None),  # solo-sdd validate: tasks of one change
    "process.bugfix-max-tasks": ("int", None, "5", None),  # spec-plan, spec-analyze: a bug fix takes the smaller limit
    "process.requirement-max-chars": ("int", None, "500", None),  # solo-sdd validate: one requirement text
    "process.audit-every": ("int", None, "5", None),  # spec-next proposes spec-audit at a multiple of the archive count
    "process.analyze": ("choice", ("on", "off"), "on", None),  # off: spec-plan and spec-next skip spec-analyze
    "process.analyze-attackers": ("int", None, "3", None),  # spec-plan, spec-next: Attack: subagents, 0 for one Analyze:
    "commit.light-prefix": ("text", None, "light:", None),  # a light commit subject starts with it, as plain text
    "project.stage": ("choice", ("demo", "prod"), "", None),  # "": the global rules decide by the task
    "artifacts.language": ("lang", None, "en", None),  # the prose of the change artifacts
    "lessons.write": ("choice", ("on", "off"), "on", None),  # off: a lesson goes to the report, not into AGENTS.md
    "lessons.max-lines": ("int", None, "20", None),  # the most lines of ## Lessons
    "reply.language": ("choice", ("ru", "en", "off"), "off", None),
    "agents": ("list", ("claude", "codex", "cursor", "other"), "claude, codex, other", None),
    "rules.scope": ("choice", ("project", "global"), "project", None),  # project: init writes the rules block into AGENTS.md
    "agents.orchestrator-model": ("model", None, "opus", None),  # spec-dispatch; work_hooks.py keeps it in the main list
    "agents.review-model": ("model", None, "", None),  # "": the session's main model; work_hooks.py: the main list
    "agents.lookup-model": ("model", None, "haiku", None),  # work_hooks.py: the cheap list
    "agents.attack-model": ("model", None, "haiku", None),  # work_hooks.py: the cheap list
    "agents.test-model": ("model", None, "haiku", None),  # paid product calls in tests; the Test model allowlist bounds it
    "agents.dispatcher-effort": ("choice", ("low", "medium", "high"), "low", None),
    "agents.executor": ("choice", ("self", "codex"), "self", None),  # codex: as if the owner named codex-orchestration
    "integrations": ("names", None, "", None),  # the enabled integrations, by folder name (solo_sdd/integrations.py)
    "integrations.off": ("names", None, "", None),  # the bundled integrations switched off, by folder name
    "git.ignore": ("paths", None, ".claude/worktrees/, .env, .env.*, !.env.example", None),  # solo-sdd ignore --write
    "hooks.stop.uncommitted": ("choice", ("on", "off"), "on", None),  # work_hooks.py stop: uncommitted session edits
    "hooks.stop.unarchived": ("choice", ("on", "off"), "on", None),  # stop: every task checked, not archived
    "hooks.stop.open-pr": ("choice", ("on", "off"), "on", None),  # stop: an open PR; merge-by human keeps it off
    "hooks.stop.ui-check": ("choice", ("on", "off"), "on", None),  # stop: an interface edit without a browser check
    "hooks.auto-claim": ("choice", ("on", "off"), "on", None),  # guard: a tasks.md tick creates CLAIM
    "ui.extensions": ("exts", None, ".html, .htm, .css, .scss, .sass, .less, .tsx, .jsx, .vue, .svelte", None),
    "ui.widths": ("ints", None, "1280, 390", None),  # ui-check and spec-plan
}
LIST_KINDS = ("exts", "ints", "list", "paths", "names")
# the lowest value of an int key, 1 when not named: a task limit under 3 fits no change (Acceptance holds two tasks)
INT_MIN = {"process.max-tasks": 3, "process.bugfix-max-tasks": 3, "process.requirement-max-chars": 100,
           "process.analyze-attackers": 0}
# pattern keys: <name> is lowercase letters, digits and -, not starting with -; set keys show in `config list` as `file`
PATTERNS = {
    "checklist.<name>.paths": ("paths", None, "", None),  # globs of the files a person checks by the list
    "checklist.<name>.file": ("path", None, "", None),  # a markdown file of `- [ ]` items, from the repository root
}
NAME_CHARS = "abcdefghijklmnopqrstuvwxyz0123456789-"
MODEL_CHARS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-_[]"
TEXT_MAX = 200
# the Delivery items of AGENTS.md read as the old source of a text or paths key: item -> key
DELIVERY_ITEMS = (("PR title:", "delivery.pr-title"), ("Deploy:", "delivery.deploy"), ("Owner only:", "delivery.owner-only"))
# the lines of solo-sdd/project.md read as the old source of a key, source `project.md`: line start -> key
PROJECT_FILE = "solo-sdd/project.md"
PROJECT_LINES = (("Mode:", "project.stage"), ("Language:", "artifacts.language"))
OLD_SOURCE = dict((key, "project.md") for _, key in PROJECT_LINES)  # any other old source key: AGENTS.md
# the «Working copy» items of AGENTS.md read as the old source of a key: item -> key
WORKING_ITEMS = (("Paths:", "worktree.paths"), ("Prepare:", "worktree.prepare"),
                 ("After refresh:", "worktree.after-refresh"), ("Shared:", "dispatch.shared"),
                 ("Orchestrators:", "dispatch.limit"))


class SettingsError(ValueError):
    pass


def shown(text):
    """Text with every character a terminal would act on written as an escape: ESC is `\\x1b`."""
    return "".join(c if c.isprintable() else "\\x%02x" % ord(c) if ord(c) < 256 else "\\u%04x" % ord(c)
                   for c in text)


REFUSED_MAX = 200  # characters of a refused text a message holds


def refused(text):
    """A refused line, key or value as every message shows it: its first REFUSED_MAX characters, escaped."""
    return shown(text[:REFUSED_MAX]) + ("..." if len(text) > REFUSED_MAX else "")


INT_DIGITS = 9  # int() of a run over 4,300 digits raises on Python 3.11 and later


def whole(text, low=1):
    """The whole number text holds, or None: not ASCII digits, more than INT_DIGITS without leading zeros, below low."""
    digits = text.lstrip("0") or "0"
    if not (text.isascii() and text.isdigit()) or len(digits) > INT_DIGITS or int(digits) < low:
        return None
    return int(digits)


IGNORE_KEY = "git.ignore"
# the process paths no git.ignore item may hide (a trailing / marks a folder, or a path that may be either); placeholders:
# <capability> any folder name, <change> any but archive (the change archive may stay out of git), <top> any but changes,
# <...> one or more names of any kind
KEPT = ("AGENTS.md", "CLAUDE.md", "solo-sdd/", "solo-sdd/project.md", "solo-sdd/analyze.md", "solo-sdd/config",
        "solo-sdd/rules-block", "solo-sdd/integrations/", "solo-sdd/specs/", "solo-sdd/specs/<capability>/",
        "solo-sdd/specs/<capability>/spec.md", "solo-sdd/changes/", "solo-sdd/changes/<change>/",
        "solo-sdd/<top>/", "solo-sdd/<top>/<...>/", "solo-sdd/changes/<change>/<...>/") + tuple(
    "solo-sdd/changes/<change>/" + f for f in ("proposal.md", "design.md", "tasks.md", "verification.md", "CLAIM",
                                               "WAITING", "specs/", "specs/<capability>/", "specs/<capability>/spec.md"))
NOT_NAMED = {"<change>": "archive", "<top>": "changes"}


def class_end(text, i):
    """The index after the ] that closes the class opened right before i, as git's wildmatch reads it, or 0 without one.
    The first character of a class, the ] of a [:name:] and the end of a range (A-[) close nothing and open no name.
    Reads no escapes: an item with a \\ is refused as a path."""
    i += text[i:i + 1] in ("!", "^")
    first, low = i, False  # low: the character before i may start a range
    while i < len(text):
        if text[i] == "]" and i > first:
            return i + 1
        end = text.find("]", i + 2) if text[i:i + 2] == "[:" else -1
        if end > i + 2 and text[end - 1] == ":":
            i, low = end + 1, False
        elif text[i] == "-" and low and text[i + 1:i + 2] != "]":
            i, low = i + 2, False
        else:
            i, low = i + 1, True
    return 0


def classes_as_any(item):
    """The item with each [...] class as ?, any one character (a superset of the class), or None when a [ is never
    closed: git matches nothing by such an item."""
    out, i = "", 0
    while i < len(item):
        c, i = item[i], i + 1
        if c == "[":
            c, i = "?", class_end(item, i)
            if not i:
                return None
        out += c
    return out


def ignore_part_matches(part, name):
    """Whether one gitignore pattern part without classes matches a name: * and ? within it.
    Without case, as git matches on a case-insensitive file system: a superset of git's match, so the check below never
    misses what git hides. Walks the set of reached positions, so no run of * backtracks."""
    at = {0}
    for c in part:
        if not at:
            break
        if c == "*":
            at = set(range(min(at), len(name) + 1))
        else:
            at = {k + 1 for k in at if k < len(name) and (c == "?" or c.lower() == name[k].lower())}
    return len(name) in at


def ignore_hits(parts, names, named):
    """Whether the parts of an anchored pattern match the path names as git's wildmatch does; named: a placeholder
    (<...>) matches a part, except the literal name NOT_NAMED gives it, and <...> any rest of the parts."""
    while parts[:2] == ["**", "**"]:
        parts = parts[1:]
    if not parts:
        return not names
    if parts[0] == "**":
        return bool(names) if len(parts) == 1 else any(ignore_hits(parts[1:], names[k:], named) for k in range(len(names) + 1))
    if not names:
        return False
    name = names[0]
    if name == "<...>":
        return named
    if name.startswith("<"):
        ok = named and parts[0].lower() != NOT_NAMED.get(name, "/")
    else:
        ok = ignore_part_matches(parts[0], name)
    return ok and ignore_hits(parts[1:], names[1:], named)


def ignore_hides(item, paths=KEPT):
    """The first of paths a git.ignore item hides by git's matching (a matched folder hides what is under it), or
    None; a ! item re-includes and hides none. A placeholder counts only for a pattern of two or more names."""
    if item.startswith("!"):
        return None
    folder = item.endswith("/")
    anchored = "/" in item[:-1]  # git counts a / inside a class here too
    body = classes_as_any(item[:-1] if folder else item)
    if body is None:
        return None
    parts = ["**" if p and set(p) == {"*"} and len(p) > 1 else p for p in body.split("/")]
    named = anchored and sum(p != "**" for p in parts) > 1
    for path in paths:
        names = path.rstrip("/").split("/")
        if folder and not path.endswith("/"):
            continue
        if anchored and ignore_hits(parts, names, named) or not anchored and not names[-1].startswith("<") and \
                ignore_part_matches(body, names[-1]):
            return path
    return None


def ignore_refusal(key, item, hides):
    return "%s item %s %s; solo-sdd/ (but solo-sdd/changes/archive/), AGENTS.md and CLAUDE.md stay in git" % (
        key, refused(item), hides if hides.startswith("starts") else "hides " + hides)


def bad_name(name):
    """A value of a key without a fixed list git would refuse or read as an option (`*` stays: release/*), or with
    an unprintable character."""
    return name.startswith(("-", "+")) or ".." in name or not name.isprintable() or any(c in name for c in " ~^:?[\\")


def bad_path(path):
    """A path value outside the repository or one the lists would split: absolute, `..`, spaces,
    unprintable characters, backslashes."""
    return path.startswith(("/", "-")) or ".." in path.split("/") or not path.isprintable() or any(c in path for c in " \\")


def unheld(value):
    """Why one line of the settings file cannot hold value, or None."""
    if len((value + ".").splitlines()) > 1:
        return "the value holds a line separator, %s takes one line per setting" % SETTINGS_FILE
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return "the value is not UTF-8 text"
    return None


def good_name(name):
    """A <name>: lowercase ASCII letters, digits and -, not starting with -."""
    return bool(name) and name[0] != "-" and all(c in NAME_CHARS for c in name)


def entry(key, registry=REGISTRY):
    """The registry tuple of a fixed or a pattern key; None when the key is unknown."""
    if key in registry:
        return registry[key]
    for pattern, value in PATTERNS.items():
        head, tail = pattern.split("<name>")
        name = key[len(head):len(key) - len(tail)] if key.startswith(head) and key.endswith(tail) else ""
        if good_name(name):
            return value
    return None


def check_value(key, value, registry=REGISTRY):
    """The normalized value, or SettingsError naming the allowed values."""
    kind, allowed, default = entry(key, registry)[:3]
    v, name = value.strip(), refused(key)
    if kind == "text":
        if not v and default == "":
            return v
        if not v or not v.isprintable() or len(v) > TEXT_MAX:
            raise SettingsError("%s takes one line of printable characters, at most %d characters, not '%s'"
                                % (name, TEXT_MAX, refused(v)))
        return v
    if kind == "model":
        if v and all(c in MODEL_CHARS for c in v) or not v and default == "":
            return v
        raise SettingsError("%s takes one model name of ASCII letters, digits, ., -, _, [ and ], not '%s'" % (name, refused(v)))
    if kind == "lang":
        if 2 <= len(v) <= 3 and v.isascii() and v.isalpha() and v.islower():
            return v
        raise SettingsError("%s takes a language code of 2 or 3 lowercase letters (ISO 639), not '%s'" % (name, refused(v)))
    if kind == "int":
        low = INT_MIN.get(key, 1)
        number = whole(v, low)
        if number is None:
            raise SettingsError("%s takes a whole number from %d%s, not '%s'" % (
                name, low, " of at most %d digits" % INT_DIGITS if len(v) > INT_DIGITS else "", refused(v)))
        return str(number)
    items = [i.strip() for i in v.split(",")] if kind in LIST_KINDS else [v]
    items = [i for i in items if i]
    if not items and (default == "" or key == IGNORE_KEY):  # an empty git.ignore removes the block
        return ""
    paths = kind in ("path", "paths")
    for i in items if key == IGNORE_KEY else ():
        hides = "starts with #: git reads it as a comment" if i.startswith("#") else ignore_hides(i)
        if hides:
            raise SettingsError(ignore_refusal(key, i, hides))
    bad = [i for i in items if (bad_path(i) if paths else not good_name(i) if kind == "names" else
                                not re.fullmatch(r"\.[A-Za-z0-9]+", i) if kind == "exts" else
                                whole(i) is None if kind == "ints" else
                                i not in allowed if allowed else bad_name(i))]
    if kind == "names" and len(set(items)) < len(items):
        raise SettingsError("%s takes each name once, not '%s'" % (name, refused(v)))
    if bad or not items:
        what = ", ".join(allowed) if allowed else (
            "relative paths (no spaces, unprintable characters, \\ or .., not starting with / or -)" if paths else
            "names (lowercase letters, digits and -, not starting with -)" if kind == "names" else
            "file extensions (. and ASCII letters or digits)" if kind == "exts" else
            "whole numbers from 1 of at most %d digits" % INT_DIGITS if kind == "ints" else
            "branch names (no spaces, unprintable characters, ~^:?[\\ or .., not starting with - or +)") + (
            ", separated by commas" if kind in LIST_KINDS else "")
        why = unheld(v)
        raise SettingsError("%s%s takes %s, not '%s'" % ("%s: %s; " % (name, why) if why else "", name, what, refused(v)))
    return ", ".join(str(whole(i)) if kind == "ints" else i for i in items)


def parse_settings(text, registry=REGISTRY, name=SETTINGS_FILE):
    """{key: value} of the file text; SettingsError names <name>:<line> and the reason."""
    found = {}
    for n, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        key, colon, value = s.partition(":")
        key, where = key.strip(), "%s:%d" % (name, n)
        if not colon or not key:
            raise SettingsError("%s: not \"key: value\": %s" % (where, refused(s)))
        if entry(key, registry) is None:
            raise SettingsError("%s: unknown key %s; known: %s" % (where, refused(key), ", ".join(list(registry) + list(PATTERNS))))
        if key in found:
            raise SettingsError("%s: %s is set twice" % (where, refused(key)))
        try:
            found[key] = check_value(key, value, registry)
        except SettingsError as e:
            raise SettingsError("%s: %s" % (where, e))
    return found


def effective(found, registry=REGISTRY, agents=None):
    """{key: (value, source)}: source `file`, else `AGENTS.md` or `project.md` (agents: agents_delivery, OLD_SOURCE),
    else `mode` (the team default under `mode: team`), else `default`."""
    team = found.get("mode") == "team"
    agents = agents or {}
    out = {}
    for key, (_, _, default, team_default) in registry.items():
        if key in found:
            out[key] = (found[key], "file")
        elif key in agents:
            out[key] = (agents[key], OLD_SOURCE.get(key, "AGENTS.md"))
        elif team and team_default is not None:
            out[key] = (team_default, "mode")
        else:
            out[key] = (default, "default")
    out.update((key, (value, "file")) for key, value in found.items() if key not in registry)  # pattern keys
    return out


def read_settings_text(root):
    """The file text of the project at root, "" when there is no file; SettingsError for one that is not UTF-8."""
    try:
        with open(os.path.join(root, SETTINGS_FILE), encoding="utf-8", newline="") as f:
            return f.read()
    except FileNotFoundError:
        return ""
    except UnicodeDecodeError:
        raise SettingsError("%s: not UTF-8" % SETTINGS_FILE)


def project_lines(root, registry=REGISTRY):
    """({key: value}, [line left out]) of solo-sdd/project.md at root, the old source of the PROJECT_LINES keys: the
    first line starting with each item, trimmed, a final dot dropped; an empty one counts as none, a value check_value
    refuses is left out and its line named with the reason; a file that cannot be opened: ({}, [])."""
    try:
        with open(os.path.join(root, PROJECT_FILE), encoding="utf-8", errors="replace") as f:
            lines = f.read().splitlines()
    except OSError:
        return {}, []
    out, bad, seen = {}, [], set()
    for ln in lines:
        for item, key in PROJECT_LINES:
            v = ln[len(item):].strip() if ln.startswith(item) and key not in seen and key in registry else ""
            v = v[:-1].rstrip() if v.endswith(".") else v
            if not v:
                continue
            seen.add(key)
            try:
                out[key] = check_value(key, v, registry)
            except SettingsError as e:
                bad.append("%s is left out: %s" % (refused(ln.strip()), e))
    return out, bad


def agents_text(root):
    """The text of AGENTS.md at root, bytes that are not UTF-8 replaced (other readers own the encoding); "" for a file
    that cannot be opened: it gives no item."""
    try:
        with open(os.path.join(root, "AGENTS.md"), encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def agents_delivery(root, registry=REGISTRY):
    """{key: value} of the old sources at root: the project_lines values and the agents_items of AGENTS.md."""
    return dict(project_lines(root, registry)[0], **agents_items(agents_text(root), registry))


def agents_items(text, registry=REGISTRY):
    """{key: value} of an AGENTS.md text: in the «## Delivery» section the first allowed «Mode:» and «Merge:» items, the
    first non-empty «PR title:» and «Deploy:» texts trimmed and as written, and the backquoted patterns of every «Owner
    only:» item; the working_items values."""
    out, inside = working_items(text, registry)[0], False
    for ln in text.splitlines():
        if ln.startswith("## "):
            inside = ln.strip() == "## Delivery"
            continue
        s = ln.strip().lstrip("-* ").strip()
        for key, item in (("delivery.mode", "Mode:"), ("delivery.merge", "Merge:")):
            words = s[len(item):].split() if inside and s.startswith(item) else []
            v = words[0].strip("`.,;").lower() if words else ""
            if v in registry[key][1]:
                out.setdefault(key, v)
        for item, key in DELIVERY_ITEMS if inside else ():
            if s.startswith(item) and key == "delivery.owner-only":
                found = [p for p in re.findall(r"`([^`]*)`", s) if p.strip()]
                if found:
                    out[key] = ", ".join(([out[key]] if key in out else []) + found)
            elif s.startswith(item) and s[len(item):].strip():
                out.setdefault(key, s[len(item):].strip())
    return out


def working_items(text, registry=REGISTRY):
    """({key: value}, [line left out]) of an AGENTS.md text, the old source of the WORKING_ITEMS keys and of
    dispatch.loopback. In «## Working copy»: the backquoted values of every «Paths:» and «Shared:» item (a leading / of
    a shared path dropped), the first backquoted value of the first «Prepare:» and «After refresh:» item, as written,
    and the first number of the first «Orchestrators:» item; a list item «Loopback: needed» of «## Working copy» or
    «## Commands» is `on`. A path or number check_value refuses is left out and named as AGENTS.md:<line> with the
    reason."""
    out, bad, section = {}, [], ""
    for n, ln in enumerate(text.splitlines(), 1):
        if ln.startswith("## "):
            section = ln.strip()
            continue
        s = ln.strip()
        if section in ("## Working copy", "## Commands") and s.startswith(("-", "*")) and "dispatch.loopback" in registry \
                and re.match(r"loopback:\s*needed\b", s.replace("*", "").lstrip("- "), re.I):
            out["dispatch.loopback"] = "on"
        s = s.lstrip("-* ").strip()
        for item, key in WORKING_ITEMS if section == "## Working copy" else ():
            if not s.startswith(item) or key not in registry or key in out and registry[key][0] not in LIST_KINDS:
                continue
            rest = s[len(item):]
            if key == "dispatch.limit":
                m = re.search(r"\d+", rest)
                vals = [m.group()] if m else []
            else:
                vals = [v.lstrip("/") if key == "dispatch.shared" else v for v in rest.split("`")[1::2] if v.strip()]
            if registry[key][0] == "text":  # a command is read as written, without the length limit
                if vals:
                    out[key] = vals[0].strip()
                continue
            good = []
            for v in vals:
                try:
                    good.append(check_value(key, v, registry))
                except SettingsError as e:
                    bad.append("AGENTS.md:%d: %s is left out: %s" % (n, refused(v), e))
            if good:
                out[key] = ", ".join(([out[key]] if key in out else []) + good)
    return out, bad


def read_settings(root, registry=REGISTRY):
    """Settings in effect of the project at root; no file means all defaults; a broken file raises SettingsError."""
    return effective(parse_settings(read_settings_text(root), registry), registry, agents_delivery(root, registry))
# settings:end


def delivery(root):
    """(delivery.base, delivery.promote as a list) of the project at root; base "" is the default branch passed in.
    Broken settings: exit 1 naming the line, never a silent fall back to the default branch."""
    try:
        s = read_settings(root)
    except (OSError, ValueError) as e:
        die("settings: %s" % e)
    return s["delivery.base"][0], [x.strip() for x in s["delivery.promote"][0].split(",") if x.strip()]


def pr_settings(root):
    """Settings in effect of the main folder at root; broken settings: exit 1 naming the line."""
    try:
        return read_settings(root)
    except (OSError, ValueError) as e:
        die("settings: %s" % e)


LIMITS = (("timeout", "delivery.ci-timeout"), ("stuck", "delivery.ci-stuck"), ("no checks", "delivery.ci-no-checks"))


def ci_limits(s, timeout=None, stuck=None):
    """([timeout, stuck, no checks] in seconds, the stderr line naming each with its source): a flag wins over the
    setting; the line is None while none of the three keys is set, so a run on the defaults prints nothing."""
    out, named = [], []
    for (label, key), flag in zip(LIMITS, (timeout, stuck, None)):
        value, source = (flag, "flag") if flag is not None else (float(s[key][0]), s[key][1])
        out.append(value)
        named.append("%s %s s (%s)" % (label, ("%d" if value.is_integer() else "%g") % value, source))
    return out, ("limits: " + ", ".join(named) if any(s[k][1] != "default" for _, k in LIMITS) else None)


def merge_by(root):
    """delivery.merge-by of the project at root: agent or human; broken settings: exit 1 naming the line."""
    try:
        return read_settings(root)["delivery.merge-by"][0]
    except (OSError, ValueError) as e:
        die("settings: %s" % e)


def checklists(root):
    """{name: (globs with the checklist's own file and the settings file, items)} of the project at root. Broken settings, a checklist with
    one of its two keys, or a file unreadable or without `- [ ]` items: exit 1 naming it, never a silently open gate."""
    try:
        values = read_settings(root)
    except (OSError, ValueError) as e:
        die("settings: %s" % e)
    keys = {}
    for key, (value, _) in values.items():
        if key.startswith("checklist.") and value:
            name, _, part = key[len("checklist."):].rpartition(".")
            keys.setdefault(name, {})[part] = value
    out = {}
    for name, parts in sorted(keys.items()):
        if len(parts) < 2:
            short = refused(name)
            die(f"checklist {short}: set both checklist.{short}.paths and checklist.{short}.file")
        rel = parts["file"]
        text = read_text(os.path.join(root, rel))
        items = [" ".join(m.group(2).split()) for m in map(ITEM.fullmatch, (text or "").splitlines()) if m and m.group(2).strip()]
        if not items:
            die(f"checklist {refused(name)}: {refused(rel)} " + ("not readable" if text is None else "holds no `- [ ]` item"))
        out[name] = ([x.strip() for x in parts["paths"].split(",")] + [rel, SETTINGS_FILE], items)
    return out


def section_items(body):
    """{name: [(ticked, text), ...]} of the «## Checklist: <name>» sections of a PR body; a section ends at the next
    heading; a heading without a name is no section; item texts with whitespace collapsed."""
    out, name = {}, None
    for line in (body if isinstance(body, str) else "").splitlines():
        if HEADING.match(line):
            name = (line[len(CHECKLIST):].strip() or None) if line.startswith(CHECKLIST) else None
            if name is not None:
                out.setdefault(name, [])
        elif name is not None:
            m = ITEM.fullmatch(line)
            if m:
                out[name].append((m.group(1) != " ", " ".join(m.group(2).split())))
    return out


def sections(body):
    """{name: unticked items} of the checklist sections of a PR body."""
    return {name: sum(not t for t, _ in rows) for name, rows in section_items(body).items()}


def matched(files, lists):
    return [name for name, (globs, _) in lists.items() if owner_hits(files, globs)]


def add_checklists(url, n, lists):
    """Appends a section for every checklist the PR files match and the body lacks; an existing section is never rewritten."""
    if not lists:
        return
    repo = re.search(r"github\.com/([^/]+/[^/]+)/pull/", url)
    if not repo:
        die("cannot parse owner/repo from url: " + url)
    files = pr_files(repo.group(1), n, "checklist")[0]
    try:
        body = gh_json("pr", "view", url, "--json", "body").get("body")
    except (ValueError, AttributeError) as e:
        die("checklist: gh pr view: " + str(e).strip())
    have = sections(body)
    add = [x for x in matched(files, lists) if x not in have]
    if not add:
        return
    old = body.rstrip() if isinstance(body, str) and body.strip() else None
    text = "\n\n".join(([old] if old else []) + [
        "\n".join([f"{CHECKLIST} {x}", ""] + ["- [ ] " + i for i in lists[x][1]]) for x in add]) + "\n"
    p = sh("gh", "pr", "edit", url, "--body", text)
    if p.returncode:
        die("checklist: gh pr edit: " + p.stderr.strip())
    for x in add:
        print(f"PR #{n} checklist {x}: {len(lists[x][1])} open items")


def read_reviews(repo, n):
    """(reviews as [{login, state, commit_id}] in GitHub's order, None) or (None, why they were not read): a failed or
    late call, or any row that is not an object with a string state and a string or null login and commit_id. A null
    login (a deleted account) is no account and is skipped; a null commit_id (a commit gone after a force-push) is kept
    as that account's review and never matches the head."""
    try:
        p = sh("gh", "api", f"repos/{repo}/pulls/{n}/reviews", "--paginate",
               "--jq", ".[] | {login: .user.login, state, commit_id}", timeout=REVIEWS_SEC)
    except subprocess.TimeoutExpired:
        return None, f"gh api: no answer in {REVIEWS_SEC} s"
    if p.returncode:
        return None, brief(p.stderr or p.stdout) or "gh api failed"
    out = []
    for line in p.stdout.splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except ValueError:
            return None, "not JSON: " + line[:100]
        if not isinstance(row, dict) or not isinstance(row.get("state"), str) or not all(
                k in row and (row[k] is None or isinstance(row[k], str)) for k in ("login", "commit_id")):
            return None, "not a review: " + line[:100]
        if row["login"] is not None:
            out.append(row)
    return out, None


def approved(reviews, author, sha):
    """Some account other than the author has, as its latest review, an APPROVED one on sha."""
    latest = {r["login"]: r for r in reviews}
    return any(a != author and r["state"] == "APPROVED" and r["commit_id"] == sha for a, r in latest.items())


def approval_gate(repo, n, names, author, sha):
    """Lines «checklist <name>: no approval on <sha>» for the checklists of a PR without a person's approval: GitHub
    refuses an author's approval of their own PR, so the agent pushing as the author cannot give it."""
    if not names:
        return []
    reviews, why = read_reviews(repo, n) if author else (None, "no PR author")
    if reviews is not None and approved(reviews, author, sha):
        return []
    tail = f" (reviews not read: {why})" if why else ""
    return [f"checklist {name}: no approval on {sha}{tail}" for name in sorted(names)]


def checklist_gate(repo, n, body, root):
    """{name: open items} of the PR's checklists. A matching checklist counts its file's items, not the marks the body
    holds: an item is closed only when the section has it ticked with the file's text, so a section emptied, cut or
    replaced by an agent stays open; an extra unticked line in the section is open too."""
    lists, rows = checklists(root), section_items(body)
    have = {name: sum(not t for t, _ in r) for name, r in rows.items()}
    if lists:
        for name in matched(pr_files(repo, n)[0], lists):
            items, got = lists[name][1], rows.get(name, [])
            need, done = collections.Counter(items), collections.Counter(x for t, x in got if t)
            have[name] = sum((need - done).values()) + sum(not t and x not in need for t, x in got)
    return have


def sh(*cmd, cwd=None, timeout=None, **decode):
    return subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL, cwd=cwd, timeout=timeout, **decode)


def die(msg, code=1):
    print(msg, file=sys.stderr)
    sys.exit(code)


def number(url):
    m = re.search(r"/pull/(\d+)", url)
    return m.group(1) if m else "?"


def open_pr(wt, base, title, root):
    lists = checklists(root)  # a broken checklist stops before the push
    draft = ["--draft"] if pr_settings(root)["delivery.draft"][0] == "on" else []
    p = sh("git", "-C", wt, "push", "-u", "origin", "HEAD")
    if p.returncode:
        die("push: " + p.stderr.strip())
    branch = sh("git", "-C", wt, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    p = sh("gh", "pr", "list", "--head", branch, "--state", "open", "--json", "number,url", cwd=wt)  # gh takes the repository from the folder
    if p.returncode:
        die("gh pr list: " + p.stderr.strip())
    prs = json.loads(p.stdout or "[]")
    if prs:
        n, url = prs[0]["number"], prs[0]["url"]
    else:
        p = sh("gh", "pr", "create", "--base", base, "--head", branch, "--title", title,
               "--body", f"Branch {branch}, opened by sdd-pr.py", *draft, cwd=wt)
        if p.returncode:
            die("gh pr create: " + p.stderr.strip())
        url = p.stdout.strip().splitlines()[-1]
        n = number(url)
    add_checklists(url, n, lists)
    return n, url


def cmd_open(wt, base, title):
    root = main_folder(wt) or wt
    n, url = open_pr(wt, delivery(root)[0] or base, title, root)
    print(f"PR #{n} {url}")
    return 0


def brief(text):
    return "\n".join(text.strip().splitlines()[-LOG_LINES:])


def checks(url):
    """(rows, error): the PR check rows; [] when gh reports no checks, None with gh's brief error when the request failed
    otherwise (a failure is never "no checks": under delivery.require-ci: off that would merge without seeing a red check)."""
    p = sh("gh", "pr", "checks", url, "--json", "name,state,bucket,link")
    try:
        return json.loads(p.stdout), ""
    except ValueError:
        if "no checks reported" in p.stderr:  # gh without checks prints an error, not JSON
            return [], ""
        return None, brief(p.stderr) or f"gh exit {p.returncode}"


def failed_log(rows):
    out = []
    for r in rows:
        m = re.search(r"github\.com/([^/]+/[^/]+)/actions/runs/(\d+)", r.get("link", ""))
        if m:
            for _ in range(3):  # the log appears seconds after the check finishes
                log = sh("gh", "run", "view", m.group(2), "-R", m.group(1), "--log-failed").stdout
                if log.strip():
                    break
                time.sleep(LOG_RETRY_SEC)
            out += log.splitlines()
    clean = []
    for line in out:
        line = line.split("\t")[-1]  # without the job and step name
        clean.append(re.sub(r"^\d{4}-\d\d-\d\dT[\d:.]+Z ?", "", line))
    hits = {i for i, s in enumerate(clean) if any(k in s for k in SIGNS)}
    keep = sorted({j for i in hits for j in (i - 1, i, i + 1) if 0 <= j < len(clean)})
    return bool(hits), [clean[i] for i in (keep or range(len(clean)))][-LOG_LINES:]  # the test summary is at the end of the log


def gh_json(*cmd):
    p = sh("gh", *cmd)
    if p.returncode:
        raise ValueError(p.stderr)
    return json.loads(p.stdout)


def required_checks(url):
    """Required checks of the PR base branch, or None if the rules could not be read."""
    try:
        repo = re.search(r"github\.com/([^/]+/[^/]+)/pull/", url).group(1)
        branch = quote(gh_json("pr", "view", url, "--json", "baseRefName")["baseRefName"], safe="/")
        # ponytail: one page, more than 100 active rules per branch does not happen in practice
        try:
            rules = gh_json("api", f"repos/{repo}/rules/branches/{branch}?per_page=100")
        except ValueError as e:  # a private repository on GitHub Free has no rulesets: that is none, not unread
            if not ("(HTTP 403)" in str(e) and RULES_OFF.search(str(e))):
                raise
            rules = []
        names = [c["context"] for r in rules if r["type"] == "required_status_checks"
                 for c in r["parameters"]["required_status_checks"]]
        protection = gh_json("api", f"repos/{repo}/branches/{branch}").get("protection") or {}
        classic = protection.get("required_status_checks") or {}  # /protection needs admin rights
        names += [c["context"] for c in classic.get("checks") or []] + (classic.get("contexts") or [])
        if not all(isinstance(x, str) for x in names):
            raise ValueError
        return set(names)
    except (ValueError, TypeError, KeyError, AttributeError):
        return None


def alert_line(a):
    """One line "#<number> <rule> <file>:<line> <text>"; newlines in fields collapsed."""
    inst = a.get("most_recent_instance") or {}
    loc, rule = inst.get("location") or {}, a.get("rule") or {}
    text = (inst.get("message") or {}).get("text") or rule.get("description") or ""
    line = f"#{a.get('number', '?')} {rule.get('id') or rule.get('name') or '?'} " \
           f"{loc.get('path') or '?'}:{loc.get('start_line') or '?'} {text}"
    return " ".join(line.split())


def scan_alerts(url):
    """Lines of open code scanning alerts for the PR: [] means none or scanning is off, None means not checked."""
    m = re.search(r"github\.com/([^/]+/[^/]+)/pull/(\d+)", url)
    if not m:
        return None
    # ref of the PR merge commit, as in the GitHub docs; one page: the summary needs only "some or none", at most 20 lines
    p = sh("gh", "api", f"repos/{m.group(1)}/code-scanning/alerts?ref=refs/pull/{m.group(2)}/merge&state=open&per_page=100")
    if p.returncode:
        off = "(HTTP 404)" in p.stderr or ("(HTTP 403)" in p.stderr and SCAN_OFF.search(p.stderr))
        return [] if off else None  # the text is checked on stderr: the response body has a link to the code-scanning docs
    try:
        alerts = json.loads(p.stdout)
        if not isinstance(alerts, list):
            raise ValueError
        return [alert_line(a) for a in alerts]
    except (ValueError, TypeError, AttributeError):
        return None


def stuck_checks(rows, required):
    """Required checks that are missing or have not started, when there is nothing else to wait for."""
    # ponytail: external CI on commit statuses (state PENDING) cannot be told apart from a check that has not started
    pending = {r.get("name") for r in rows if r.get("bucket") == "pending"}
    running = any(r.get("bucket") == "pending" and r.get("state") == "IN_PROGRESS" for r in rows)
    if running or pending - required:
        return []
    return sorted(required - ({r.get("name") for r in rows} - pending))


def ci_verdict(rows, required, stuck_sec, limit):
    """Checks summary: "bad", "green", "stuck" or None to keep waiting."""
    if any(r.get("bucket") in ("fail", "cancel") for r in rows):
        return "bad"
    if stuck_checks(rows, required):
        return "stuck" if stuck_sec >= limit else None
    return "green" if rows and not any(r.get("bucket") == "pending" for r in rows) else None


def cmd_wait(url, timeout=1200.0, interval=15.0, limit=300.0, root=None, no_checks=None):
    """The CI summary of the PR; delivery.* of the main folder at root (default: the one of the current folder) set
    the no-checks limit, whether no checks is none and what open code scanning alerts do."""
    s = pr_settings(root or main_folder() or ".")
    no_checks = ci_limits(s)[0][2] if no_checks is None else no_checks
    optional, scan = s["delivery.require-ci"][0] == "off", s["delivery.code-scanning"][0]
    n = number(url)
    head = f"PR #{n} {url} CI: "
    required = required_checks(url)
    known = required is not None  # unread rules may hide a required check: then no checks is never none
    if not known:
        print("warning: branch rules not read, required checks not checked", file=sys.stderr)
        required = set()
    start = time.monotonic()  # the deadline is for CI, reading the rules is not part of it
    since = None  # from which poll there is nothing to wait for but the stuck ones
    while True:
        rows, error = checks(url)
        unread, rows = rows is None, rows or []
        now = time.monotonic()
        elapsed = now - start
        # an unread poll is no evidence that a check started or did not: no stuck, the stuck timer stays as it was
        stuck = [] if unread else stuck_checks(rows, required)
        if not unread:
            since = (since or now) if stuck else None
        verdict = None if unread else ci_verdict(rows, required, now - since if stuck else 0, limit)
        if verdict == "green":
            alerts = scan_alerts(url) if scan != "off" else []
            if alerts and scan == "gate":
                print(head + "codeql")
                print("\n".join(alerts[:LOG_LINES]))
                return 8
            print(head + "green")
            lines = [SCAN_UNCHECKED] if alerts is None else alerts[:LOG_LINES]  # warn: the alerts, the merge goes on
            if lines:
                print("\n".join(lines))
            return 0
        if verdict == "bad":  # a failed check is the summary at once
            test, lines = failed_log([r for r in rows if r.get("bucket") in ("fail", "cancel")])
            print(head + ("red" if test else "infra"))
            print("\n".join(lines))
            return 3 if test else 4
        no_rows_end = not rows and not required and elapsed >= min(no_checks, timeout)
        if no_rows_end and optional and known and not unread:
            print(head + "none")
            return 0
        if verdict == "stuck" or elapsed >= timeout or no_rows_end:
            print(head + "infra")
            print("\n".join(f"required check did not start: {x}" for x in stuck)
                  or (f"checks not read: {error}" if unread else "no checks" if not rows else "timeout: checks did not finish"))
            return 4
        time.sleep(interval)


def view(url):
    p = sh("gh", "pr", "view", url, "--json", "headRefOid,headRefName,baseRefName,state,title,isCrossRepository,body,author,isDraft")
    if p.returncode:
        die("gh pr view: " + p.stderr.strip())
    try:
        return json.loads(p.stdout)
    except ValueError:
        die("gh pr view: not JSON: " + p.stdout[:200])


def owner_rule(text):
    """Lines of the «Owner only:» item of the «## Delivery» section (all of them, newline-separated) or None."""
    if text is None:
        return None
    inside, found = False, []
    for line in text.splitlines():
        if line.startswith("## "):
            inside = line.strip() == "## Delivery"
        elif inside and line.strip().lstrip("-* ").startswith(OWNER):
            found.append(line.strip())
    return "\n".join(found) or None


def owner_patterns(rule):
    """Patterns from backquotes; a path ending in `/` is the whole directory."""
    return gate_patterns(re.findall(r"`([^`]*)`", rule or ""))


def gate_patterns(pats):
    """CI_PATTERN and pats without a leading `./` or `/`; a path ending in `/` is the whole directory."""
    pats = (re.sub(r"^(\./|/)+", "", y) for y in pats)
    return [CI_PATTERN] + [x + "**" if x.endswith("/") else x for x in pats if x]


def settings_hits(main, files, read):
    """Files matching CI_PATTERN or delivery.owner-only of the main folder's settings (its old source the «Owner only:»
    items of the main AGENTS.md), never of the PR or the worktree, plus the settings file itself and every path it is read
    through (read_chain), whatever their text; read(file) is the text the change gives it. Broken settings raise
    SettingsError (OSError): the gate never falls back to fewer paths. Each is named as the change spells it, a
    character that cannot be printed as its `\\` escape."""
    value = read_settings(main)["delivery.owner-only"][0] if main else ""
    hits = set(owner_hits(files, [SETTINGS_FILE, *gate_patterns(x.strip() for x in value.split(","))]))
    if main:
        ways = read_chain(main, SETTINGS_FILE)
        chain = {name_form(x) for x in ways}
        at, below = chain | folders_above(chain), tuple(x + "/" for x in chain)
        # not owner_hits: a `*` in the name of a target is no wildcard
        hits |= {f for f in files for y in [name_form(f)] if y in at or y.startswith(below)}
        hits |= set(left_folder_hits(main, ways, files, read))
    hits = sorted(hits)
    return ["".join(c if c.isprintable() else c.encode("unicode_escape").decode() for c in f) for f in hits]


def carried_config(main, wt):
    """True when sdd-worktree.py transport would carry the worktree's settings file into main: its bytes differ from
    the setup snapshot <wt>.base (a copy deleted from the worktree is carried as a deletion), and git ignores it in main (a tracked file comes with the merge, not the transfer);
    a check-ignore that fails counts as ignored. A symlinked copy is read through, so the owner is asked though transport
    skips it. An owner edit of the main copy alone is no hit."""
    def raw(path):
        try:
            with open(path, "rb") as f:
                return f.read()
        except FileNotFoundError:
            return None
    if raw(os.path.join(wt, SETTINGS_FILE)) == raw(os.path.join(wt + ".base", SETTINGS_FILE)):
        return False
    return not main or sh("git", "-C", main, "check-ignore", "-q", "--", SETTINGS_FILE).returncode != 1


def glob_re(pat):
    """`*` within a name, `**` across folders; runs of asterisks collapsed (no catastrophic backtracking)."""
    parts = re.split(r"(\*+)", pat)
    out = []
    for i, x in enumerate(parts):
        if not x.startswith("*"):
            out.append(re.escape(x))
        elif len(x) == 1:
            out.append("[^/]*")
        elif i + 1 < len(parts) and parts[i + 1].startswith("/"):
            out.append("(?:.*/)?")  # `**/` includes zero depth
            parts[i + 1] = parts[i + 1][1:]
        else:
            out.append(".*")
    return re.compile("".join(out))


def name_form(name):
    """One form for the names a case-insensitive disk takes as one: the change is checked here and pulled elsewhere.
    NFD first: folding marks in another order gives another name. NFD last: `cafe*` keeps the names with a mark on `e`."""
    return unicodedata.normalize("NFD", unicodedata.normalize("NFD", name).casefold())


def owner_hits(files, patterns):
    """Files a pattern matches in name_form or as written (sorting marks can move one across a `*`), or
    that are a folder above a pattern, up to its first part with `*`: a diff names a folder only as a link, a submodule
    or a file in its place; or that are below a pattern without `*`: a folder in place of the file it names."""
    above = {x[:m.start()] for x in patterns for m in re.finditer("/", x) if "*" not in x[:m.start()]}
    below = {x + "/**" for x in patterns if "*" not in x}
    res, forms = [glob_re(x) for x in patterns], [glob_re(name_form(x)) for x in {*patterns, *above, *below}]
    return sorted({f for f in files for y in [name_form(f)]
                   if any(r.fullmatch(f) for r in res) or any(r.fullmatch(y) for r in forms)})


NOT_A_FILE = object()  # a head AGENTS.md that is a link, a submodule or a folder: what it leads to is not in its own text


def agents_hits(main, text, other, name="AGENTS.md"):
    """Hits of the text a change brings (None: absent) for the file name against text, the main AGENTS.md: the «Owner
    only:» item by its label, any other item by the keys whose value differs, except those the main settings file
    overrides."""
    name = shown(name)
    if other is NOT_A_FILE:
        return [f"{name} (not a regular file)"]
    old, new = agents_items(text), agents_items(other or "")
    keys = {k for k in {*old, *new} if old.get(k) != new.get(k)}
    owner = "delivery.owner-only" in keys or owner_rule(other) != owner_rule(text)  # an edit without a new path too
    keys = sorted(keys - {"delivery.owner-only", *parse_settings(read_settings_text(main))})
    return ([f"{name} («{OWNER}»)"] if owner else []) + ([f"{name} ({', '.join(keys)})"] if keys else [])


def read_chain(main, name):
    """The paths in main its file name leads to: each link on the way, a linked folder too, `<folder>/..` for a
    folder the way leaves, and the file at the end. A path outside main is walked but left out: a change cannot edit it,
    though the way may come back."""
    root = os.path.realpath(main)
    out, at, todo, links = [], root, name.split("/"), 0
    while todo and links <= 40:  # a loop of links ends here: Linux opens a path of 40 links at most, macOS of 32
        part = todo.pop(0)
        path = os.path.dirname(at) if part == ".." else os.path.join(at, part) if part not in ("", ".") else at
        link = part not in ("", ".", "..") and os.path.islink(path)
        if part == ".." and at.startswith(root + os.sep):  # `docs/..`: a link in place of docs leads elsewhere
            out.append(os.path.relpath(at, root) + "/..")
        if path.startswith(root + os.sep) and (link or not todo):
            out.append(os.path.relpath(path, root))
        if link:
            links += 1
            target = os.readlink(path)
            at, todo = os.sep if os.path.isabs(target) else at, target.split("/") + todo
        else:  # main under another spelling or mount of its path is main
            at = root if os.path.isdir(path) and os.path.samefile(path, root) else path
    return {os.fsencode(x).decode("utf-8", "replace") for x in out}  # as the lists of changed files are read


def folders_above(paths):
    return {x[:m.start()] for x in paths for m in re.finditer("/", x)}


def left_folder_hits(main, ways, files, read):
    """The files that decide whether a folder the way of read_chain leaves by `..` exists: the way needs it, so a change
    that removes its last file or adds the first one is a hit. read(file) is None for a removed file."""
    hits = []
    for folder in sorted(x[:-3] for x in ways if x.endswith("/..")):
        below = {name_form(f): f for f in files if name_form(f).startswith(name_form(folder) + "/")}
        top = os.path.join(main, folder)
        there = {name_form(os.path.relpath(os.path.join(d, n), main)) for d, dirs, names in os.walk(top)
                 for n in [*names, *(x for x in dirs if os.path.islink(os.path.join(d, x)))]}  # git keeps a link as a file
        if below and (not os.path.isdir(top) or there <= set(below) and all(read(f) is None for f in below.values())):
            hits += below.values()
    return hits


def named_hits(main, text, files, read):
    """Hits of the files other than AGENTS.md that its readers may open: another spelling of it, always a hit when text
    (the main AGENTS.md) holds an item that gives a setting, and the read_chain paths, compared by agents_hits with
    read(file); a changed path that is a folder above one of them puts something else in the folder's place, and
    left_folder_hits decide whether a folder the way leaves exists."""
    ways = read_chain(main, "AGENTS.md")
    twin, chain = name_form("AGENTS.md"), {name_form(x) for x in ways}
    above = folders_above(chain) - chain
    always, hits = owner_rule(text) or agents_items(text), []
    for f in files:
        y = name_form(f)
        if f != "AGENTS.md" and y == twin and always or y in above:
            hits.append(shown(f))
        elif f != "AGENTS.md" and (y == twin or y in chain):
            hits += agents_hits(main, text, read(f), f)
    return hits + [shown(f) for f in left_folder_hits(main, ways, files, read)]


def worktree_copy(wt, name):
    """The text of WORKTREE's file name, bytes that are not UTF-8 replaced; None: absent, NOT_A_FILE: not a regular file or
    reached through a link. An unreadable file raises OSError."""
    path = os.path.join(wt, name)
    if os.path.realpath(path) != os.path.join(os.path.realpath(wt), name):
        return NOT_A_FILE
    if not os.path.lexists(path):
        return None
    if not os.path.isfile(path):
        return NOT_A_FILE
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def read_text(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except (OSError, UnicodeDecodeError):
        return None


def main_folder(cwd=None):
    p = sh("git", "rev-parse", "--path-format=absolute", "--git-common-dir", cwd=cwd)
    return os.path.dirname(p.stdout.strip()) if p.returncode == 0 and p.stdout.strip() else None


def pr_files(repo, n, step="not merged"):
    """PR file names (including previous ones) and each file's patch; a failure, a broken response or fewer rows than
    the PR's changed files means die. The count is read first: a push in between that adds a file refuses nothing."""
    c = sh("gh", "api", f"repos/{repo}/pulls/{n}", "--jq", ".changed_files")
    if c.returncode or not re.fullmatch(r"[0-9]{1,9}", c.stdout.strip()):
        die(f"{step}: PR files: count not read: " + (brief(c.stderr or c.stdout)[:200] or "empty answer"))
    count, rows = int(c.stdout.strip()), 0
    p = sh("gh", "api", "--paginate", f"repos/{repo}/pulls/{n}/files",
           "--jq", ".[] | {filename, previous_filename, patch}")
    if p.returncode:
        die(f"{step}: PR files: " + (p.stderr or p.stdout).strip())
    names, patches = [], {}
    for line in p.stdout.splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            name = row["filename"]
        except (ValueError, TypeError, KeyError):
            die(f"{step}: PR files: not JSON: " + line[:200])
        if not isinstance(name, str):
            die(f"{step}: PR files: no filename: " + line[:200])
        rows += 1
        names.append(name)
        patches[name] = row.get("patch")
        if isinstance(row.get("previous_filename"), str):
            names.append(row["previous_filename"])
    if rows < count:
        die(f"{step}: PR files: {rows} of {count}: the list is not whole, GitHub lists at most 3,000 files; "
            "a person merges such a pull request on GitHub")
    return names, patches


def rule_touched(patch):
    """An AGENTS.md edit touched the «Owner only:» item: no patch (too large) or the item is in added/removed lines."""
    if not patch:
        return True
    return any(l[:1] in ("+", "-") and not l.startswith(("+++", "---")) and OWNER in l for l in patch.splitlines())


def safe_paths(files):
    for f in files:  # git never tracks `..`; a line break would forge a line of the report the dispatcher reads
        if ".." in f.split("/") or f.splitlines() != [f]:
            raise ValueError("unsafe path: %r" % f)
    return files


def carried_files(plan):
    """The paths `sdd-worktree.py plan` prints; a failed plan raises ValueError."""
    p = plan()
    if p.returncode:
        raise ValueError("transport plan: " + ((p.stderr or p.stdout).strip() or f"code {p.returncode}"))
    return safe_paths([f for f in p.stdout.split("\0") if f])


def written_texts(plan, names):
    """{path: text} of the named carried files the transfer would write, by `sdd-worktree.py texts`: the merge of the two
    copies may give a setting neither has. No call without names. A file it would not write, as on a conflict, is not
    there; a failed call, an older script too, or another answer raises ValueError."""
    if not names:
        return {}
    p = plan(*names)
    if p.returncode:
        raise ValueError("transport texts: " + ((p.stderr or p.stdout).strip() or f"code {p.returncode}"))
    try:
        found = json.loads(p.stdout)
    except ValueError:
        found = None
    if not isinstance(found, dict) or not all(isinstance(x, str) for x in found.values()):
        raise ValueError("transport texts: not a JSON object of texts: " + p.stdout[:200])
    return found


def carried_hits(main, text, carried, wt, plan):
    """The settings check of the carried AGENTS.md, its other spellings and the files it leads to against text, the main
    AGENTS.md: WORKTREE's copy and, where the transfer writes a file, the text it would write."""
    names = {name_form("AGENTS.md"), *(name_form(x) for x in read_chain(main, "AGENTS.md"))}
    written = written_texts(plan, [f for f in carried if name_form(f) in names])
    hits = agents_hits(main, text, agents_text(wt)) if "AGENTS.md" in carried else []
    hits += named_hits(main, text, carried, lambda f: worktree_copy(wt, f))
    if "AGENTS.md" in written:
        hits += agents_hits(main, text, written["AGENTS.md"])
    return hits + named_hits(main, text, list(written), written.get)


def transfer_hits(main, wt, plan):
    """The owner check of the transfer itself, right before it: the merge may have widened the carried set (a «Paths:»
    item of AGENTS.md), and land of a merged PR never asked owner_paths. Raises as owner_paths does."""
    carried = carried_files(plan)
    hits = settings_hits(main, carried, lambda f: worktree_copy(wt, f))
    text = agents_text(main)
    if carried and OWNER in migrate_agents(text)[1]:
        hits.append(OLD_OWNER_HIT)
    return list(dict.fromkeys(hits + carried_hits(main, text, carried, wt, plan)))


def plan_run(main, wt, *names):
    """`sdd-worktree.py plan`, with names its `texts` of them."""
    script = worktree_script()
    if not script:
        raise ValueError("transport plan: no sdd-worktree.py next to the script")
    return sh(sys.executable, script, "texts" if names else "plan", main, wt, *names, encoding="utf-8")


def owner_paths(main, files, wt, head, plan, touched=False):
    """The owner check of merge, land and land-local: the paths that wait for the owner; empty means merge is allowed.
    files: the changed paths, old names too. head(path) gives that file's text in the head commit (None: absent,
    NOT_A_FILE), asked only when files name AGENTS.md, a file its readers may open instead (named_hits) or a file of a
    folder the way of a link leaves (left_folder_hits). plan() runs `sdd-worktree.py plan`, plan(*names) its `texts` of the
    named files, asked only with wt. touched: the diff itself shows an edit of the «Owner only:» item. An unsafe path,
    broken settings, a failed head or plan raise ValueError or OSError: nothing merges."""
    text = agents_text(main) if main else ""
    found = migrate_agents(text)[1]
    if found:
        print(migrate_hint(os.path.join(main, "AGENTS.md"), found), file=sys.stderr)
    safe_paths(files)
    carried = [] if wt is None else carried_files(plan)  # what the transfer after the merge brings into main past the diff
    if SETTINGS_FILE in carried and sh("git", "-C", main, "ls-files", "--", SETTINGS_FILE).stdout.strip():
        carried.remove(SETTINGS_FILE)  # tracked in main: the merge meets the ignored copy first; transfer_hits asks again
    try:
        hits = settings_hits(main, files, head) + settings_hits(main, carried, lambda f: worktree_copy(wt, f))
    except (OSError, ValueError) as e:
        raise ValueError("settings: %s" % e)
    try:
        if wt is not None and SETTINGS_FILE not in hits and carried_config(main, wt):  # also in a tree the plan leaves out
            hits.append(SETTINGS_FILE)
    except OSError:  # as when the change puts a folder or a loop on the way of a link: the owner is asked by the paths found
        if not hits:
            raise
    if OWNER in found:  # the old item is not read, but its paths are not opened silently either: the owner decides
        hits.append(OLD_OWNER_HIT)
    if main:
        if text and touched or wt is not None and owner_rule(agents_text(wt)) != owner_rule(text):
            hits.append(f"AGENTS.md («{OWNER}»)")
        if "AGENTS.md" in files:
            hits += agents_hits(main, text, head("AGENTS.md"))
        hits += named_hits(main, text, files, head) + carried_hits(main, text, carried, wt, plan)
    return list(dict.fromkeys(hits))


def head_agents(repo, sha, path="AGENTS.md"):
    """The file at path of the PR head, None when the head has none; bytes that are not UTF-8 are replaced. The contents
    answer does not tell a link, the trees do, one folder at a time: a link on the way is no regular file either."""
    p = sh("gh", "api", f"repos/{repo}/contents/{quote(path)}?ref={sha}", "-H", "Accept: application/vnd.github.raw",
           encoding="utf-8", errors="replace")
    name = shown(path)
    if p.returncode and "HTTP 404" not in p.stderr:
        raise ValueError(f"head {name}: " + ((p.stderr or p.stdout).strip() or f"code {p.returncode}"))
    if p.returncode:
        return None
    tree, mode = sha, "040000"
    for part in path.split("/"):
        if mode != "040000":
            return NOT_A_FILE
        t = sh("gh", "api", f"repos/{repo}/git/trees/{tree}", "--jq",
               f'.tree[] | select(.path == {json.dumps(part)}) | .mode + " " + .sha')
        if t.returncode or not t.stdout.strip():
            raise ValueError(f"head {name}: mode: " + (t.stderr.strip() or "no answer"))
        mode, _, tree = t.stdout.strip().partition(" ")
    return p.stdout if mode.startswith("100") else NOT_A_FILE


def owner_gate(repo, n, main, wt, sha):
    """owner_paths of a PR."""
    files, patches = pr_files(repo, n)
    main = main_folder() if main is None else main
    try:
        return owner_paths(main, files, wt, lambda f: head_agents(repo, sha, f), lambda *x: plan_run(main, wt, *x),
                           "AGENTS.md" in patches and rule_touched(patches["AGENTS.md"]))
    except (OSError, ValueError) as e:
        die("not merged: %s" % e)


def line_branch(s, url, branch):
    """Why a merge never deletes the branch, as the end of its report line; None: a change's own branch, deletable.
    A line branch is delivery.base, a delivery.promote entry (`release/*`: every branch with the prefix) or the default
    branch. GitHub is asked for it, only for a name the settings leave open: origin/HEAD may be absent or stale."""
    for x in [s["delivery.base"][0]] + [x.strip() for x in s["delivery.promote"][0].split(",")]:
        if x and (branch == x or x.endswith("*") and branch.startswith(x[:-1])):
            return LINE_BRANCH
    repo = re.search(r"github\.com/([^/]+/[^/]+)/pull/", url)
    p = sh("gh", "api", f"repos/{repo.group(1)}", "--jq", ".default_branch // empty") if repo else None
    default = p.stdout.strip() if p and p.returncode == 0 else ""
    if not default:
        return "not deleted: default branch not read: " + (" ".join(p.stderr.split()) or "empty answer" if p else url)
    return LINE_BRANCH if branch == default else None


def cmd_merge(url, how, sha, title=None, main=None, wt=None):
    n, v = number(url), view(url)
    if v["state"] == "MERGED":
        print(f"PR #{n} merged (already)")
        return 0
    s = pr_settings(main or main_folder() or ".")
    if s["delivery.merge-by"][0] == "human":  # a person merges: the PR stays open
        print(f"PR #{n} {HUMAN}: {url}")
        return 8
    if v["headRefOid"] != sha:
        die(f"hash {sha} is not the PR head ({v['headRefOid']})")
    if how != "rebase":
        title = (v.get("title", "") if title is None else title).strip()
        if not title:
            die(f"PR #{n}: empty commit title (pass --title)")
    owner_repo = re.search(r"github\.com/([^/]+/[^/]+)/pull/", url)
    if not owner_repo:
        die("cannot parse owner/repo from url: " + url)
    hits = owner_gate(owner_repo.group(1), n, main, wt, sha)
    if hits:
        print(f"PR #{n} waits for the owner: " + ", ".join(hits))
        return 8
    have = checklist_gate(owner_repo.group(1), n, v.get("body"), main or main_folder() or ".")
    lines = [f"checklist {name}: {k} open items" for name, k in sorted(have.items()) if k]
    author = v.get("author")
    lines = lines or approval_gate(owner_repo.group(1), n, have, author.get("login") if isinstance(author, dict) else None,
                                   v["headRefOid"])
    if lines:  # a person ticks the items in the PR body and approves the head commit
        print("\n".join(f"PR #{n} {x}" for x in lines))
        return 8
    p = sh("gh", "api", f"repos/{owner_repo.group(1)}/compare/{quote(v['baseRefName'])}...{v['headRefOid']}",
           "--jq", ".behind_by")
    if p.returncode:
        die("gh api compare: " + p.stderr.strip())
    try:
        behind = int(p.stdout.strip() or 0)
    except ValueError:
        die("gh api compare: not a number: " + p.stdout[:200])
    if behind > 0:
        print(f"PR #{n} behind {behind}: main moved ahead")
        return 5
    rows = checks(url)[0]
    if rows is None:
        die(f"PR #{n} CI not green: checks not read")
    bad = [f"{r.get('name')} ({r.get('bucket')})" for r in rows if r.get("bucket") not in ("pass", "skipping")]
    if bad or not rows and (s["delivery.require-ci"][0] == "on" or required_checks(url) != set()):
        die(f"PR #{n} CI not green: " + (", ".join(bad) or "no checks"))
    repo = owner_repo.group(1)
    if v.get("isDraft") and s["delivery.draft"][0] == "on":  # after every gate: a gated PR stays a draft
        p = sh("gh", "pr", "ready", url)
        if p.returncode:
            die(f"PR #{n} not merged: ready: " + ((p.stderr or p.stdout).strip() or "gh pr ready failed"))
    title = title if how == "rebase" or title.endswith(f" (#{n})") else f"{title} (#{n})"
    extra = ["-f", "commit_title=" + title] if how != "rebase" else []
    p = sh("gh", "api", "-X", "PUT", f"repos/{repo}/pulls/{n}/merge", "-f", f"merge_method={how}", "-f", f"sha={sha}", *extra)
    if p.returncode:
        die((p.stderr or p.stdout).strip() or "merge refused")
    print(f"PR #{n} {url} merged ({how})")
    if v.get("isCrossRepository") or s["delivery.delete-branch"][0] == "off":  # a fork's branch is someone else's
        return 0
    branch = v["headRefName"]
    why = line_branch(s, url, branch)
    if why:
        print(f"branch {branch} {why}")
        return 0
    p = sh("gh", "api", "-X", "DELETE", f"repos/{repo}/git/refs/heads/{quote(branch)}")
    if p.returncode and not any(c in p.stderr for c in ("HTTP 404", "HTTP 422")):
        print(f"branch {branch} not deleted: " + (p.stderr or p.stdout).strip())
    return 0


def worktree_script():
    here = os.path.dirname(os.path.abspath(__file__))
    for name in ("sdd-worktree.py", "sdd_worktree.py"):
        if os.path.exists(os.path.join(here, name)):
            return os.path.join(here, name)
    return None


def written_over(repo, written, untracked, fold):
    """The untracked entries (git's own list, ignored files, links and nested repositories as `sub/` included) that
    writing the paths deletes: the same path, an entry where a written path needs a directory, an entry inside a
    directory a path turns into a file; fold compares case-insensitively, as a case-insensitive disk does."""
    key = str.lower if fold else str
    names, under = {}, {}
    for u in untracked:
        k = key(u.rstrip("/"))
        names.setdefault(k, u)
        parts = k.split("/")
        for n in range(1, len(parts)):
            under.setdefault("/".join(parts[:n]), []).append(u)
    hits = []
    for w in written:
        parts = key(w).split("/")
        for n in range(1, len(parts) + 1):
            u = names.get("/".join(parts[:n]))
            if u and (not u.endswith("/") or n == len(parts) or inside(repo, w, n)):
                hits.append(u)
        hits += under.get(key(w), [])
    return list(dict.fromkeys(hits))


def inside(repo, path, n):
    """A path under a nested repository (its first n parts) writes over a file there: the path itself, or an inner part
    that is a file or a link where the path needs a directory. git lists none of a nested repository's files."""
    parts = path.split("/")
    for m in range(n + 1, len(parts) + 1):
        full = os.path.join(repo, *parts[:m])
        if m < len(parts) and os.path.isdir(full) and not os.path.islink(full):
            continue
        return os.path.lexists(full)
    return False


def git_names(repo, *args):
    """The NUL-separated items git prints, read as bytes: a name may hold a carriage return or no valid UTF-8. A failed
    git step ends the command."""
    p = subprocess.run(["git", "--literal-pathspecs", "-C", repo, *args], capture_output=True, stdin=subprocess.DEVNULL)
    if p.returncode:
        die(f"{args[0]}: " + (brief(os.fsdecode(p.stderr or p.stdout)) or f"code {p.returncode}"))
    return [os.fsdecode(x) for x in p.stdout.split(b"\0") if x]


def untracked_written(wt, ref):
    """Untracked entries of WORKTREE that merging ref deletes (the paths it writes: from the merge base to ref): a merge
    takes an ignored file as expendable and overwrites it."""
    base = "".join(git_names(wt, "merge-base", "HEAD", ref)).strip()
    diff = git_names(wt, "diff", "--name-only", "-z", "--no-renames", "--diff-filter=d", base, ref)
    return written_over(wt, diff, git_names(wt, "ls-files", "-z", "--others"), os.path.lexists(os.path.join(wt, ".GIT")))


def incoming_equal(repo, ref, path):
    """(mode, blob) of path in ref when the entry on the disk is the very file git would write for it: a regular file
    with the same executable bit and bytes, filters and line ends by the attributes of ref; else None."""
    full = os.path.join(repo, path)
    if os.path.islink(full) or not os.path.isfile(full):
        return None
    head, _, name = "".join(git_names(repo, "ls-tree", "-z", "--full-tree", ref, "--", path)[:1]).partition("\t")
    if name != path or not head.startswith("100"):
        return None
    mode, _, blob = head.split()
    if (mode == "100755") != bool(os.stat(full).st_mode & 0o100):
        return None
    # ponytail: git before 2.41 ignores GIT_ATTR_SOURCE and takes the attributes of the disk, so an attribute the same
    # merge brings is missed there
    p = subprocess.run(["git", "-C", repo, "cat-file", "--filters", f"{ref}:{path}"], capture_output=True,
                       stdin=subprocess.DEVNULL, env=dict(os.environ, GIT_ATTR_SOURCE=ref))
    with open(full, "rb") as f:
        return (mode, blob) if p.returncode == 0 and f.read() == p.stdout else None


def pull_ff(repo, ref):
    """`merge --ff-only` of ref in the main folder over untracked files equal to the incoming ones; None or the failure
    text. An equal file goes into the index as the incoming entry, which git then keeps: the file itself is never moved
    or written, so a stop at any point loses nothing. Two settings would make git take that file off the disk, so they
    are off for such a merge: autostash (it stashes the staged entry) and a sparse checkout that leaves the path out
    (the other left-out files this merge writes appear on the disk; `git sparse-checkout reapply` takes them off)."""
    try:
        way = untracked_written(repo, ref)
        same = {path: incoming_equal(repo, ref, path) for path in way}
    except SystemExit:  # die() already printed the reason
        return "the untracked files in the way not read"
    except OSError as e:
        return "an untracked file in the way not read: " + shown(str(e))
    other = [path for path in way if not same[path]]
    if other:
        return "untracked files in the way differ from the merged ones: " + ", ".join(map(shown, other))
    whole, still = [], []
    if way:
        whole, still = ["-c", "core.sparseCheckout=false"], ["--no-autostash"]  # branch.<name>.mergeoptions beats a -c
        # ponytail: one command line for all, so thousands of equal files stop here; --index-info has no such limit but
        # drops entries in conflict with a path, which a failed pull could not put back
        try:
            p = sh("git", "-C", repo, "update-index", "--add",
                   *(x for path in way for x in ("--cacheinfo", ",".join((*same[path], path)))))
        except OSError as e:
            return "update-index: " + str(e)
        if p.returncode:
            return "update-index: " + brief(p.stderr or p.stdout)
    p = sh("git", "-C", repo, *whole, "merge", "--ff-only", "-q", *still, ref)
    if not p.returncode:
        return None
    why = brief(p.stderr or p.stdout)
    if way:
        p = sh("git", "-C", repo, "update-index", "--force-remove", "--", *way)
        if p.returncode:
            why += "\nstill staged: " + ", ".join(map(shown, way)) + ": " + brief(p.stderr or p.stdout)
    return why


def cmd_overwrites(wt, ref):
    hit = untracked_written(wt, ref)
    if hit:
        die("merge would overwrite ignored files in WORKTREE: " + ", ".join(hit))
    return 0


def cmd_ship(main, wt, base, title):
    base = delivery(main)[0] or base
    p = sh("git", "-C", wt, "fetch", "-q", "origin")
    if p.returncode:
        die("fetch: " + brief(p.stderr))
    hit = untracked_written(wt, "origin/" + base)
    if hit:
        die("not shipped: merge would overwrite ignored files in WORKTREE: " + ", ".join(hit))
    p = sh("git", "-C", wt, "merge", "-q", "--no-edit", "origin/" + base)
    if p.returncode:
        files = sh("git", "-C", wt, "diff", "--name-only", "-z", "--diff-filter=U").stdout.split("\0")
        files = [f for f in files if f]
        if not files:
            die("merge: " + brief(p.stderr or p.stdout))
        if sh("git", "-C", wt, "merge", "--abort").returncode:
            die("merge --abort: conflict not aborted: " + ", ".join(files))
        die("conflict on update: " + ", ".join(files), 6)
    script = worktree_script()
    if not script:
        die("refresh: no sdd-worktree.py next to the script")
    p = sh(sys.executable, script, "refresh", main, wt)
    if p.returncode == 3:
        die(brief(p.stdout), 6)
    if p.returncode:
        # stderr before stdout: the command summary line "After update:" stays last in the tail
        die("refresh: " + brief("\n".join(x for x in (p.stderr, p.stdout) if x.strip())))
    print(p.stderr, end="", file=sys.stderr)  # a skipped symlink is named there
    n, url = open_pr(wt, base, title, main)
    (timeout, stuck, no_checks), line = ci_limits(pr_settings(main))
    if line:
        print(line, file=sys.stderr)
    return cmd_wait(url, timeout, 15.0, stuck, main, no_checks)


def cmd_land(main, wt, url, how):
    base, promote = delivery(main)
    s = pr_settings(main)  # read before the merge: a broken file merges nothing
    keep, prefix = s["delivery.delete-branch"][0] == "off", s["delivery.branch-prefix"][0]
    n, v = number(url), view(url)
    if v["state"] != "MERGED" and (how == AFTER or merge_by(main) == "human"):  # before Land after green: nothing merges
        print(f"PR #{n} {HUMAN}: {url}")
        return 8
    if v["state"] != "MERGED":  # the head is read only here: after merge the WORKTREE folder may be gone
        sha = sh("git", "-C", wt, "rev-parse", "HEAD").stdout.strip()
        if not sha:
            die("not merged: merge: no head commit in WORKTREE")
        try:
            code = cmd_merge(url, how, sha, None, main, wt)
        except SystemExit:
            die("not merged: merge")  # cmd_merge already printed the reason
        if code:
            return code

    def fail(step, p):
        out, err = p.stdout.strip(), p.stderr.strip()
        why = (out or err) if step == "transport" else (err or out)  # remove's stdout holds the kept line
        die(f"PR #{n} merged, not finished: {step}: " + brief(why), 7)

    target = v["baseRefName"]
    here = sh("git", "-C", main, "branch", "--show-current").stdout.strip() == target
    steps = [("fetch", ("fetch", "-q", "origin"))]
    if not here:  # the main folder is on another branch: move only the local base branch, and only forward
        steps.append(("fetch " + target, ("fetch", "-q", "origin", "%s:%s" % (target, target))))
    for step, cmd in steps:
        p = sh("git", "-C", main, *cmd)
        if p.returncode:
            fail(step, p)
    why = pull_ff(main, "origin/" + target) if here else None
    if why:
        die(f"PR #{n} merged, not finished: merge --ff-only: {why}", 7)
    if os.path.isdir(wt):
        script = worktree_script()
        for sub in ("transport", "remove"):
            if script and sub == "transport":
                try:
                    hits = transfer_hits(main, wt, lambda *x: plan_run(main, wt, *x))
                except (OSError, ValueError) as e:
                    die(f"PR #{n} merged, not finished: transport: {e}", 7)
                if hits and how != AFTER:
                    die(f"PR #{n} merged, not finished: transport waits for the owner: " + ", ".join(hits), 7)
                if hits:  # a person merged the PR and runs this step: named, not refused
                    print("transport carries owner paths: " + ", ".join(hits))
            if not script:
                die(f"PR #{n} merged, not finished: {sub}: no sdd-worktree.py next to the script", 7)
            p = sh(sys.executable, script, sub, main, wt)
            if sub == "remove":  # the dispatcher reads the «kept: …» line, also when remove then fails
                print(p.stdout, end="", flush=True)
            if p.returncode:
                fail(sub, p)
            if sub == "transport":
                print(p.stdout, end="")  # the dispatcher reads the «not transported: …» line
            print(p.stderr, end="", file=sys.stderr)
    branch = v["headRefName"]
    if not keep and branch.startswith(prefix) and sh("git", "-C", main, "show-ref", "--verify", "--quiet",
                                           "refs/heads/" + branch).returncode == 0:
        why = line_branch(s, url, branch)
        if why is None:
            p = sh("git", "-C", main, "branch", "-D", branch)
            if p.returncode:
                fail("branch -D", p)
        elif why != LINE_BRANCH:
            print(f"branch {branch} {why}")
    print(f"PR #{n} {url} land: done")
    if promote and (base or target) == target:
        print(promotion(target, promote[0]))
    return 0


def promotion(base, nxt):
    """The report line of the next promotion step; the command is for the user, nothing runs it."""
    return f"promotion: {base} → {nxt}: sdd-pr.py promote {shlex.quote(base)} {shlex.quote(nxt)}"


def version(rest):
    """Sort key of the part after the prefix: the leading dotted number, then a plain release above a suffix (-rc1)."""
    m = re.match(r"v?(\d+(?:\.\d+)*)(.*)", rest)
    return (tuple(int(x) for x in m.group(1).split(".")), not m.group(2), rest) if m else ((), False, rest)


def resolve(to):
    """<to> itself, or for `<prefix>*` the newest origin branch with that prefix by version; none: exit 1."""
    if not to.endswith("*"):
        return to
    p = sh("git", "ls-remote", "--heads", "origin", to)
    if p.returncode:
        die("git ls-remote: " + p.stderr.strip())
    names = [ln.split("refs/heads/", 1)[1] for ln in p.stdout.splitlines() if "refs/heads/" in ln]
    names = [x for x in names if x.startswith(to[:-1])]
    if not names:
        die(f"no branch matches {to} on origin")
    return max(names, key=lambda x: version(x[len(to) - 1:]))


def cmd_promote(frm, to):
    bad = [x for x in (frm, to) if bad_name(x)]
    if bad:
        die("not a branch name: " + ", ".join(map(refused, bad)))
    to = resolve(to)
    p = sh("gh", "pr", "list", "--head", frm, "--base", to, "--state", "open", "--json", "number,url")
    if p.returncode:
        die("gh pr list: " + p.stderr.strip())
    try:
        prs = json.loads(p.stdout or "[]")
        n, url = (prs[0]["number"], prs[0]["url"]) if prs else (None, None)
    except (ValueError, TypeError, KeyError, IndexError):
        die("gh pr list: not JSON: " + p.stdout[:200])
    if not prs:
        p = sh("gh", "pr", "create", "--base", to, "--head", frm, "--title", f"Promote {frm} to {to}",
               "--body", f"Promotion {frm} → {to}, opened by sdd-pr.py; merged by a person")
        if p.returncode:
            die("gh pr create: " + p.stderr.strip())
        url = p.stdout.strip().splitlines()[-1]
        n = number(url)
    print(f"PR #{n} {url} {frm} → {to}: open, not merged")
    return 0


def main(a):
    if a[:1] == ["ship"] and len(a) == 5:
        return cmd_ship(*a[1:])
    if a[:1] == ["land"] and len(a) == 5 and a[4] in ("squash", "merge", "rebase", AFTER):
        return cmd_land(*a[1:])
    if a[:1] == ["overwrites"] and len(a) == 3:
        return cmd_overwrites(*a[1:])
    if a[:1] == ["promote"] and len(a) == 3:
        return cmd_promote(*a[1:])
    if a[:1] == ["open"] and len(a) == 4:
        return cmd_open(*a[1:])
    if a[:1] == ["merge"] and len(a) in (4, 6) and a[2] in ("squash", "merge", "rebase") \
            and (len(a) == 4 or a[4] == "--title"):
        return cmd_merge(*a[1:4], *a[5:])
    if a[:1] == ["wait"] and len(a) >= 2:
        opt, rest = {"--timeout": None, "--interval": 15.0, "--stuck": None}, a[2:]
        try:  # ValueError is caught only while parsing arguments: a gh failure inside the command is code 1, not 2
            while rest:
                if rest[0] not in opt or len(rest) < 2:
                    raise ValueError
                opt[rest[0]], rest = float(rest[1]), rest[2:]
        except ValueError:
            die(USAGE, 2)
        (timeout, stuck, _), line = ci_limits(pr_settings(main_folder() or "."), opt["--timeout"], opt["--stuck"])
        if line:
            print(line, file=sys.stderr)
        return cmd_wait(a[1], timeout, opt["--interval"], stuck)
    die(USAGE, 2)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
