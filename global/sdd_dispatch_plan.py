#!/usr/bin/env python3
"""Dispatcher queue: which open changes to launch now.

Run: sdd_dispatch_plan.py <MAIN> [--running id1,id2,...] [--waiting id1,id2,...] [--ignore-dep id:name]...
        [--shared path]...

--running: orchestrators at work; --waiting: waiting for merge (status accepted, the branch went to CI).
An id in both lists is running; an id that is not an open change is dropped.

Ready: no CLAIM or WAITING, no branch <delivery.branch-prefix><id> (default change/<id>), every Depends On archived, the change folder committed
(otherwise the reason «not committed»: a worktree made from a commit would not see it).
In pr mode (delivery.mode) with a remote origin, «not pushed»: the folder has local commits origin/<main> lacks and another
text than there (a worktree starts from origin/<main>); <main> is delivery.base, else origin/HEAD, else the current branch.
There too, «closed on origin/<main>: update the local branch»: origin/<main> has removed the folder, no local commit on it is
absent there.
A git call that failed: «git failed: git <subcommand>», the first of branch, worktree, status, the push check, check-ignore.
Reasons in order: «git failed», branch («not merged»), CLAIM, WAITING, «not committed», «not pushed» or «closed on origin/<main>», dependencies.
Dependencies: a name that is neither an open change nor archived is «unknown dependency: <name>»
(«(a spec, not a change)» if <root>/specs/<name> exists), then after «; » «depends on <open ones>».
The value none, -, — (any case, with .,:; after it) first in the Depends On item means no dependencies.
--ignore-dep id:name does not count the name as a dependency of that change; --shared path adds a shared path (like «Shared:»).
CLAIM abandoned: session=<id> and the session files in ~/.claude/hook-state have not changed for 60 minutes or are missing;
a label without an id is 12 hours old or more. The script does not remove the label: the owner decides.
Process root: solo-sdd/ if it holds project.md, specs/ or changes/, else openspec/ (then the last line is the import hint).
Artifacts outside git: if the process root, AGENTS.md or CLAUDE.md is ignored, the line «Artifacts outside git: <paths>» is printed.
A hard conflict of two changes: a shared requirement (capability, name) or a shared file from Impact.
Conflicts are checked against running, waiting-for-merge and already granted changes.
Shared paths give no conflict: COMMON and dispatch.shared of solo-sdd/config, else the «Shared:» item of the AGENTS.md
section «Working copy»; a path ending in / makes every file under it shared. Pairs launched over a shared path are «together:» lines.
Limit: dispatch.limit of solo-sdd/config, else the «Orchestrators: <number>» item of the AGENTS.md section «Working copy»,
else the settings default (2). A broken solo-sdd/config: exit 1 with the file, the line and the reason.
Places are taken by running changes and only by those waiting for merge beyond the limit: free =
limit - running - max(0, waiting for merge - limit). First line: «limit: N, running: K, waiting for merge: W».
Order: by the number of open changes that depend on this one (directly or through a chain), then by id.
Second line: «loopback: ok» or «loopback: blocked: <error>»: a listen and a connect on 127.0.0.1, once per call,
the timeout LOOPBACK_TIMEOUT; a sandbox may deny them. dispatch.loopback: on (solo-sdd/config, else the item «Loopback:
needed» of the AGENTS.md section «Commands» or «Working copy»: the project's tests need local sockets) makes it
«loopback: blocked (needed by the project): <error>».
Third line: «delivery: pr (<source>), merge: <squash|merge|rebase> (<source>)» (delivery.merge, the PR method), in local mode
«delivery: local (<source>), local merge: <merge|squash|rebase> (<source>)» (delivery.local-merge, what land-local uses): each from solo-sdd/config (file),
else the «Mode:» and «Merge:» items of the AGENTS.md section «Delivery» with an allowed value (AGENTS.md), else the team
default under mode: team (mode), else the settings default (default: nothing names it); the local merge comes only
from solo-sdd/config (file) or the settings default (default).
"""
import os
import re
import socket
import subprocess
import sys
import time

COMMON = {"AGENTS.md", "CLAUDE.md", "docs/waiting.md", "CHANGELOG.md"}
NO_DEPS = {"none", "-", "—"}
STATE = os.path.join(os.path.expanduser("~"), ".claude", "hook-state")
SESSION_SILENCE = 3600
IMPORT_HINT = "process in openspec/: run solo-sdd import openspec"
LABEL_AGE = 12 * 3600
LOOPBACK_TIMEOUT = 1.0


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


def text(p):
    try:
        with open(p, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def sections(src, title):
    """Lines of the "## title" section up to the next "## "."""
    out, inside = [], False
    for ln in src.splitlines():
        if ln.startswith("## "):
            inside = ln.strip() == "## " + title
        elif inside:
            out.append(ln)
    return out


def is_none(v):
    """The «no dependencies» value: none, -, — (with .,:;) or empty."""
    return v.rstrip(".,:;").lower() in NO_DEPS or v in ("", ".")


def parse_deps(lines):
    """Names from "Depends On": values in backquotes, else the first word of the item; notes in parentheses do not interfere."""
    deps = []
    for ln in lines:
        s = ln.strip().lstrip("-* ")
        vals = s.split("`")[1::2] or [v.split()[0] for v in s.split(",") if v.split()]
        head = s.split("`")[0].replace(",", " ").split()
        if head and is_none(head[0]):
            continue
        for i, v in enumerate(vals):
            v = v.strip()
            if is_none(v):
                if i == 0:
                    break
            elif re.fullmatch(r"[\w.-]+", v):
                deps.append(v)
    return deps


def is_file(v, main):
    if " " in v or "*" in v or v.endswith("/") or not ("/" in v or re.search(r"\.[A-Za-z0-9]+$", v)):
        return False
    return not os.path.isdir(os.path.join(main, v))


def is_common(v, common):
    """The path is named in common or lies under a directory from there (value ending in /)."""
    return v in common or any(p.endswith("/") and v.startswith(p) for p in common)


# A copy of a block of global/work_hooks.py (this script is deployed alone): edit it there, then run
# python3 scripts/sync_blocks.py.
# process-root:begin
TREE_MARKS = ("project.md", "specs", "changes")


def process_root(project):
    """`solo-sdd` when the project holds that tree (project.md, specs/ or changes/), else `openspec`, read until import.
    solo_sdd/process_format.py (find_tree) keeps the same rule in its own form."""
    return "solo-sdd" if any(os.path.exists(os.path.join(project, "solo-sdd", n)) for n in TREE_MARKS) else "openspec"
# process-root:end


def spec_names(main):
    """Names of the specs subfolders of the process root; no folder means empty."""
    d = os.path.join(main, process_root(main), "specs")
    try:
        return {n for n in os.listdir(d) if os.path.isdir(os.path.join(d, n))}
    except OSError:
        return set()


def apply_ignores(changes, pairs):
    """A copy of changes without the pairs (id, name) in deps; other changes and missing ids are untouched."""
    pairs = set(pairs)
    return {cid: dict(c, deps=[d for d in c["deps"] if (cid, d) not in pairs])
            for cid, c in changes.items()}


def agents_section(main, values):
    """Shared paths: COMMON and dispatch.shared of values; names the pre-English keywords and the item values the
    settings left out of AGENTS.md on stderr."""
    agents = os.path.join(main, "AGENTS.md")
    found = migrate_agents(text(agents))[1]
    if found:
        print(migrate_hint(agents, found), file=sys.stderr)
    for ln in working_items(agents_text(main))[1]:
        print(ln, file=sys.stderr)
    return set(COMMON) | {v.strip() for v in values["dispatch.shared"][0].split(",") if v.strip()}


def loopback_needed(main):
    """The project declares that its tests need local sockets: dispatch.loopback on (solo-sdd/config, else the item
    «Loopback: needed» of the AGENTS.md section «Commands» or «Working copy»)."""
    return read_settings(main)["dispatch.loopback"][0] == "on"


class GitFailed(Exception):
    """A git call the plan relies on failed; the text is the waiting reason."""


def run_git(main, *args, no=()):
    """The finished git call; an exit code other than 0 and the codes of `no` (a plain «no») raises GitFailed."""
    r = subprocess.run(["git", "-C", main] + list(args), capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if r.returncode != 0 and r.returncode not in no:
        raise GitFailed("git failed: git " + args[0])
    return r


def has_branch(main, cid, prefix="change/"):
    return bool(run_git(main, "branch", "--list", prefix + cid).stdout.strip())


def uncommitted(main, cid):
    """The change folder has untracked or uncommitted files (status does not show ignored ones)."""
    return bool(run_git(main, "status", "--porcelain", "--untracked-files=all", "--",
                        process_root(main) + "/changes/" + cid).stdout.strip())


def unpushed(main, cid, base=""):
    """The waiting reason of the push check, or "": «not pushed» when the change folder has local commits that
    origin/<main> lacks and another text than there, «closed on origin/<main>» when it has none and the folder is gone
    there. <main> is base (delivery.base), else the branch of origin/HEAD, else the current one. Without origin, ""."""
    if "origin" not in run_git(main, "remote").stdout.split():
        return ""
    if not base:
        head = run_git(main, "symbolic-ref", "-q", "refs/remotes/origin/HEAD", no=(1,)).stdout.strip()
        base = head[len("refs/remotes/origin/"):]
    if not base:
        base = run_git(main, "symbolic-ref", "-q", "HEAD", no=(1,)).stdout.strip()[len("refs/heads/"):]
    ref = "refs/remotes/origin/" + base
    if not base or run_git(main, "rev-parse", "--verify", "-q", ref, no=(1,)).returncode:
        return "not pushed"
    path = process_root(main) + "/changes/" + cid
    # a squash merge leaves the local commits with the same text; a remote that is ahead, another text without commits
    if not run_git(main, "diff", "--quiet", ref, "HEAD", "--", path, no=(1,)).returncode:
        return ""
    if run_git(main, "rev-list", "-1", ref + "..HEAD", "--", path).stdout.strip():
        return "not pushed"
    # the texts differ, so a folder absent there is one HEAD has
    if run_git(main, "ls-tree", ref, "--", path).stdout.strip():
        return ""
    return "closed on origin/%s: update the local branch" % base


def ignored_artifacts(main):
    """Git-ignored ones from the process root, AGENTS.md, CLAUDE.md; without matches, empty."""
    return run_git(main, "check-ignore", "--", process_root(main) + "/", "AGENTS.md", "CLAUDE.md", no=(1,)).stdout.split()


def worktree_of(main, cid, prefix="change/"):
    """Path of the worktree of branch <prefix><id>, or an empty string."""
    path = ""
    for ln in run_git(main, "worktree", "list", "--porcelain").stdout.splitlines():
        if ln.startswith("worktree "):
            path = ln[len("worktree "):]
        elif ln == "branch refs/heads/" + prefix + cid:
            return path
    return ""


def git_state(main, cid, values):
    """What git says about a change; after a failed call only its reason, as git_failed."""
    prefix = values["delivery.branch-prefix"][0]
    try:
        return {"branch": has_branch(main, cid, prefix), "worktree": worktree_of(main, cid, prefix),
                "uncommitted": uncommitted(main, cid),
                "unpushed": unpushed(main, cid, values["delivery.base"][0]) if values["delivery.mode"][0] == "pr" else ""}
    except GitFailed as e:
        return {"branch": False, "git_failed": str(e)}


def abandoned(claim):
    """The waiting reason for an abandoned marker, or None. Could not read means not abandoned: not asking about a live one matters more."""
    now = time.time()
    try:
        born = os.path.getmtime(claim)
        with open(claim, encoding="utf-8", errors="replace") as f:
            m = re.search(r"session=([\w-]+)", f.read())
        if not m:
            return "CLAIM abandoned: label %d h" % ((now - born) / 3600) if now - born >= LABEL_AGE else None
        marks = []
        for suffix in ("json", "claims"):
            try:
                marks.append(os.path.getmtime(os.path.join(STATE, "%s.%s" % (m.group(1), suffix))))
            except FileNotFoundError:
                pass
    except OSError:
        return None
    if marks and now - max(marks) < SESSION_SILENCE:
        return None
    return "CLAIM abandoned: session %s silent %d h" % (m.group(1)[:8], (now - max(marks or [born])) / 3600)


def read_project(main, shared=()):
    """Disk -> (changes, archived, limit); changes: id -> {claim, waiting, deps, reqs, files, shared} and git_state."""
    base = os.path.join(main, process_root(main), "changes")
    if not os.path.isdir(base):
        raise OSError("no folder " + base)
    values = read_settings(main)
    common, limit = agents_section(main, values), int(values["dispatch.limit"][0])
    common |= set(shared)
    archived = set()
    arch = os.path.join(base, "archive")
    if os.path.isdir(arch):
        archived = {re.sub(r"^\d{4}-\d{2}-\d{2}-", "", d) for d in os.listdir(arch)
                    if os.path.isdir(os.path.join(arch, d))}
    changes = {}
    for cid in sorted(os.listdir(base)):
        d = os.path.join(base, cid)
        prop = os.path.join(d, "proposal.md")
        if cid == "archive" or not os.path.isfile(prop):
            continue
        src = text(prop)
        reqs = set()
        sd = os.path.join(d, "specs")
        for cap in sorted(os.listdir(sd)) if os.path.isdir(sd) else []:
            for ln in text(os.path.join(sd, cap, "spec.md")).splitlines():
                m = re.search(r"###\s*Requirement:\s*(.+?)`?\s*$", ln)
                if m:
                    reqs.add((cap, m.group(1)))
        files, shared = set(), set()
        for ln in sections(src, "Impact"):
            for v in ln.split("`")[1::2]:
                if is_common(v, common):
                    shared.add(v)
                elif is_file(v, main):
                    files.add(v)
        changes[cid] = {
            "claim": os.path.exists(os.path.join(d, "CLAIM")),
            "abandoned": abandoned(os.path.join(d, "CLAIM")),
            "waiting": os.path.exists(os.path.join(d, "WAITING")),
            "deps": parse_deps(sections(src, "Depends On")),
            "reqs": reqs, "files": files, "shared": shared,
            **git_state(main, cid, values),
        }
    return changes, archived, limit


def dependents(changes):
    """id -> number of open changes that depend on it directly or through a chain (cycles are safe)."""
    rev = {}
    for cid, c in changes.items():
        for d in c["deps"]:
            rev.setdefault(d, set()).add(cid)
    out = {}
    for cid in changes:
        seen, todo = set(), [cid]
        while todo:
            for n in rev.get(todo.pop(), ()):
                if n not in seen and n != cid:
                    seen.add(n)
                    todo.append(n)
        out[cid] = len(seen)
    return out


def conflict(a, b):
    """Reason for a hard conflict of change a with b, or None."""
    for cap, name in sorted(a["reqs"] & b["reqs"]):
        return "requirement %s/%s" % (cap, name)
    for f in sorted(a["files"] & b["files"]):
        return "file " + f
    return None


def busy(changes, running=(), waiting=()):
    """(running, waiting for merge) among open changes without repeats; an id in both lists counts as running."""
    run = [r for r in dict.fromkeys(running) if r in changes]
    wait = [w for w in dict.fromkeys(waiting) if w in changes and w not in run]
    return run, wait


def plan(changes, archived, limit, running=(), specs=(), waiting=(), prefix="change/"):
    """Pure planning -> (issued in order, [(id, reason)]); prefix: the change branch prefix in the reasons."""
    run, wait = busy(changes, running, waiting)
    over = max(0, len(wait) - limit)
    cands = [c for c in changes if c not in run and c not in wait]
    waits, ready = [], []
    for cid in cands:
        c = changes[cid]
        miss = [d for d in c["deps"] if d not in archived]
        if c.get("git_failed"):
            waits.append((cid, c["git_failed"]))
        elif c["branch"]:
            wt = c.get("worktree")
            waits.append((cid, "not merged: branch " + prefix + cid + (", worktree " + wt if wt else "")))
        elif c["claim"]:
            waits.append((cid, c.get("abandoned") or "CLAIM"))
        elif c["waiting"]:
            waits.append((cid, "WAITING"))
        elif c.get("uncommitted"):
            waits.append((cid, "not committed"))
        elif c.get("unpushed"):
            waits.append((cid, c["unpushed"]))
        elif miss:
            unknown = [d + (" (a spec, not a change)" if d in specs else "") for d in miss if d not in changes]
            opened = [d for d in miss if d in changes]
            waits.append((cid, "; ".join(([("unknown dependency: " + ", ".join(unknown))] if unknown else [])
                                         + (["depends on " + ", ".join(opened)] if opened else []))))
        else:
            ready.append(cid)
    cnt = dependents(changes)
    ready.sort(key=lambda i: (-cnt[i], i))
    granted = []
    for cid in ready:
        why = None
        for o in run + wait + granted:
            r = conflict(changes[cid], changes[o])
            if r:
                why = "conflict with %s: %s" % (o, r)
                break
        if why is None and limit - len(run) - over - len(granted) <= 0:
            why = "limit"
        if why:
            waits.append((cid, why))
        else:
            granted.append(cid)
    return granted, waits


def together(changes, granted, running, waiting=()):
    """«together:» lines: pairs of a granted change with a granted, running or waiting one over a shared path."""
    out = []
    run, wait = busy(changes, running, waiting)
    run = run + wait
    for i, a in enumerate(granted):
        for b in granted[i + 1:] + run:
            paths = sorted(changes[a]["shared"] & changes[b]["shared"])
            if paths:
                out.append("together: %s and %s — %s" % (a, b, ", ".join(paths)))
    return out


def loopback(needed=False):
    """«ok» or «blocked: <error>» («blocked (needed by the project): <error>» if needed): listen on a free 127.0.0.1 port and connect to it."""
    try:
        with socket.socket() as srv:
            srv.bind(("127.0.0.1", 0))
            srv.listen(1)
            with socket.create_connection(srv.getsockname(), timeout=LOOPBACK_TIMEOUT):
                return "ok"
    except OSError as e:
        return "blocked%s: %s" % (" (needed by the project)" if needed else "", str(e) or type(e).__name__)


def render(granted, waits, limit, running, pairs=(), outside=(), waiting=(), probe=None, deliver=None):
    out = ["limit: %d, running: %d, waiting for merge: %d" % (limit, len(running), len(waiting))]
    if probe is not None:
        out.append("loopback: " + probe)
    if deliver:
        label, key = ("local merge", "delivery.local-merge") if deliver["delivery.mode"][0] == "local" else ("merge", "delivery.merge")
        out.append("delivery: %s (%s), %s: %s (%s)" % (deliver["delivery.mode"] + (label,) + deliver[key]))
    out += ["launch: " + (" ".join(granted) or "none")] + list(pairs)
    if outside:
        out.append("Artifacts outside git: " + ", ".join(outside))
    if waits:
        out.append("waiting:")
        out += ["  %s — %s" % w for w in waits]
    return "\n".join(out)


def main(argv):
    args, running, waiting, ignores, shared = [], [], [], [], []
    it = iter(argv)
    for a in it:
        if a == "--running":
            running = [x for x in next(it, "").split(",") if x]
        elif a == "--waiting":
            waiting = [x for x in next(it, "").split(",") if x]
        elif a == "--ignore-dep":
            cid, _, name = next(it, "").partition(":")
            ignores.append((cid, name))
        elif a == "--shared":
            shared.append(next(it, "").lstrip("/"))
        else:
            args.append(a)
    if len(args) != 1 or not all(all(i) for i in ignores) or not all(shared):
        print("Run: sdd_dispatch_plan.py <MAIN> [--running id1,id2] [--waiting id1,id2] [--ignore-dep id:name]..."
              " [--shared path]...\n--running: orchestrators at work; --waiting: waiting for merge (status accepted,"
              " the branch went to CI): conflicts as for running ones, a place only beyond the limit", file=sys.stderr)
        return 2
    try:
        changes, archived, limit = read_project(os.path.abspath(args[0]), shared)
        deliver = read_settings(os.path.abspath(args[0]))
    except (OSError, ValueError) as e:
        print("read error: %s" % e, file=sys.stderr)
        return 1
    outside = []
    try:
        outside = ignored_artifacts(os.path.abspath(args[0]))
    except GitFailed as e:
        for c in changes.values():
            c.setdefault("git_failed", str(e))
    granted, waits = plan(apply_ignores(changes, ignores), archived, limit, running,
                          spec_names(os.path.abspath(args[0])), waiting, deliver["delivery.branch-prefix"][0])
    run, wait = busy(changes, running, waiting)
    print(render(granted, waits, limit, run, together(changes, granted, run, wait),
                 outside, wait, loopback(deliver["dispatch.loopback"][0] == "on"), deliver))
    if process_root(os.path.abspath(args[0])) == "openspec":
        print(IMPORT_HINT)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
