#!/usr/bin/python3
"""Claude Code workflow hooks. Subcommands: context, subagent-context, guard, claims, stop, beat, end, status.

Source of the requirements: analysis of sessions 2026-09-16..2026-10-15 (repeated "read agents md",
"continue", "archive", "who will merge", "status?", secrets, expensive models).
Any internal error lets the action through (fail-open) and is written to hook-state/errors.log, except in the
secret checks of `guard` (guard_env_write, guard_env_read, guard_secrets_bash), the input they are built from and
input `guard` cannot read: those secret checks fail closed and refuse the call.
"""
import datetime
import fnmatch
import glob
import hashlib
import json
import os
import re
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import unicodedata

HOME = os.path.expanduser("~")
HERE = os.path.dirname(os.path.realpath(__file__))
STATE = os.path.join(HOME, ".claude", "hook-state")
TMP_ROOTS = ("/tmp", "/private/tmp", "/var/folders", "/private/var/folders")
BROWSER_TOOLS = ("mcp__claude-in-chrome__", "mcp__agent-browser__", "mcp__peekaboo__")
BROWSER_SKILLS = ("ui-check", "agent-browser", "claude-in-chrome", "webapp-testing", "run", "web-perf")
# Built-in browser signs; the `browser` key of model-policy.json adds to them (browser_signs) and cannot remove one.
BROWSER_BASH = ("agent-browser", "playwright", "puppeteer", "--headless", "chrome-devtools", "screencapture",
                "--remote-debugging-port", "json/version", "webSocketDebuggerUrl")
ENV_NAME = r"(?:[\w.-]*\.env|\.env\.(?!(?:example|sample|template|dist)(?![\w.-]))[\w.-]+)(?![\w.-])"
ENV_FILE = r"(?:[^\s;&|'\"<>]*/)?" + ENV_NAME
# A search of Bash text starts a name only where a [\w.-] run starts: ENV_FILE's folder part never changes whether a search
# matches (a name after "/" starts a run too), and searching with it backtracks quadratically on a long token without "/".
ENV_SEARCH = r"(?<![\w.-])" + ENV_NAME
SECRET_WORDS = {"KEY", "TOKEN", "SECRET", "PASSWORD", "PASSWD", "WEBHOOK", "CREDENTIAL"}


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


# ---------- common ----------

def log_error(cmd, e):
    try:
        os.makedirs(STATE, exist_ok=True)
        with open(os.path.join(STATE, "errors.log"), "a") as f:
            f.write("%s %s %r\n" % (datetime.datetime.now().isoformat(timespec="seconds"), cmd, e))
    except Exception:
        pass


def reply_language(root):
    """reply.language of solo-sdd/config, else SOLO_SDD_REPLY_LANG, else the default; a broken file: the defaults and a log line."""
    root = config_folder(root)
    try:
        value, source = read_settings(root)["reply.language"]
    except Exception as e:
        log_error("stop settings %s" % root, e)
        value, source = effective({})["reply.language"]
    return value if source == "file" else os.environ.get("SOLO_SDD_REPLY_LANG") or value


def gate_settings(root):
    """The settings in effect of the project at root; no root, or a broken file (with a log line): the defaults, so
    every gate stays on."""
    root = config_folder(root)
    try:
        return read_settings(root) if root else effective({})
    except Exception as e:
        log_error("hook settings %s" % root, e)
        return effective({})


def gate_setting(root, key):
    return gate_settings(root)[key][0]


def change_project(cdir):
    """The project folder of a change folder <project>/<tree>/changes/<id>."""
    return os.path.dirname(os.path.dirname(os.path.dirname(cdir)))


def no_locks():
    """The environment of a git read without the optional index lock: git status holds it through its whole walk, and a
    git killed by the timeout leaves the empty .git/index.lock behind, which stops every later commit."""
    return dict(os.environ, GIT_OPTIONAL_LOCKS="0")


def sh(args, cwd=None, timeout=5):
    try:
        r = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=timeout,
                           stdin=subprocess.DEVNULL, env=no_locks())
        return r.stdout if r.returncode == 0 else ""
    except Exception:
        return ""


def git_strict(args, cwd=None, timeout=5):
    """Like sh, but a git failure (non-zero code, timeout) raises: a status check must not guess on failure."""
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=timeout,
                          stdin=subprocess.DEVNULL, env=no_locks(), check=True).stdout


_roots = {}


def git_root(path):
    d = path if os.path.isdir(path) else os.path.dirname(path)
    while d and not os.path.isdir(d):
        d = os.path.dirname(d)
    if d not in _roots:
        out = sh(["git", "rev-parse", "--show-toplevel"], cwd=d or None).strip()
        _roots[d] = nfc(os.path.realpath(out)) if out else None
    return _roots[d]


def nfc(path):
    # git on macOS returns paths in NFD (a letter + combining mark), Claude in NFC; without this, folders with such letters look "foreign"
    return unicodedata.normalize("NFC", path)


def under(path, root):
    path, root = nfc(os.path.realpath(path)), nfc(os.path.realpath(root))
    return path == root or path.startswith(root.rstrip("/") + "/")


def emit(obj):
    sys.stdout.write(json.dumps(obj, ensure_ascii=False))


def state_path(sid, suffix="json"):
    os.makedirs(STATE, exist_ok=True)
    return os.path.join(STATE, "%s.%s" % (re.sub(r"[^\w-]", "_", sid or "nosession"), suffix))


def load_state(sid):
    try:
        with open(state_path(sid)) as f:
            return json.load(f)
    except Exception:
        return {}


def save_state(sid, st):
    p = state_path(sid)
    tmp = p + ".%d.tmp" % os.getpid()
    with open(tmp, "w") as f:
        json.dump(st, f, ensure_ascii=False)
    os.replace(tmp, p)


def read_head(path, limit):
    try:
        with open(path, errors="replace") as f:
            text = f.read(limit + 1)
    except Exception:
        return None
    return text if len(text) <= limit else text[:limit] + "\n…[cut by the hook]"


# ---------- context: SessionStart ----------

def done_tasks(text):
    return len(re.findall(r"^\s*- \[[xX]\]", text, re.M))


IMPORT_HINT = "process in openspec/: run solo-sdd import openspec"
CHANGE_FILE = re.compile(r"(.*)/(openspec|solo-sdd)/changes/([^/]+)/(.+)$")


# The source of the process-root block; its copies in the other scripts are written by scripts/sync_blocks.py.
# process-root:begin
TREE_MARKS = ("project.md", "specs", "changes")


def process_root(project):
    """`solo-sdd` when the project holds that tree (project.md, specs/ or changes/), else `openspec`, read until import.
    solo_sdd/process_format.py (find_tree) keeps the same rule in its own form."""
    return "solo-sdd" if any(os.path.exists(os.path.join(project, "solo-sdd", n)) for n in TREE_MARKS) else "openspec"
# process-root:end


def change_file(path):
    """(change folder, name, path inside it) of a file under the process root's changes/, else None."""
    m = CHANGE_FILE.match(nfc(os.path.realpath(path)))
    if not m or process_root(m.group(1)) != m.group(2):
        return None
    return "%s/%s/changes/%s" % m.group(1, 2, 3), m.group(3), m.group(4)


def process_changes(root):
    base = os.path.join(root, process_root(root), "changes")
    if not os.path.isdir(base):
        return []
    rows = []
    for name in sorted(os.listdir(base)):
        d = os.path.join(base, name)
        if name == "archive" or not os.path.isdir(d):
            continue
        tasks = read_head(os.path.join(d, "tasks.md"), 200000) or ""
        done = done_tasks(tasks)
        todo = len(re.findall(r"^\s*- \[ \]", tasks, re.M))
        marks = []
        for flag in ("CLAIM", "WAITING"):
            body = read_head(os.path.join(d, flag), 200)
            if body is not None:
                marks.append("%s: %s" % (flag, body.strip().splitlines()[0] if body.strip() else "empty"))
        rows.append("- %s — tasks %d/%d%s" % (name, done, done + todo, ("; " + "; ".join(marks)) if marks else ""))
    return rows


# integration-reader:begin
# needs: import os, stat, unicodedata; refused of the settings block
# An integration is a folder <name>/ holding a file `integration` of `key: value` lines (# starts a comment), found in
# the project's solo-sdd/integrations/ and the owner's ~/.local/share/solo-sdd/integrations/; the project one wins.
INTEGRATION_FILE = "integration"
INTEGRATION_SOURCES = (("project", "solo-sdd/integrations"), ("owner", "~/.local/share/solo-sdd/integrations"))
INTEGRATION_POINTS = ("checks", "review", "ship", "audit")
INTEGRATION_NEEDS = (("checks", "command"), ("ship", "command"), ("review", "material"), ("audit", "material"))
# key -> default; None: required. points, applies and tags read as lists, timeout and output as whole numbers
INTEGRATION_FIELDS = {"name": None, "about": None, "points": None, "command": "", "material": "", "applies": "",
                      "requires": "", "mode": "advice", "missing": "warn", "timeout": "120", "output": "20", "tags": ""}
INTEGRATION_CHOICES = {"mode": ("gate", "advice"), "missing": ("warn", "fail")}
INTEGRATION_MAX_BYTES = 65536
INTEGRATION_MAX_DIGITS = 9  # of timeout and output: int() of a longer run may raise, a larger wait overflows
INTEGRATION_PROGRAM_CHARS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._+-"


class IntegrationError(ValueError):
    pass


def integration_name(name):
    """True for lowercase ASCII letters, digits and -, not starting with -."""
    return bool(name) and name[0] != "-" and all(c in "abcdefghijklmnopqrstuvwxyz0123456789-" for c in name)


def integration_shown(name):
    """A folder name as it may be printed: a valid name as it is, any other as an ASCII escape (no control, bidi or
    undecodable character reaches the terminal)."""
    return name if integration_name(name) else ascii(name)


def _outside(path):
    """True for a path that leaves the folder it is read from, or one the lists would split."""
    return (not path or path.startswith(("/", "-")) or ".." in path.split("/")
            or any(c in path for c in " \t\\,"))


def _integration_value(key, value, folder, base):
    """The read value of one key; IntegrationError (without the place) naming the allowed values."""
    if key == "name":
        if value != folder or not integration_name(value):
            raise IntegrationError("name takes the folder name %s (lowercase letters, digits and -), not %r"
                                   % (folder, value))
        return value
    if key in ("about", "command"):
        if key == "about" and not value:
            raise IntegrationError("about takes a line of text, not ''")
        return value
    if key in INTEGRATION_CHOICES:
        if value not in INTEGRATION_CHOICES[key]:
            raise IntegrationError("%s takes %s, not %r" % (key, ", ".join(INTEGRATION_CHOICES[key]), value))
        return value
    if key in ("timeout", "output"):
        digits = value.lstrip("0")
        if not (value.isascii() and value.isdigit()) or not 1 <= len(digits) <= INTEGRATION_MAX_DIGITS:
            raise IntegrationError("%s takes a whole number from 1 to %s, not %r" % (key, "9" * INTEGRATION_MAX_DIGITS, value))
        return int(digits)
    if key == "requires":
        if value.startswith("-") or any(c not in INTEGRATION_PROGRAM_CHARS for c in value):
            raise IntegrationError("requires takes one program name, not %r" % value)
        return value
    items = [i.strip() for i in value.split(",")] if key in ("points", "applies", "tags") else [value]
    items = [i for i in items if i]
    if key == "tags":
        if any(not integration_name(i) for i in items) or len(set(items)) < len(items):
            raise IntegrationError("tags takes names (lowercase letters, digits and -), each once, separated by commas, "
                                   "not %r" % value)
        return items
    if key == "points":
        if not items or any(i not in INTEGRATION_POINTS for i in items) or len(set(items)) < len(items):
            raise IntegrationError("points takes %s, each once, separated by commas, not %r"
                                   % (", ".join(INTEGRATION_POINTS), value))
        return items
    if key == "applies":
        if any(_outside(i) for i in items):
            raise IntegrationError("applies takes globs of repository paths, separated by commas (no spaces, \\ or "
                                   ".., not starting with / or -), not %r" % value)
        return items
    if not value:  # material
        return ""
    real = os.path.realpath(os.path.join(base, value)) if base else ""
    inside = not base or real.startswith(os.path.realpath(base) + os.sep)
    if _outside(value) or os.path.normpath(value) == "." or not inside:
        raise IntegrationError("material takes a path inside the integration folder, not %r" % value)
    return value


def parse_integration(text, folder, where, base=None):
    """{key: value} of an `integration` file text with every default; folder is the folder name, where the path the
    errors name, base the folder path a `material` link is resolved in (None: not resolved). IntegrationError names
    <where>:<line> and the key, or <where> and the key for a missing one."""
    found = {}
    for n, line in enumerate(text.split("\n"), 1):
        line, at = line[:-1] if line.endswith("\r") else line, "%s:%d" % (where, n)
        bad = [c for c in line if c != "\t" and unicodedata.category(c) in ("Cc", "Cf", "Zl", "Zp")]
        if bad:
            raise IntegrationError("%s: a control character U+%04X in the line" % (at, ord(bad[0])))
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        key, colon, value = s.partition(":")
        key, value = key.strip(), value.strip()
        if not colon or not key:
            raise IntegrationError('%s: not "key: value"' % at)
        if key not in INTEGRATION_FIELDS:
            raise IntegrationError("%s: unknown key %s; known: %s" % (at, key, ", ".join(INTEGRATION_FIELDS)))
        if key in found:
            raise IntegrationError("%s: %s is set twice" % (at, key))
        try:
            found[key] = _integration_value(key, value, folder, base)
        except IntegrationError as e:
            raise IntegrationError("%s: %s" % (at, e))
    out = {}
    for key, default in INTEGRATION_FIELDS.items():
        if key not in found and default is None:
            raise IntegrationError("%s: %s is required" % (where, key))
        out[key] = found[key] if key in found else _integration_value(key, default, folder, None)
    for point, key in INTEGRATION_NEEDS:
        if point in out["points"] and not out[key]:
            raise IntegrationError("%s: %s is required for the point %s" % (where, key, point))
    return out


def integration_text(path, where, limit):
    """The UTF-8 text of the file at path; IntegrationError naming where for a file that is missing, a link, not a
    regular file (a FIFO is not waited on), over limit bytes or not UTF-8."""
    data = b""
    if os.path.islink(path):
        raise IntegrationError("%s: a link, not the file itself" % where)
    try:
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_NOFOLLOW", 0))
        try:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise IntegrationError("%s: not a regular file" % where)
            while len(data) <= limit:
                chunk = os.read(fd, limit + 1 - len(data))
                if not chunk:
                    break
                data += chunk
        finally:
            os.close(fd)
    except OSError as e:
        raise IntegrationError("%s: %s" % (where, e.strerror or e))
    if len(data) > limit:
        raise IntegrationError("%s: larger than %d bytes" % (where, limit))
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as e:
        raise IntegrationError("%s: not UTF-8 text at byte %d" % (where, e.start))


def read_integration(folder_path, folder, where):
    """The fields of the `integration` file in folder_path; IntegrationError for a file integration_text refuses or a
    broken description."""
    text = integration_text(os.path.join(folder_path, INTEGRATION_FILE), where, INTEGRATION_MAX_BYTES)
    return parse_integration(text, folder, where, folder_path)


def find_integrations(root, home, sources=INTEGRATION_SOURCES):
    """[entry] of the sources (default: both), sorted by name, then in the order of sources: an entry is {name, source,
    dir, file, shadowed, fields, error}; a folder whose name an earlier source also holds is shadowed and not read. Every folder of a
    source is an integration and one it cannot read gets `error`, never a silent skip; a plain file is not one. A
    project folder that is a link leading out of the project, or a link to no folder, gets `error` too. A name that is
    not a valid one is kept as its ASCII escape. A source that is not a folder or cannot be listed gives an entry with
    the name "" and its error. home is the only home read; a source path may be absolute."""
    out, seen = [], set()
    for source, rel in sources:
        base = os.path.join(home, rel[2:]) if rel.startswith("~/") else os.path.join(root, rel)
        try:
            try:
                os.lstat(base)
            except (FileNotFoundError, NotADirectoryError):
                continue  # only these say it is absent: a closed folder above it is an error
            if not os.path.isdir(base):
                raise OSError("not a folder")
            names = sorted(os.listdir(base))
            os.stat(os.path.join(base, "."))  # listed but not searchable: a folder in it would look like a plain file
        except OSError as e:
            out.append({"name": "", "source": source, "dir": base, "file": rel, "shadowed": False, "fields": None,
                        "error": "%s: %s" % (rel, e.strerror or e)})
            continue
        inside, here = os.path.realpath(root) + os.sep, set()
        for raw in names:
            path, name = os.path.join(base, raw), integration_shown(raw)
            if not os.path.isdir(path) and not os.path.islink(path):
                continue
            entry = {"name": name, "source": source, "dir": path, "file": "%s/%s/%s" % (rel, name, INTEGRATION_FILE),
                     "shadowed": name in seen, "fields": None, "error": None}
            here.add(name)
            if not os.path.isdir(path):
                entry["error"] = "%s/%s: a link to no folder" % (rel, name)
            elif source == "project" and not os.path.realpath(path).startswith(inside):
                entry["error"] = "%s/%s: a link leading out of the project" % (rel, name)
            elif not entry["shadowed"]:
                try:
                    entry["fields"] = read_integration(path, name, entry["file"])
                except IntegrationError as e:
                    entry["error"] = str(e)
            out.append(entry)
        seen |= here
    order = [s for s, _ in sources]
    return sorted(out, key=lambda e: (e["name"], order.index(e["source"])))


LISTED = "integrations"  # the settings key of the enabled names
NOWHERE = "no folder in %s/ or %s/" % tuple(rel for _, rel in INTEGRATION_SOURCES)


def listed_names(value):
    return [n.strip() for n in value.split(",") if n.strip()]


def integration_errors(entries, listed, settings_file):
    """[(name, error)] a project carries, entries from find_integrations: a broken project integration or project
    source, a broken enabled owner integration, an unreadable owner source while an enabled name is not in the
    project, and an enabled name with no folder. A broken owner integration the project does not enable is not one."""
    project = {e["name"] for e in entries if e["source"] == "project" and e["name"]}
    used = {e["name"] for e in entries if e["name"] and not e["shadowed"]}
    out = [(e["name"], e["error"]) for e in entries if e["error"] and not e["shadowed"] and (
        e["source"] == "project" or e["name"] in listed or (not e["name"] and any(n not in project for n in listed)))]
    return out + [(n, "%s: listed in %s of %s, %s" % (refused(n), LISTED, settings_file, NOWHERE)) for n in listed
                  if n not in used]
# integration-reader:end


# The source of the tree-hash block is solo_sdd/integration_run.py; scripts/sync_blocks.py writes this copy.
# tree-hash:begin
# needs: import hashlib, json, os, re, shutil, stat, subprocess, tempfile; read_settings of the settings block
CHECKS_DIR = os.path.join(".local", "share", "solo-sdd", "checks")
MAX_RECORD = 4 << 20
GIT_TIMEOUT = 120


class CheckError(Exception):
    pass


def git(root, *args, env=None):
    try:
        p = subprocess.run(["git", "-C", root, *args], capture_output=True, env=env, stdin=subprocess.DEVNULL,
                           timeout=GIT_TIMEOUT)
    except subprocess.TimeoutExpired:
        raise CheckError("git %s: no answer in %d s" % (args[0], GIT_TIMEOUT))
    if p.returncode:
        raise CheckError("git %s: %s" % (args[0], p.stderr.decode("utf-8", "replace").strip()))
    return p.stdout


def tree_hash(root):
    """The git tree of the whole working copy (tracked files and untracked not ignored ones), built in a copy of the
    real index so the real one stays untouched."""
    tmp = tempfile.mkdtemp(prefix="solo-sdd-index-")
    try:
        env = dict(os.environ, GIT_INDEX_FILE=os.path.join(tmp, "index"))
        real = os.path.join(root, git(root, "rev-parse", "--git-path", "index").decode().strip())
        if os.path.exists(real):  # tracked files that match an ignore pattern stay in the tree
            # the copy keeps the index time, taken before the bytes: git rereads a file no older than the index it
            # loads, so a newer copy would hide such an edit
            st = os.stat(real)
            shutil.copyfile(real, env["GIT_INDEX_FILE"])
            os.utime(env["GIT_INDEX_FILE"], ns=(st.st_atime_ns, st.st_mtime_ns))
        git(root, "add", "-A", env=env)
        return git(root, "write-tree", env=env).decode().strip()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def repo_dir(root, home):
    """The records folder of the repository: its folder name and a short digest of its absolute path."""
    path = os.path.realpath(root)
    name = re.sub(r"[^A-Za-z0-9._-]", "_", os.path.basename(path)) or "_"
    return os.path.join(home, CHECKS_DIR, "%s-%s" % (name, hashlib.sha256(path.encode("utf-8", "surrogateescape"))
                                                     .hexdigest()[:12]))


def read_json(path):
    """The object of a JSON file; {} for a missing, truncated, too large, too deep or non-JSON file, one that is not
    an object, or one that is not a regular file (a FIFO is not waited on)."""
    try:
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))
        try:
            st = os.fstat(fd)
            if not stat.S_ISREG(st.st_mode) or st.st_size > MAX_RECORD:
                return {}
            with os.fdopen(fd, "rb") as f:
                fd = None
                data = json.loads(f.read(MAX_RECORD + 1))
        finally:
            if fd is not None:
                os.close(fd)
    except (OSError, ValueError, RecursionError):
        return {}
    return data if isinstance(data, dict) else {}


def base_ref(root):
    """The merge base of HEAD with the base branch (delivery.base, else origin's default branch), else HEAD, else None
    for a repository without commits."""
    base = read_settings(root)["delivery.base"][0]
    for ref in (["origin/" + base, base] if base else ["refs/remotes/origin/HEAD"]):
        try:
            return git(root, "merge-base", "HEAD", ref).decode().strip()
        except CheckError:
            pass
    try:
        git(root, "rev-parse", "--verify", "-q", "HEAD")
        return "HEAD"
    except CheckError:
        return None


def changed_files(root):
    """Sorted paths from the root that differ between the working copy and base_ref, untracked not ignored included; a
    renamed file by both its paths."""
    ref = base_ref(root)
    out = git(root, "diff", "--name-only", "--no-renames", "-z", "--relative", ref) if ref else git(root, "ls-files", "-z")
    out += git(root, "ls-files", "--others", "--exclude-standard", "-z")
    return sorted({os.fsdecode(p) for p in out.split(b"\0") if p})
# tree-hash:end
GIT_TIMEOUT = 10  # the hook's own bound for the block's git calls: a stop never waits on git for long


# errors:begin
def recent_errors(path, days=7):
    """(count, last line) of the hooks' errors.log lines dated within `days`, (None, reason) for a log that cannot be
    read; a line without a leading ISO time is not counted. The source is solo_sdd/doctor.py, the copy in work_hooks.py (deployed alone) is written by
    scripts/sync_blocks.py."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            lines = f.read().splitlines()
    except FileNotFoundError:
        return 0, None
    except OSError as e:
        return None, e.strerror or str(e)
    since, found = datetime.datetime.now() - datetime.timedelta(days=days), []
    for line in lines:
        try:
            t = datetime.datetime.fromisoformat(line.split(" ", 1)[0])
        except ValueError:
            continue
        if t.tzinfo:
            t = t.astimezone().replace(tzinfo=None)
        if t >= since:
            found.append(line)
    return len(found), (found[-1] if found else None)
# errors:end


def bundled_source():
    """The bundled source of find_integrations as a tuple of one, by the `_source` that solo-sdd install and sync.py push
    record in state.json (this file is laid out alone); () when it is not recorded or holds no integrations/ folder."""
    source = read_json(os.path.join(HOME, ".local", "share", "solo-sdd", "state.json")).get("_source")
    path = os.path.join(source, "integrations") if isinstance(source, str) and os.path.isabs(source) else ""
    return (("bundled", path),) if os.path.isdir(path) else ()


def cmd_context(inp):
    cwd = os.path.realpath(inp.get("cwd") or os.getcwd())
    root = git_root(cwd)
    top = root or cwd
    parts = []
    n, last = recent_errors(os.path.join(STATE, "errors.log"))
    if n:
        parts.append("hook errors: %d in the last 7 days, last: %s (%s)" % (n, last, os.path.join(STATE, "errors.log")))
    if cwd != os.path.realpath(HOME) and process_root(top) == "solo-sdd":
        try:  # its own guard, before the long parts the context limit cuts: a broken read is logged, the rest stays
            listed = listed_names(parse_settings(read_settings_text(top)).get(LISTED, ""))
            sources = INTEGRATION_SOURCES + bundled_source()
            errors = integration_errors(find_integrations(top, HOME, sources), listed, SETTINGS_FILE)
            if errors:
                lost = sources == INTEGRATION_SOURCES and errors[0][1].endswith(NOWHERE)
                parts.append("integration errors: %s%s%s" % (errors[0][1], "; bundled integrations not found, "
                             "solo-sdd install records their folder" if lost else "", "; %d in all" % len(errors) if len(errors) > 1 else ""))
        except Exception as e:
            log_error("context integrations", e)
    if cwd != os.path.realpath(HOME):
        d, seen = cwd, []
        while True:
            seen.append(d)
            if d == top or d == os.path.dirname(d) or os.path.realpath(d) == os.path.realpath(HOME):
                break
            d = os.path.dirname(d)
        for d in reversed(seen):
            if os.path.realpath(d) == os.path.realpath(HOME):
                continue
            agents = read_head(os.path.join(d, "AGENTS.md"), 12000)
            claude = read_head(os.path.join(d, "CLAUDE.md"), 12000)
            # Claude Code itself loads AGENTS.md when CLAUDE.md imports it with an @AGENTS.md line
            if agents and agents != claude and not re.search(r"(?m)^\s*@AGENTS\.md\s*$", claude or ""):
                parts.append("### %s/AGENTS.md\n%s" % (d, agents))
        tree = process_root(top)
        intent = "solo-sdd/project.md" if tree == "solo-sdd" else "openspec/config.yaml"
        for rel, limit in ((intent, 6000), ("docs/status.md", 6000)):
            body = read_head(os.path.join(top, rel), limit)
            if body:
                parts.append("### %s\n%s" % (rel, body))
        if tree == "openspec" and os.path.isdir(os.path.join(top, "openspec")):
            parts.append("### Process tree\n" + IMPORT_HINT)
    if root:
        branch = sh(["git", "branch", "--show-current"], cwd=root).strip() or "detached"
        status = sh(["git", "-c", "core.quotepath=off", "status", "--short"], cwd=root).splitlines()
        shown = "\n".join(status[:25]) + ("\n…%d more" % (len(status) - 25) if len(status) > 25 else "")
        parts.append("### git: branch %s, uncommitted paths %d\n%s" % (branch, len(status), shown or "clean"))
        changes = process_changes(root)
        if changes:
            parts.append("### Active changes in %s/ (CLAIM: taken, WAITING: waits)\n" % process_root(root) + "\n".join(changes))
    if not parts:
        return
    text = ("Project autocontext from the SessionStart hook (%s, source: files and git at start). "
            "The rules below are already read, no need to read them again. Do not revert uncommitted changes of others.\n\n"
            % inp.get("source", "startup")) + "\n\n".join(parts)
    emit({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": text[:30000]}})


# ---------- subagent-context: SubagentStart ----------

SUBAGENT_LIMIT = 4000


def subagent_context_text(agents, rows):
    """Subagent context: path to AGENTS.md first, then the change; when space runs out the list is trimmed.
    ponytail: a path longer than ~3900 chars will not fit the limit; does not happen in practice."""
    head = ["Project rules: read %s before work (the file is not inserted, read it yourself)." % agents] if agents else []
    if rows:
        head.append("Open changes of the main folder (CLAIM: taken, WAITING: waits):")
    out, reserve = "\n".join(head), 30
    for i, row in enumerate(rows):
        row = row[:300]
        if len(out) + len(row) + 1 > SUBAGENT_LIMIT - reserve:
            out += "\n…%d more" % (len(rows) - i)
            break
        out += "\n" + row
    return out


def cmd_subagent_context(inp):
    root = git_root(os.path.realpath(inp.get("cwd") or os.getcwd()))
    if not root:
        return
    main = main_checkout(root)
    agents = os.path.join(main, "AGENTS.md")
    text = subagent_context_text(agents if os.path.isfile(agents) else None, process_changes(main))
    if text:
        emit({"hookSpecificOutput": {"hookEventName": "SubagentStart", "additionalContext": text}})


# ---------- guard: PreToolUse ----------

EVENT = "PreToolUse"  # the event `deny` answers: cmd_guard sets PreSkillShellCommand for a skill's inline command


def deny(reason):
    emit({"hookSpecificOutput": {"hookEventName": EVENT, "permissionDecision": "deny",
                                 "permissionDecisionReason": reason}})
    sys.exit(0)


def project_roots(cwd):
    # the session cwd follows `cd` in Bash (into scratchpad etc.), CLAUDE_PROJECT_DIR is the launch folder
    roots = [git_root(cwd) or cwd]
    pd = os.environ.get("CLAUDE_PROJECT_DIR")
    if pd and os.path.isdir(pd):
        roots.append(git_root(pd) or nfc(os.path.realpath(pd)))
    return list(dict.fromkeys(roots))


def allowed_roots(cwd):
    roots = project_roots(cwd) + [os.path.join(HOME, ".claude"), os.path.join(HOME, ".codex")] + list(TMP_ROOTS)
    for p in (os.path.join(HOME, ".claude", "settings.json"),
              os.path.join(cwd, ".claude", "settings.json"), os.path.join(cwd, ".claude", "settings.local.json")):
        try:
            with open(p) as f:
                roots += json.load(f).get("permissions", {}).get("additionalDirectories", [])
        except Exception:
            pass
    return [os.path.expanduser(r) for r in roots]


def guard_scope(sid, cwd, path):
    if under(cwd, HOME) and os.path.realpath(cwd) == os.path.realpath(HOME):
        return
    if any(under(path, r) for r in allowed_roots(cwd)):
        return
    # its own file: the async beat rewrites <sid>.json and would drop a key written here
    p = state_path(sid, "scope")
    if path in (read_head(p, 1 << 20) or "").splitlines():
        return
    with open(p, "a") as f:
        f.write(path + "\n")
    deny("Write outside the project folder: %s. By the rules every project file lives inside the project folder. "
         "If the user explicitly asked to write there, repeat the same write: the hook lets it through the second time." % path)


def env_files_near(cwd):
    found = []
    for d in {cwd, git_root(cwd) or cwd}:
        try:
            found += [os.path.join(d, n) for n in os.listdir(d) if re.fullmatch(ENV_FILE, n)]
        except Exception:
            pass
    return found


def guard_env_write(tool, path, cwd):
    if not re.fullmatch(ENV_FILE, os.path.basename(path)):
        return
    if tool == "Write" and os.path.exists(path):
        deny("Overwriting the existing %s is forbidden: it holds the user's keys. A field is missing: "
             "name the variable to the user, they add it themselves (or append an empty field with >>)." % path)
    others = [p for p in env_files_near(cwd) if os.path.realpath(p) != os.path.realpath(path)]
    if tool == "Write" and others:
        deny("The user already has %s. Do not create a second .env: use the existing one." % ", ".join(others))


CLAIM_LINE = 'echo "claude $(date +%F) session=$CLAUDE_CODE_SESSION_ID" > '


def claim_log(sid, line=None):
    """Absolute paths of CLAIM files this session created (itself, via Write or Bash).
    A separate append-only file: the async beat hook rewrites the json state and would lose the entry."""
    p = state_path(sid, "claims")
    if line:
        with open(p, "a") as f:
            f.write(line + "\n")
        return None
    try:
        with open(p) as f:
            return f.read().splitlines()
    except Exception:
        return []


def change_dirs(cwd, name):
    mains = [main_checkout(r) for r in project_roots(cwd)]
    return [os.path.join(m, process_root(m), "changes", name) for m in mains]


def bash_log(inp, **rec):
    with open(state_path(inp.get("session_id", ""), "cmds"), "a") as f:
        f.write(json.dumps(dict(rec, id=inp.get("tool_use_id", "")), ensure_ascii=False) + "\n")


def note_claim_cmd(inp, cmd):
    # Bash creates CLAIM in any way (>, cp, python). We remember the command time instead of parsing its text.
    if "CLAIM" in cmd:
        bash_log(inp, t=time.time(), cmd=cmd[:4000])


def cmd_claims(inp):
    """PostToolUse and PostToolUseFailure for Bash: end of a command. Arrives late, after the
    next call has started, so guard makes the decision, not this hook."""
    if "CLAIM" in ((inp.get("tool_input") or {}).get("command") or ""):
        bash_log(inp, end=time.time())


def bash_created(sid, claim, name):
    """CLAIM changed during a command of this session that names CLAIM and the change itself."""
    try:
        with open(state_path(sid, "cmds")) as f:
            recs = [json.loads(l) for l in f if l.strip()]
    except Exception:
        return False
    ends = {r["id"]: r["end"] for r in recs if "end" in r}
    mt, now = os.path.getmtime(claim), time.time()
    for r in recs:
        if "t" in r and name in r["cmd"]:
            end = ends.get(r["id"], min(now, r["t"] + 600))
            if r["t"] <= mt <= end:
                return True
    return False


def foreign_claim(sid, claim, name):
    """Refusal text if the CLAIM is foreign, else None. The hook adds the session id to an own CLAIM without one."""
    body = (read_head(claim, 300) or "").strip()
    owner = re.search(r"session=([\w-]+)", body)
    mine = bool(sid) and (owner.group(1) == sid if owner else
                          claim in claim_log(sid) or bash_created(sid, claim, name))
    if mine:
        if not owner:
            with open(claim, "w") as f:
                f.write("%s session=%s\n" % (body or "claude " + datetime.date.today().isoformat(), sid))
        if claim not in claim_log(sid):
            claim_log(sid, claim)
        return None
    age = int((time.time() - os.path.getmtime(claim)) / 60)
    if owner:
        marks = [os.path.getmtime(p) for p in (state_path(owner.group(1)), state_path(owner.group(1), "claims"))
                 if os.path.exists(p)]
        seen = ("the owner session was last active %d min ago" % ((time.time() - max(marks)) / 60)
                if marks else "no trace of owner session activity")
    else:
        seen = ("no session id. If you set it yourself (for example, before /clear), rewrite it: %s%s"
                % (CLAIM_LINE, claim))
    return ("Change %s is taken by another agent: CLAIM «%s», set %d min ago, %s. Take another change. "
            "If the CLAIM is clearly abandoned, tell the user; do not remove it yourself." % (name, body, age, seen))


def main_checkout(root, run=sh):
    common = run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], cwd=root).strip()
    return nfc(os.path.realpath(os.path.dirname(common))) if common.endswith("/.git") else root


def config_folder(folder):
    """The folder whose settings gate_settings, reply_language and project_model read for folder: folder itself, or the
    same folder of its main checkout when folder lacks a git-ignored config, which then is kept only there. The keys
    integrations and delivery.base do not go through it: `solo-sdd check` reads them from the worktree."""
    if not folder or os.path.lexists(os.path.join(folder, SETTINGS_FILE)) \
            or not sh(["git", "check-ignore", SETTINGS_FILE], cwd=folder):
        return folder
    root = git_root(folder)
    return os.path.normpath(os.path.join(main_checkout(root), os.path.relpath(folder, root))) if root else folder


def more_done(tool, ti, path):
    """The edit increases the number of checked tasks: text on disk versus text after the edit."""
    old = read_head(path, 200000) or ""
    if tool == "Write":
        return done_tasks(ti.get("content") or "") > done_tasks(old)
    new = old
    for e in ti.get("edits") or [ti]:
        s = e.get("old_string") or ""
        if s not in new or new.count(s) > 1 and not e.get("replace_all"):
            return False  # the tool refuses as a whole, MultiEdit too: there will be no edit
        new = new.replace(s, e.get("new_string") or "")
    return done_tasks(new) > done_tasks(old)


def guard_claim(sid, path, tool, ti):
    found = change_file(path)
    if found and found[2] == "CLAIM" and not os.path.exists(path):
        claim_log(sid, os.path.join(found[0], "CLAIM"))
    if not found or found[1] == "archive" or found[2] in ("CLAIM", "WAITING"):
        return
    cdir, name, rest = found
    if not os.path.isdir(cdir):
        return
    root = git_root(cdir)
    if root and main_checkout(root) != root:
        # worktree: CLAIM lives in the main folder, where neighbours see it; in a worktree it would get committed
        cdir = os.path.join(main_checkout(root), os.path.relpath(cdir, root))
        if not os.path.isdir(cdir):
            return
    claim, waiting = os.path.join(cdir, "CLAIM"), os.path.join(cdir, "WAITING")
    if os.path.exists(claim):
        reason = foreign_claim(sid, claim, name)
        if reason:
            deny(reason)
        return
    if os.path.exists(waiting):
        deny("Change %s waits for an external condition (WAITING: %s). Take another change."
             % (name, (read_head(waiting, 300) or "").strip()))
    if rest != "tasks.md" or not more_done(tool, ti, path) or gate_setting(change_project(found[0]), "hooks.auto-claim") == "off":
        return
    try:
        fd = os.open(claim, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    except FileExistsError:
        return guard_claim(sid, path, tool, ti)
    with os.fdopen(fd, "w") as f:
        f.write("claude %s session=%s\n" % (datetime.date.today().isoformat(), sid))
    claim_log(sid, claim)


def guard_archive(sid, cmd, cwd, inp=None):
    """cmd is the command without text (command_text): heredoc bodies and search patterns are not runs."""
    names = archive_runs(cmd)
    for name in names:
        for d in change_dirs(cwd, name):
            claim = os.path.join(d, "CLAIM")
            reason = os.path.exists(claim) and foreign_claim(sid, claim, name)
            if reason:
                deny("Archiving is not allowed. " + reason)
    if names and inp:
        unreviewed, running = unreviewed_edit(inp, cwd)
        if running:
            deny("Archiving is not allowed: this session (or orchestrator subagent) edited %s and its `Review:` agent still "
                 "runs in the background: its launch is not its result. Wait for the notice that it completed, act on its "
                 "findings, then archive; when no notice comes (the agent was lost), run a new `Review: <id>` agent." % unreviewed)
        if unreviewed:
            deny("Archiving is not allowed: this session (or orchestrator subagent) edited %s and ran no `Review:` agent "
                 "after its first code edit (one that failed, was stopped or has no result yet does not count). Run the independent "
                 "acceptance first (spec-next step 7a): an Agent with the description `Review: <id>`, then archive." % unreviewed)


def actor_transcript(inp):
    """The transcript of whoever makes the call: a subagent's own file, else the session's; None when none is given."""
    tp = inp.get("transcript_path") or ""
    if tp and inp.get("agent_id"):
        return re.sub(r"\.jsonl$", "", tp) + "/subagents/agent-%s.jsonl" % inp["agent_id"]
    return tp or None


def code_file(path, cwd):
    """path relative to its working copy when it is code there (outside solo-sdd/ and docs/), else None."""
    p = nfc(os.path.realpath(os.path.join(cwd, os.path.expanduser(path))))
    root = git_root(p)
    if not root or "/scratchpad/" in p:
        return None
    rel = os.path.relpath(p, root)
    return None if rel.startswith(("solo-sdd/", "docs/", "../")) or rel == "." else rel


def unreviewed_edit(inp, cwd):
    """(path, running): the first code edit of the actor's transcript when no `Review:` agent launched after it completed
    (a launch a hook refused or one with no result is no review, a background launch only once the host's notice says
    completed), else None; running when such an agent was launched in the background and has no notice yet. An unreadable
    transcript passes and is logged (fail-open)."""
    tp = actor_transcript(inp)
    if not tp:
        return None, False
    try:
        with open(tp, "rb") as f:
            first, reviews = None, {}
            for ev in transcript_events(f, results=True):
                if ev[0] == "edit":
                    first = first or code_file(ev[1], cwd)
                elif ev[0] == "result":
                    if ev[1] in reviews:
                        if ev[2] == "completed":
                            return None, False
                        reviews[ev[1]] = ev[2]
                elif first and ev[1] in ("Agent", "Task") and agent_role(ev[2].get("description")) == "review":
                    reviews[ev[3]] = None
    except Exception as e:
        log_error("guard archive review %s" % tp, e)
        return None, False
    return first, "launched" in reviews.values()


def policy():
    with open(os.path.join(HERE, "model-policy.json")) as f:
        return json.load(f)


def policy_or_none(where):
    """The policy, or None with a log line: a broken policy lets through only the checks that read it."""
    try:
        pol = policy()
        for key in ("cheap", "expensive_always", "expensive", "main", "roles", "test_markers"):
            pol[key]
        return pol
    except Exception as e:
        log_error("%s model-policy.json" % where, e)
        return None


def model_hits(text, names):
    return [n for n in names if re.search(r"(?i)(?<![a-z])%s(?![a-z])" % re.escape(n), text)]


OVERRIDE_VAR = "SOLO_SDD_EXPENSIVE_OK"
OWNER_ONLY = "Only the owner allows an expensive model."


def owner_override():
    return os.environ.get(OVERRIDE_VAR) == "1"


# ---------- text is not a command: heredoc bodies and search patterns are cut before the checks ----------
# The source of the shell block; its copy in process-guard.py is written by scripts/sync_blocks.py.
# shell:begin
# a heredoc body is text only if one of these programs reads it; any other receiver (shell, wrapper) means commands
TEXT_SINKS = {"cat", "tee", "head", "tail", "wc", "sort", "uniq", "grep", "egrep", "rg", "jq", "cut", "tr", "nl",
              "column", "fold", "fmt", "paste", "rev", "tac", "comm", "diff", "less", "more", "base64", "od", "xxd",
              "shasum", "md5", "python", "python3", "node"}
WRAPPERS = {"sudo", "env", "command", "exec", "nohup", "time", "timeout", "gtimeout", "nice", "caffeinate", "npx"}
GREPS = {"grep", "egrep", "rg", "ag"}
VALUE_OPTS = {"-A", "-B", "-C", "-m", "-g", "-t", "-f", "--file", "--include", "--exclude", "--glob", "--type", "--pre"}
SED_VALUE_OPTS = {"-f", "--file", "-l", "--line-length"}
HEREDOC = re.compile(r"(?<![<\\])<<(?!<)(-?)\s*([\"']?)([A-Za-z_]\w*)\2")


def split_cmd(text):
    """Splits a command into parts on ; && || | & and newline outside quotes: [part, separator, part, ...]. `|&` is a pipe
    (its `&` a space at the start of the next part, so every offset into the text stays), and the newlines after a pipe
    go into the next part: the pipeline goes on, as the shell reads it."""
    out, cur, q, i, n = [], [], None, 0, len(text)
    while i < n:
        c = text[i]
        if c == "\\" and q != "'" and i + 1 < n:
            cur.append(text[i:i + 2])
            i += 2
            continue
        if q:
            q = None if c == q else q
        elif c in "'\"":
            q = c
        else:
            sep = None
            if text.startswith("&&", i) or text.startswith("||", i):
                sep = text[i:i + 2]
            elif c in ";|\n":
                sep = c
            elif c == "&" and not (i and text[i - 1] in "<>&") and text[i + 1:i + 2] not in (">", "&"):
                sep = c
            if sep:
                out += ["".join(cur), sep]
                cur, i = [], i + len(sep)
                if sep == "|":
                    if text.startswith("&", i):
                        cur, i = [" "], i + 1
                    while i < n and text[i] in " \t\n":
                        cur.append(text[i])
                        i += 1
                continue
        cur.append(c)
        i += 1
    return out + ["".join(cur)]


def quote_end(text, q=None):
    """Open quote at the end of the text (None, ' or \")."""
    i = 0
    while i < len(text):
        c = text[i]
        if c == "\\" and q != "'":
            i += 2
            continue
        if q:
            q = None if c == q else q
        elif c in "'\"":
            q = c
        i += 1
    return q


LEAD = {"then", "do", "else", "elif", "if", "while", "until"}
NUM_ARG = re.compile(r"[\d.]+[smhd]?")
VALUED = {"-s", "--signal", "-n", "--adjustment", "-k", "--kill-after"}


def cmd_start(words, extra=()):
    """Index of the program word: skips leading ( { !, keywords, assignments, wrappers and their numbers/options."""
    i = 0
    while i < len(words):
        w = words[i]
        if w[:1] in ("(", "{", "!") and w:
            words[i] = w.lstrip("({!")
            if words[i]:
                continue
            i += 1
        elif w in LEAD or w in WRAPPERS or w in extra or re.fullmatch(r"\w+=\S*", w) or (i and w.startswith("-")):
            i += 1
            if w in ("timeout", "gtimeout", "nice"):
                while i < len(words) and (words[i] in VALUED or words[i].startswith("-") or NUM_ARG.fullmatch(words[i])):
                    i += 2 if words[i] in VALUED else 1
        else:
            break
    return i


def first_word(seg):
    w = re.split(r"[<>]", seg, 1)[0].split()  # `bash<<EOF`: the program is before the redirection
    i = cmd_start(w)
    return os.path.basename(w[i].strip("'\"")) if i < len(w) else ""


def texts_run(parts):
    """For every command part of split_cmd, whether the text it takes goes to a process: it, or a pipeline command after
    it, is not a text reader, or has <(…), >(…). One pass from the last part to the first."""
    runs = []
    for k in range(len(parts) - 1, -1, -2):
        runs.append(first_word(parts[k]) not in TEXT_SINKS or bool(re.search(r"[<>]\(", parts[k]))
                    or parts[k + 1:k + 2] == ["|"] and runs[-1])
    return runs[::-1]


def strip_heredocs(cmd):
    lines, out, i, q = cmd.split("\n"), [], 0, None
    while i < len(lines):
        pieces = [lines[i]]
        i += 1
        # a `\` continuation is the same command, the body starts after it; every joined piece ended in an odd run of
        # backslashes, one removed, so the parity of the last piece's run alone decides (a linear join)
        while not q and i < len(lines) and (len(pieces[-1]) - len(pieces[-1].rstrip("\\"))) % 2:
            pieces[-1], i = pieces[-1][:-1], i + 1
            pieces.append(lines[i - 1])
        line = "".join(pieces)
        out.append(line)
        if q:  # continuation of a quoted line: no heredoc here
            q = quote_end(line, q)
            continue
        found, at = [], 0
        for m in HEREDOC.finditer(line):  # q is the quote open at the marker, read on from the marker before it
            q, at = quote_end(line[at:m.start()], q), m.start()
            if q is None:
                found.append(m)
        q = quote_end(line[at:], q)
        if not found:
            continue
        parts = split_cmd(line)
        runs = texts_run(parts)
        k, end = 0, len(parts[0])  # the part the marker stands in and the offset it ends at
        for m in found:
            while end <= m.start():
                k, end = k + 2, end + len(parts[k + 1]) + len(parts[k + 2])
            # the body is read by the receiver of this heredoc and the pipeline commands after it
            shell = runs[k // 2]
            body = []
            while i < len(lines) and (lines[i].lstrip("\t") if m.group(1) else lines[i]) != m.group(3):
                body.append(lines[i])
                i += 1
            # unquoted marker: the shell performs substitutions in the body
            if shell or (not m.group(2) and re.search(r"\$\(|`", "\n".join(body))):
                out.extend(body)
            if i < len(lines):
                out.append(lines[i])
                i += 1
    return "\n".join(out)


def split_words(seg):
    try:
        return shlex.split(seg)
    except ValueError:
        return seg.split()


def substitution(x):
    return any(t in x for t in ("$(", "`", "<(", ">("))


GIT_GLOBAL_VALUED = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path"}
MESSAGE_OPTS = {"git": ("commit", "tag"), "gh": ("pr", "issue")}


def git_sub(w, i, valued=GIT_GLOBAL_VALUED):
    """Index of the git subcommand after the program word i, past the global options."""
    j = i + 1
    while j < len(w) and w[j].startswith("-"):
        j += 2 if w[j] in valued else 1
    return j


def strip_message(w, i):
    """Replaces in place the message values of git commit/tag (-m, --message) and gh pr/issue (-t, --title, -b, --body):
    text for a person, not a command. A value with a substitution stays. True if anything was replaced."""
    prog = os.path.basename(w[i])
    j = git_sub(w, i) if prog == "git" else i + 1
    if prog not in MESSAGE_OPTS or w[j:j + 1] == [] or w[j] not in MESSAGE_OPTS[prog]:
        return False
    short, longs = ("m", ("--message",)) if prog == "git" else ("tb", ("--title", "--body"))
    text, hit, j = lambda x: not substitution(x), False, j + 1
    while j < len(w):
        a = w[j]
        if a == "--":
            break
        long_eq = next((o for o in longs if a.startswith(o + "=")), None)
        if a in longs or re.fullmatch(r"-[A-Za-z]*[%s]" % short, a) and (prog == "git" or len(a) == 2):
            if j + 1 < len(w) and text(w[j + 1]):
                w[j + 1], hit = "MESSAGE", True
            j += 2
            continue
        if long_eq and text(a):
            w[j], hit = long_eq + "=MESSAGE", True
        elif re.fullmatch(r"-[%s].+" % short, a) and text(a):
            w[j], hit = a[:2] + "MESSAGE", True
        j += 1
    return hit


# $'…', a word starting with # and any ${ other than a plain parameter expansion (${NAME}, ${NAME:-/tmp}, ${#NAME}:
# only the characters of this allowlist up to the first }) are read by the shell differently from this parser and shlex:
# anywhere on the line they can move quote boundaries, so nothing is cut; zsh runs the command inside =(…) (process
# substitution into a file), which this parser does not read, so =( anywhere, an array assignment A=(x) included, cuts nothing
UNCUT = re.compile(r"\$'|=\(|\$\{(?![A-Za-z0-9_#:=+?%/.@*!,^~-]*\})|(?:^|[\s;&|()])#")


def strip_patterns(cmd):
    if UNCUT.search(cmd):
        return cmd
    parts = split_cmd(cmd)
    runs = texts_run(parts)
    for k in range(0, len(parts), 2):
        w = split_words(parts[k])
        i = cmd_start(w)
        if i >= len(w):
            continue
        prog = os.path.basename(w[i])
        if strip_message(w, i):
            parts[k] = " ".join(shlex.quote(x) for x in w)
            continue
        if prog == "git" and w[i + 1:i + 2] == ["grep"]:
            i, prog = i + 1, "grep"
        sed = prog == "sed"
        if not sed and prog not in GREPS or parts[k + 1:k + 2] == ["|"] and runs[k // 2 + 1]:
            continue  # search output goes to the shell: the pattern stays for checking
        # a sed script with r/w commands reads and writes files: do not cut it
        text = lambda x: not substitution(x) and not (sed and re.search(r"(?:^|[;\n{}\d$/])\s*[rRwW]\s+\S", x))
        e_opts = ("-e", "--expression") if sed else ("-e", "--regexp")
        value_opts = SED_VALUE_OPTS if sed else VALUE_OPTS
        rest, pat, has_e, j = w[i + 1:], None, False, 0
        while j < len(rest):
            a = rest[j]
            if a in e_opts:
                has_e = True
                if j + 1 < len(rest) and text(rest[j + 1]):
                    rest[j + 1] = "PATTERN"
                j += 2
                continue
            if a.startswith(e_opts[1] + "=") or a.startswith("--file="):
                has_e = True
                if a.startswith(e_opts[1] + "=") and text(a):
                    rest[j] = e_opts[1] + "=PATTERN"
            elif a in value_opts:
                has_e = has_e or a in ("-f", "--file")  # patterns in a file: all positionals are paths
                j += 2
                continue
            elif sed and a == "-i" and rest[j + 1:j + 2] == [""]:
                j += 2  # macOS: an empty argument after -i is the backup suffix
                continue
            elif not a.startswith("-") and pat is None:
                pat = j
            j += 1
        if pat is not None and not has_e and text(rest[pat]):
            rest[pat] = "PATTERN"
        if rest != w[i + 1:]:  # rebuild only on replacement: shlex quoting breaks <(…) and $(…)
            parts[k] = " ".join(shlex.quote(x) for x in w[:i + 1] + rest)
    return "".join(parts)
# shell:end


def command_text(cmd):
    return strip_patterns(strip_heredocs(cmd))


def substituted(cmd):
    """Texts inside $(…), <(…), >(…) and `…`: the shell runs them."""
    out, i = [], 0
    while i < len(cmd):
        if cmd[i] == "`" and "`" in cmd[i + 1:]:
            j = cmd.index("`", i + 1)
            out.append(cmd[i + 1:j])
            i = j + 1
            continue
        if cmd[i] in "$<>" and cmd[i + 1:i + 2] == "(":
            depth, j = 1, i + 2
            while j < len(cmd) and depth:
                depth += {"(": 1, ")": -1}.get(cmd[j], 0)
                j += 1
            out.append(cmd[i + 2:j - 1])
            i = j
            continue
        i += 1
    return out


def codex_launches(cmd, depth=0):
    """codex exec runs: a separate word codex (outside a quoted string) followed by exec, wherever it stands
    (after a wrapper, in find -exec, xargs); substitutions, eval and a shell's -c string are parsed recursively."""
    found = []
    for part in split_cmd(cmd)[::2] + (substituted(cmd) if depth < 3 else []):
        w = split_words(part)
        for k, a in enumerate(w):
            prog = os.path.basename(a.lstrip("({!"))
            if prog == "codex" and (w[k + 1:k + 2] == ["e"] or "exec" in w[k + 1:k + 4]):  # codex -m x exec
                found.append(" ".join(w[k:]))
            elif depth < 3 and (prog == "eval" or prog in ("sh", "bash", "zsh", "dash", "ksh") and any(re.fullmatch(r"-\w*c\w*", x) for x in w[k + 1:k + 3])):
                found += codex_launches(" ".join(w[k + 1:]), depth + 1)
                break
    return found


ARCHIVE_PROGS = {"solo-sdd", "openspec"}
RUNNERS = {"uv", "uvx", "pipx", "npm", "pnpm", "yarn", "bunx", "npx"}  # the program is a later word: uv run --with y solo-sdd
SHELLS = ("sh", "bash", "zsh", "dash", "ksh")
SUDO_VALUED = {"-u", "--user", "-g", "--group", "-U", "--other-user", "-C", "--close-from", "-D", "--chdir", "-h", "--host",
               "-p", "--prompt", "-r", "--role", "-t", "--type", "-T", "--command-timeout", "-R", "--chroot"}
PY_VALUED = {"-W", "-X"}
ENV_VALUED = {"-u", "--unset", "-C", "--chdir", "-P"}
# the valued options archive_runs and env_dump skip with their values
WRAPPER_VALUED = {"sudo": SUDO_VALUED, "env": ENV_VALUED, "caffeinate": {"-t", "-w"}, "exec": {"-a"}, "npx": {"-p", "--package"},
                  "time": {"-o", "-f", "--output", "--format"}}
# the options whose value the wrapper runs as a command (npx's also for npm exec and npm x); only archive_runs reads them
# (env -S is a known env guard bypass)
CMD_VALUED = {"env": {"-S", "--split-string"}, "npx": {"-c", "--call"}}


def wrapper_values_cut(w):
    """The words with the values of the wrappers' valued options read as options: `sudo -u root x` as `sudo -u - x`
    (replaced, not dropped, so an index still points at the same raw word). A wrapper is known by its base name
    (/usr/bin/env is env), also in a subshell (`(sudo`), and a short option cluster takes a value when its first valued
    letter is its last (`sudo -Hu root`; `-uroot` holds its value)."""
    out, opts = list(w), None
    for j, x in enumerate(w):
        name = os.path.basename(x.lstrip("({!"))
        if opts is not None and j and out[j - 1] != "-" and takes_value(w[j - 1], opts):
            out[j] = "-"
        elif name in WRAPPER_VALUED:
            opts = WRAPPER_VALUED[name]
        elif not x.startswith("-"):
            opts = None
    return out


def command_values(raw, cut):
    """The commands CMD_VALUED options of the wrappers in cut (wrapper_values_cut of raw) hand on. env: the first `-S 'x y' z`
    as `env x y 'z'` (env reads the split words as its own arguments, so `-S '-i x'` and `-S '' x` count; the words after it
    keep their quoting), also joined (`-S'x'`, `--split-string=x`) and at the end of a short cluster read as getopt does
    (`-iS 'x'`); the rest of the command is in that string, so the scan stays linear. npx, and npm with exec or x: every
    `-c`/`--call` value up to `--`, npm's options standing anywhere (`npm --prefix p exec -c x`; the last one wins in npm),
    also `--call=x` and a short cluster ending in `c` (`-yc x`; npm reads no joined `-c…`). Known limit, kept over a
    missed run: an argument `-c` of a program npx starts reads as npx's (`npx prettier -c 'x'`)."""
    out, name, npm_exec = [], None, bool({"exec", "x"} & set(cut))
    for j, x in enumerate(cut):
        base = os.path.basename(x.lstrip("({!"))
        if base in CMD_VALUED or base == "npm" and npm_exec:
            name = "env" if base == "env" else "npx"
            continue
        if name == "npx":  # npm's own option words: the shell builtin exec's `-a` value cut does not apply to `npm exec -a`;
            x = re.split(r"[<>)&]", raw[j], 1)[0]  # a word still ends at a glued redirection, as in archive_runs
        if x == "--" or name == "env" and not x.startswith("-"):
            name = None
        if name is None or not x.startswith("-"):
            continue
        opts, value, nxt = CMD_VALUED[name], None, j + 2
        word = raw[j + 1] if j + 1 < len(raw) else None
        if x.startswith("--"):
            if x.partition("=")[0] in opts:
                value, nxt = (raw[j].partition("=")[2], j + 1) if "=" in x else (word, j + 2)
        elif x in opts or name == "npx" and re.fullmatch(r"-[A-Za-z]+c", x):
            value = word
        elif name == "env":
            stop = opts | WRAPPER_VALUED["env"]
            k = next((k for k in range(1, len(x)) if "-" + x[k] in stop), None)
            if k is not None and "-" + x[k] in opts:
                value, nxt = (raw[j][k + 1:], j + 1) if x[k + 1:] else (word, j + 2)
        if value is not None and name == "env":
            return out + ["env %s %s" % (value, shlex.join(raw[nxt:]))]
        if value:
            out.append(value)
    return out


def takes_value(o, opts):
    """o takes the next word as its value: a valued option, or a short cluster whose first valued letter is its last."""
    if o in opts:
        return True
    if not re.fullmatch(r"-[A-Za-z]{2,}", o):
        return False
    return next(k for k in range(1, len(o) + 1) if k == len(o) or "-" + o[k] in opts) == len(o) - 1


def archive_name(w, i):
    """The change name when w[i:] is an archive run (solo-sdd/openspec archive <id>, python … -m solo_sdd archive <id>)."""
    prog = os.path.basename(w[i]).split("@")[0]  # npx solo-sdd@latest
    if re.fullmatch(r"python[\d.]*", prog):
        j = i + 1
        while j < len(w) and w[j].startswith("-") and w[j] not in ("-m", "-msolo_sdd"):
            j += 2 if w[j] in PY_VALUED else 1
        if w[j:j + 1] == ["-msolo_sdd"]:
            i = j
        elif w[j:j + 2] == ["-m", "solo_sdd"]:
            i = j + 1
        else:
            return None
    elif prog not in ARCHIVE_PROGS:
        return None
    rest = [x for x in w[i + 1:] if not x.startswith("-")]  # options of the program and of archive (--yes, --)
    if rest[:1] == ["archive"] and len(rest) > 1 and re.fullmatch(r"[\w.][\w.-]*", rest[1]):
        return rest[1]
    return None


def archive_runs(cmd, depth=0):
    """Change names of `solo-sdd archive <id>` runs (also openspec, python -m solo_sdd), read with the same parser as
    the Codex check: the program word after wrappers and assignments, quotes removed; substitutions, eval and a shell's
    -c string are parsed again. An argument of another program (echo, man, a commit message) is not a run."""
    found = []
    for part in split_cmd(cmd)[::2] + (substituted(cmd) if depth < 3 else []):
        raw = split_words(part)
        # a word ends at a glued redirection or a subshell end, as in first_word: `x>log`, `x&>log`, `x)` (a lone `&` has
        # already split the commands, so one left in a word belongs to a redirection); /usr/bin/env is env
        w = [os.path.basename(x) if os.path.basename(x) in WRAPPERS else x for x in (re.split(r"[<>)&]", y, 1)[0] for y in raw)]
        w = wrapper_values_cut(w)
        i = cmd_start(w)
        # after a runner (npx is also a wrapper, so it may be before i) every later word is tried as the program: an option
        # value may carry its name (uvx --from solo-sdd solo-sdd archive x), and the runner may start a wrapper or another
        # runner (uv run env A=1 solo-sdd archive x). Known limit, kept over a missed run: an argument of another program
        # the runner starts reads as a run (npx prettier solo-sdd archive x is refused)
        r = next((k for k in range(min(i + 1, len(w))) if os.path.basename(w[k]).split("@")[0] in RUNNERS), None)
        if depth < 3:  # env -S 'solo-sdd archive x', npx -c '…': the string is a command again, read with the same reach
            for s in command_values(raw, w if r is not None else w[:i + 1]):
                found += archive_runs(s, depth + 1)
        if i >= len(w):
            continue
        prog = os.path.basename(w[i])
        if depth < 3 and prog == "eval":
            found += archive_runs(" ".join(eval_words(raw, i)), depth + 1)
            continue
        if depth < 3 and prog in SHELLS:
            c = next((k for k in range(i + 1, len(w)) if re.fullmatch(r"-\w*c\w*", w[k])), None)
            if c is not None and w[c + 1:c + 2] == ["--"]:
                c += 1  # bash -c -- 'cmd': the string is after the end of options
            if c is not None and c + 1 < len(w):
                found += archive_runs(raw[c + 1], depth + 1)  # the -c string uncut: it is a command again
            continue
        names = [archive_name(w, k) for k in range(r + 1, len(w))] if r is not None else [archive_name(w, i)]
        found += [n for n in names if n][:1]
    return found


def guard_models_bash(cmd, raw=None):
    """cmd is the command without text (command_text), raw is the whole: a test marker in a search pattern is a marker too."""
    if owner_override():
        return
    pol = policy_or_none("guard")
    if pol is None:
        return
    is_test = re.search(pol["test_markers"], raw or cmd)
    launches = codex_launches(cmd)
    if launches:
        models = re.findall(r"(?:\s-m|--model)[\s=]+[\"']?([\w.\-]+)|model\s*=\s*[\"']?([\w.\-]+)", " ".join(launches))
        models = [a or b for a, b in models]
        if not models:
            cfg = read_head(os.path.join(HOME, ".codex", "config.toml"), 20000) or ""
            mm = re.search(r'^model\s*=\s*"([^"]+)"', cfg, re.M)
            models = [mm.group(1) if mm else "default"]
        joined = " ".join(models)
        if model_hits(joined, pol["expensive_always"]):
            deny("Codex with model %s is the most expensive. Take a cheap one (%s). %s" % (joined, ", ".join(pol["cheap"]), OWNER_ONLY))
        if is_test and not model_hits(joined, pol["cheap"]):
            deny("Test or acceptance on Codex %s. By the rules tests run on the cheapest models: %s. "
                 "Pass -m explicitly. %s" % (joined, ", ".join(pol["cheap"]), OWNER_ONLY))
        return
    if is_test:
        for m in re.findall(r"(?i)--model(?:\s+|=)[\"']?([\w.\-/:]+)", cmd):
            if not model_hits(m, pol["cheap"]):
                deny("Test or acceptance with model %s, not a cheap one. Tests run on the cheapest models: %s. %s"
                     % (m, ", ".join(pol["cheap"]), OWNER_ONLY))
        flags = " ".join(re.findall(r"(?i)(?:--model|(?<![\w-])-m|\bmodel)[\s=:]+[\"']?([\w.\-]+)", cmd))
        hits = model_hits(flags, pol["expensive"])
        if hits:
            deny("Test or acceptance with an expensive model (%s). Take a cheap one: %s. %s" % (", ".join(hits), ", ".join(pol["cheap"]), OWNER_ONLY))


def agent_role(desc, pol=None):
    d = (desc or "").strip().casefold() + " "  # trailing space: "Orchestrator" without a tail is a tag too
    for role, prefixes in (pol or policy())["roles"].items():
        if any(d.startswith(p.casefold()) for p in prefixes):
            return role
    return "general"


# role -> (the project key of its model, the machine list that bounds it): Project models within the machine policy
ROLE_KEYS = {"orchestrator": ("agents.orchestrator-model", "main"), "review": ("agents.review-model", "main"),
             "lookup": ("agents.lookup-model", "cheap"), "attack": ("agents.attack-model", "cheap"),
             "analyze": ("agents.review-model", "main"), "judge": ("agents.review-model", "main"),
             "check": ("agents.review-model", "main")}
JUDGEMENT_ROLES = ("review", "analyze", "judge", "check")  # judgement: no model or one of main


def project_model(role, cwd):
    """(key, value) of the role's model set in the solo-sdd/config in effect for the event folder; None when unset or broken."""
    if role not in ROLE_KEYS or not cwd:
        return None
    key = ROLE_KEYS[role][0]
    root = config_folder(git_root(cwd) or cwd)
    try:
        value, source = read_settings(root)[key]
    except Exception as e:
        log_error("guard settings %s" % root, e)
        return None
    return (key, value) if source == "file" and value else None


def guard_models_agent(ti, from_subagent=False, cwd=None):
    desc = ti.get("description") or ""
    pol = policy_or_none("guard")
    if pol is None:
        return
    role = agent_role(desc, pol)
    if role == "orchestrator" and from_subagent:
        deny("Only the main session launches orchestrators, not a subagent.")
    if role == "lookup" and ti.get("subagent_type") != "Explore":
        deny("Lookup (`Lookup:`) goes only through Explore: set subagent_type: Explore.")
    # not about models: the owner bypass (SOLO_SDD_EXPENSIVE_OK) does not lift it
    if role in ("general", "implement") and from_subagent:
        deny("The orchestrator writes the change code itself. From a subagent only subagents tagged "
             "`Review:`, `Lookup:`, `Analyze:`, `Attack:`, `Judge:` and `Check:` are allowed.")
    if owner_override():
        return
    model = ti.get("model")
    if role in JUDGEMENT_ROLES and model and not model_hits(model, pol["main"]):
        who = "Acceptance or review" if role == "review" else role.capitalize()
        deny("%s subagent on model %s. Review, acceptance and judgement run on the main model: launch without model "
             "(inherits the session model) or with a model from the list: %s." % (who, model, ", ".join(pol["main"])))
    if role == "attack" and not (model and not model_hits(model, pol["expensive"])):
        deny("Attack subagent on model %s. An attacker runs on a cheap model set explicitly (model: haiku), "
             "outside the expensive list: %s. %s" % (model or "inherit", ", ".join(pol["expensive"]), OWNER_ONLY))
    if role == "lookup" and not (model and not model_hits(model, pol["expensive"])):
        deny("Lookup subagent on model %s. Set a cheap model explicitly (model: haiku). %s"
             % (model or "inherit", OWNER_ONLY))
    found = model and project_model(role, cwd)
    if found and model_hits(model, [found[1]]) and not model_hits(found[1], pol[ROLE_KEYS[role][1]]):
        name = ROLE_KEYS[role][1]
        deny("%s subagent on model %s, set by %s in solo-sdd/config, which is outside the machine list %s: %s. "
             "A project narrows the models of a role, never widens them: set a model from the list, or the owner adds "
             "it to the %s list of model-policy.json. %s" % (role.capitalize(), model, found[0], name,
                                                             ", ".join(pol[name]), name, OWNER_ONLY))


PROFILES = (".zshenv", ".zshrc", ".zprofile", ".bashrc", ".bash_profile", ".profile")


def is_env_config(path):
    base = os.path.basename(path)
    return base in PROFILES or (base in ("settings.json", "settings.local.json")
                                and os.path.basename(os.path.dirname(path)) == ".claude")


def guard_override_write(tool, ti, path):
    if not is_env_config(path):
        return
    texts = [ti.get("content"), ti.get("new_string")] + [e.get("new_string") for e in ti.get("edits") or [] if isinstance(e, dict)]
    if any(OVERRIDE_VAR in t for t in texts if isinstance(t, str)):
        deny("Writing %s into %s is denied: only the owner turns on the model rules bypass, outside an agent session." % (OVERRIDE_VAR, path))


def tee_writes_config(w):
    """The words of one command, quotes removed, hold a tee (behind xargs or sudo -u too) with a carrier file after it."""
    k = next((k for k, x in enumerate(w) if os.path.basename(x) == "tee"), len(w))
    return any(is_env_config(x) for x in w[k + 1:])


def sed_writes_config(w):
    """As tee_writes_config, for a sed with an in-place option (-i, BSD -I, in a cluster too, --in-place)."""
    args = w[next((k for k, x in enumerate(w) if os.path.basename(x) in ("sed", "gsed")), len(w)) + 1:]
    in_place = any(long_prefix(x, ("--in-place",)) if x[:2] == "--" else re.match(r"-[a-zA-Z]*?[iI]", x) for x in args)
    return in_place and any(is_env_config(x) for x in args)


# a quoted text and a ${…} are stepped over whole; group 1 is a $'…', group 2 a comment
QUOTE_SHIFTS = re.compile(r"""\\[\s\S]|\$\{[^{}\n]*\}|'[^']*'|"(?:\\[\s\S]|[^"\\])*"|(\$'(?:\\[\s\S]|[^'\\])*')|((?<![^\s;&|()])#[^\n]*)""")
# a quoted text is stepped over whole; group 1 is the target of an output redirection (zsh `>!` too), its quoted parts whole
WRITE_TO = re.compile(r"""\\[\s\S]|'[^']*'|"(?:\\[\s\S]|[^"\\])*"|"""
                      r""">>?[|&!]*[ \t]*((?:\\[\s\S]|'[^']*'|"(?:\\[\s\S]|[^"\\])*"|[^\s;&|<>()'"\\])+)|>+""")


def plain_quotes(cmd):
    """cmd without comments and with each $'…' as a plain quoted word: an apostrophe in them moves the quotes the readers
    of the words see."""
    text = lambda x: shlex.quote(re.sub(r"\\([\s\S])", lambda e: "\n" if e.group(1) == "n" else e.group(1), x))
    return QUOTE_SHIFTS.sub(lambda m: "" if m.group(2) else text(m.group(1)[2:-1]) if m.group(1) else m.group(0), cmd)


def bodiless(cmd):
    """cmd without the body of any heredoc, its receiver and the quotes around its marker not looked at."""
    out, ends = [], []
    for line in cmd.split("\n"):
        if ends:
            if (line.lstrip("\t") if ends[0][0] else line) == ends[0][1]:
                ends.pop(0)
            continue
        out.append(line)
        ends = [(m.group(1), m.group(3)) for m in HEREDOC.finditer(line)]
    return "\n".join(out)


def command_readings(cmd):
    """Every text the shell may run in cmd: the line, its substitutions, the words of eval and a shell's -c string, three
    levels deep. Each is read as it stands, with plain_quotes, and with every heredoc body cut too: a `#` that is no comment
    (a\\ #b) and an apostrophe in a comment or in a body strip_heredocs keeps each mislead one of the readings, not all."""
    level = {cmd}
    for _ in range(4):
        texts = {r for c in level for h in [strip_heredocs(c)] for r in (h, plain_quotes(h), plain_quotes(bodiless(c)))}
        yield from texts
        level = set()
        for text in texts:
            level.update(substituted(text))
            for part in split_cmd(text)[::2]:
                w = split_words(part)
                last_c = max((k for k, x in enumerate(w) if "c" in x and re.fullmatch(r"-\w+", x)), default=-1)
                for k, x in enumerate(w):
                    prog = os.path.basename(x.lstrip("({!"))
                    if prog == "eval" or prog in SHELLS and k < last_c:
                        level.add(" ".join(w[k + 1:]))
                        break


def text_writes_config(text):
    """One of command_readings holds an output redirection into a carrier file (command_runs drops redirections, so they
    are read here) or a sed with an in-place option on one."""
    return any(m.group(1) and is_env_config(flat(m.group(1))) for m in WRITE_TO.finditer(text)) or \
        "sed" in text and gh_merges(text, 3, match=sed_writes_config)  # 3: the nested texts are readings of their own


def guard_override_bash(cmd):
    if OVERRIDE_VAR not in cmd:
        return
    # write target: the file right after >, >>, tee or in sed -i; reading the same file in a neighbouring command does not count.
    # The patterns see the plain forms inside a quoted text too; the readers of the words see quoted signs and paths
    names = r"[\"']?[^\s;&|>]*(?:%s|\.claude/settings(?:\.local)?\.json)" % "|".join(re.escape(n) for n in PROFILES)
    writes = re.search(r"(?:>[>|]?|\btee\b(?:\s+-\w+)*)\s*" + names, cmd) or \
        re.search(r"\bsed\s+[^;&|\n]*-\w*i[^;&|\n]*?\s" + names, cmd)
    if re.search(r"launchctl\s+setenv", cmd) or writes or any(map(text_writes_config, command_readings(cmd))) or \
            command_runs(command_text(cmd), cmd, tee_writes_config):
        deny("The command carries %s into the environment of future sessions. Only the owner turns on the model rules bypass." % OVERRIDE_VAR)


def secret_var(name):
    """A whole part of the name, split at `_`, digits and a lower-to-upper case change, is a secret word, alone or with a trailing S."""
    for p in re.split(r"[_\d]+|(?<=[a-z])(?=[A-Z])", name):
        p = p.upper()
        if p in SECRET_WORDS or p[-1:] == "S" and p[:-1] in SECRET_WORDS:
            return True
    return False


def env_name(path):
    return isinstance(path, str) and bool(re.fullmatch(ENV_FILE, os.path.basename(path.rstrip("/")), re.I))


def braces(g):
    m = re.search(r"\{([^{}]*)\}", g)
    return [y for x in m.group(1).split(",") for y in braces(g[:m.start()] + x + g[m.end():])] if m else [g]


GLOB_TOKEN = r"(\*+|\?|\[[^\]]*\])"
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", ".next", "dist", "build", "target"}


def glob_names(g, limit=6):
    """Names a glob spells out: each `*` taken as nothing, a letter or a dot, `?` as a letter or a dot, `[…]` as its
    first character (a letter or a dot when negated); past `limit` wildcards only a letter."""
    names, n = [""], 0
    for t in re.split(GLOB_TOKEN, g):
        if not re.fullmatch(GLOB_TOKEN, t):
            opts = [t]
        else:
            n += 1
            body = t[1:-1]
            opts = ["x"] if n > limit else [body[0]] if t[0] == "[" and body[:1] not in ("", "!", "^") else \
                ["", "x", "."] if t[0] == "*" else ["x", "."]
        names = [a + b for a in names for b in opts]
    return names


def env_files_under(root, cap=20000):
    """Names of the .env files under root, skipping dependency and build folders; at most cap entries are looked at."""
    found, seen = set(), 0
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
        seen += len(files) + len(dirs)
        found.update(f for f in files if re.fullmatch(ENV_FILE, f, re.I))
        if seen > cap:  # ponytail: a bounded walk, a huge tree is searched only as far as the cap
            break
    return found


READ_DENY = ("The tool reads %s into the chat: it holds the user's keys. Do not read secrets. Check that a key exists like this: "
             "grep -c '^NAME=.' .env or test -n \"$NAME\".")


def guard_env_read(ti, cwd):
    """Read of a .env file; Grep with a .env path, or with a glob that matches a .env file: `.env` itself, a .env name the
    glob spells out, or a .env file under the search folder. A Grep over a folder without such a glob passes."""
    for k in ("file_path", "path"):
        if env_name(ti.get(k)):
            deny(READ_DENY % ti[k])
    g = ti.get("glob")
    if not isinstance(g, str):
        return
    pats = [x.rstrip("/").rsplit("/", 1)[-1].lower() for x in braces(g)]
    if any(fnmatch.fnmatchcase(".env", p) or any(re.fullmatch(ENV_FILE, n, re.I) for n in glob_names(p)) for p in pats):
        deny(READ_DENY % ("the files of glob " + g))
    root = os.path.join(cwd, os.path.expanduser(ti.get("path") or "."))
    if any(fnmatch.fnmatchcase(f.lower(), p) for f in (env_files_under(root) if os.path.isdir(root) else ()) for p in pats):
        deny(READ_DENY % ("the files of glob " + g))


ENV_WORD = re.compile(ENV_SEARCH + r"(?!/)", re.I)  # a folder named .env (a venv) is not the file
ENV_FILE_OK = {"ls", "test", "[", "[[", "stat", "touch", "chmod", "echo", "printf"}  # names a .env file, never prints it
# grep-like programs by their own option grammar: flags that print only counts, names or nothing, other flags without a
# value, flags with a value (glued or the next word), the same for long options; any other option is not read: no exemption
GREP_LONG_BOOL = {"--ignore-case", "--line-number", "--no-filename", "--with-filename", "--fixed-strings", "--extended-regexp",
                  "--word-regexp", "--line-regexp", "--invert-match", "--recursive", "--null", "--no-messages", "--text"}
GREP_SYNTAX = ("cqlL", "abEFGhHiInorRsTUvVwxyzZP", "ABCDdefm",
               {"--count", "--quiet", "--silent", "--files-with-matches", "--files-without-match"}, GREP_LONG_BOOL,
               {"--regexp", "--file", "--after-context", "--before-context", "--context", "--max-count", "--label", "--include",
                "--exclude", "--exclude-dir"})
NAMES_ONLY = {"grep": GREP_SYNTAX, "egrep": GREP_SYNTAX,
              "rg": ("cql", "abFHiILnNopPsSuUvwxz0", "ABCEefgjMmTtr",
                     {"--count", "--count-matches", "--quiet", "--files-with-matches", "--files-without-match"},
                     GREP_LONG_BOOL | {"--hidden", "--no-ignore", "--smart-case", "--case-sensitive", "--follow"},
                     {"--regexp", "--file", "--glob", "--iglob", "--replace", "--type", "--type-not", "--max-count",
                      "--after-context", "--before-context", "--context", "--encoding", "--threads", "--max-depth"})}
COPIES = {"cp": "aRrfinvpPLHlsuxdT", "mv": "finvuT", "ln": "sfnvirLPT"}  # flags without a value: the last word is the target
FIND_EXEC = {"-exec", "-execdir", "-ok", "-okdir"}
REDIRECT = re.compile(r"(.*?)(<<<|<>|<&?|>>|>[|&]?)(.*)", re.S)
QUOTED_LT, QUOTED_GT = "\x00", "\x01"


def unsubstituted(word):
    """The word without the text of its substitutions: they are checked as commands of their own."""
    for s in substituted(word):
        word = word.replace(s, "", 1)
    return word


def protect_quoted(text):
    """`<` and `>` inside quotes or after a backslash become private characters: only the rest are redirections."""
    out, q, i = [], None, 0
    while i < len(text):
        c = text[i]
        if c == "\\" and q != "'" and i + 1 < len(text):
            out.append(c + text[i + 1].replace("<", QUOTED_LT).replace(">", QUOTED_GT))
            i += 2
            continue
        if q:
            q = None if c == q else q
        elif c in "'\"":
            q = c
        out.append({"<": QUOTED_LT, ">": QUOTED_GT}.get(c, c) if q and c != q else c)
        i += 1
    return "".join(out)


def part_words(part):
    """(words of one command without their redirections, whether a redirection reads a .env file). An unquoted operator
    (`>`, `2>&1`, `<.env`, `x>out`) starts a redirection with its target, as the shell reads it: a word before a glued one
    (`sh>out`) is the word alone. Substitution texts are cut out of the words: they are checked as commands of their own."""
    w = [unsubstituted(x) for x in split_words(protect_quoted(part))]
    args, j, reads = [], 0, False
    while j < len(w):
        r = REDIRECT.match(w[j])
        if not r:
            args.append(w[j])
            j += 1
            continue
        target, j = (r.group(3), j + 1) if r.group(3) else ((w[j + 1] if j + 1 < len(w) else ""), j + 2)
        end = re.search(r"&?[<>]|\)", target)  # `cat<.env>o`, `cat<.env&>o`, `(cat<.env)`: the target ends at the next
        if end:  # operator or `)`, and the rest of the word is read again
            target, rest = target[:end.start()], target[end.start():].lstrip(")")
            if rest:
                w.insert(j, rest)
        reads |= bool(re.fullmatch(ENV_FILE, target, re.I)) and r.group(2).startswith("<")
        x = re.sub(r"&$", "", r.group(1))  # `sh&>out`: the `&` belongs to the operator
        if x and not re.fullmatch(r"\d+|\{\w+\}", x):  # `2>`, `{fd}>`: an fd is no word
            args.append(x)
    return [x.replace(QUOTED_LT, "<").replace(QUOTED_GT, ">") for x in args], reads


def shell_reads_stdin(w, i):
    """(the -c string or None, whether the shell reads its commands from stdin), read by the shell's own option grammar:
    clustered letters, `-o name`, long options, `--` ending the options."""
    c = s = False
    j = i + 1
    while j < len(w):
        a = w[j]
        if a in ("--", "-"):
            j += 1
            break
        if a in ("--rcfile", "--init-file"):
            j += 2
        elif a.startswith("--"):
            j += 1
        elif a[:1] in "-+" and len(a) > 1:
            c, s = c or "c" in a, s or "s" in a
            j += 2 if "o" in a[1:] or "O" in a[1:] else 1
        else:
            break
    if c:
        return (w[j] if j < len(w) else ""), False
    return None, s or j >= len(w)


def heads(parts):
    """The indices of the parts that start a pipeline: the first and each one after a separator other than `|`."""
    return [j for j in range(0, len(parts), 2) if j == 0 or parts[j - 1] != "|"]


def eval_words(w, i):
    """The words the eval at index i runs: past one `--` right after it, which ends its options."""
    return w[i + 2:] if w[i + 1:i + 2] == ["--"] else w[i + 1:]


def subshell_end(words, w, i):
    """The words w (cmd_start's copy of words, program word at i) without the `)` that close the subshells opened before
    the program word, one `)` cut from their end per `(`: `(sh)`, `( sh )` and `( (sh))` run sh alone, while a `)` inside
    the command (a quoted value, a group in eval's text) stays."""
    opens = sum(x[:len(x) - len(x.lstrip("({!"))].count("(") for x in words[:i + 1])
    w = list(w)
    while opens and len(w) > i and w[-1].endswith(")"):
        w[-1], opens = w[-1][:-1], opens - 1
        if not w[-1]:
            w.pop()
    return w


def reads_input(w, depth=0):
    """Whether a pipeline head with the words w reads the pipe into it on: a shell that reads its commands from stdin, tee,
    a bare cat, or an eval whose text has such a head (past three levels any eval)."""
    words = list(w)
    i = cmd_start(w)
    w = subshell_end(words, w, i)
    p = os.path.basename(w[i]) if i < len(w) else ""
    if p == "eval":
        sub = split_cmd(" ".join(eval_words(w, i)))
        return depth >= 3 or any(reads_input(part_words(sub[j])[0], depth + 1) for j in heads(sub))
    return p == "tee" or p == "cat" and len(w) == i + 1 or p in SHELLS and shell_reads_stdin(w, i) == (None, True)


def eval_text(parts, k, w, i, depth=0):
    """The text the eval of part k runs; when a pipe feeds it, what the pipe carries (piped_text) is echoed into the first
    head of the text that reads its input: `echo env | eval sh` runs as `echo env | sh`. One head: a shell, tee and a bare
    cat read their input to its end."""
    text = " ".join(eval_words(w, i))
    t = piped_text(parts, k - 2, depth + 1) if k >= 2 and parts[k - 1] == "|" else None
    if t is None:
        return text
    sub = split_cmd(text)
    j = next((j for j in heads(sub) if reads_input(part_words(sub[j])[0], depth)), None)
    if j is not None:
        sub[j] = "echo %s | %s" % (shlex.quote(t), sub[j])
    return "".join(sub)


def piped_text(parts, j, depth=0):
    """What part j prints into the pipe after it: the words of echo or printf, through tee or a bare cat what reaches them,
    for eval (eval_text) what each segment of its text that is not piped on prints; None for any other program. Past three
    eval levels the dump words of the pipeline up to part j are what it prints, one a line."""
    while True:
        pw = part_words(parts[j])[0]
        pi = cmd_start(pw)
        p = os.path.basename(pw[pi]) if pi < len(pw) else ""
        if p in ("echo", "printf"):
            return " ".join(pw[pi + 1:])
        if p == "eval" and depth >= 3:
            s = j
            while s >= 2 and parts[s - 1] == "|":
                s -= 2
            # ponytail: scans the pipeline again for each such eval, quadratic in the length of a chain of pipes through eval
            return "\n".join(DUMP_WORDS.findall(flat("\n".join(parts[s:j + 1:2])))) or None
        if p == "eval":
            sub = split_cmd(eval_text(parts, j, pw, pi, depth))
            texts = [t for t in (piped_text(sub, x, depth + 1) for x in range(0, len(sub), 2) if sub[x + 1:x + 2] != ["|"])
                     if t is not None]
            return "\n".join(texts) if texts else None
        if p != "tee" and not (p == "cat" and len(pw) == pi + 1) or j < 2 or parts[j - 1] != "|":
            return None
        j -= 2


def shell_text(parts, k, words):
    """The command text that part k hands to a shell: eval's text with the pipe into it (eval_text), a shell's -c string,
    or what is piped (piped_text) into a shell that reads its commands from stdin; None when it is no such part."""
    w = list(words)
    i = cmd_start(w)
    w = subshell_end(words, w, i)
    prog = os.path.basename(w[i]) if i < len(w) else ""
    if prog == "eval":
        return eval_text(parts, k, w, i)
    if prog not in SHELLS:
        return None
    text, stdin = shell_reads_stdin(w, i)
    if text is not None or not stdin:
        return text
    return piped_text(parts, k - 2) if k >= 2 and parts[k - 1] == "|" else None


def grep_words(prog, rest):
    """(whether a flag prints only counts, file names or nothing, the indices of the words of rest that are search patterns)
    of a grep or rg, every option read by that program's grammar; (False, []) for another program or an unknown option. No
    pattern is named where greps differ: `--context` without `=` (BSD takes no next word), a pattern option after a word."""
    if prog not in NAMES_ONLY:
        return False, []
    names, bools, valued, long_names, long_bools, long_valued = NAMES_ONLY[prog]
    hit, given, sure, patterns, words, j = False, False, True, [], [], 0
    while j < len(rest):
        a = rest[j]
        j += 1
        value = None  # the option whose value is the next word
        if a == "--":
            words += range(j, len(rest))
            break
        if a.startswith("--"):
            name = a.split("=", 1)[0]
            if name in long_names:
                hit = True
            elif name in long_valued:
                given |= name in ("--regexp", "--file")
                sure &= not (words and name in ("--regexp", "--file"))
                value = None if "=" in a else name
                sure &= value != "--context"
            elif name not in long_bools:
                return False, []
        elif a.startswith("-") and len(a) > 1:
            for n, ch in enumerate(a[1:]):
                if ch in valued:
                    given |= ch in "ef"
                    sure &= not (words and ch in "ef")
                    value = None if a[n + 2:] else "-" + ch  # the value is the rest of the word or the next word
                    break
                if ch in names:
                    hit = True
                elif ch not in bools:
                    return False, []
        else:
            words.append(j - 1)
        if value:
            patterns += [j] if value in ("-e", "--regexp") and j < len(rest) else []
            j += 1
    return hit, [] if not sure else patterns if given else words[:1]


def names_only(prog, rest):
    """grep or rg with a flag that prints only counts, file names or nothing."""
    return grep_words(prog, rest)[0]


def copy_sources(prog, rest):
    """The words a cp, mv or ln reads: all but the last positional when every option is a known flag without a value;
    otherwise (a target directory option, a value, a long option) every word."""
    if any(a.startswith("-") and (a.startswith("--") or set(a[1:]) - set(COPIES[prog])) for a in rest):
        return rest
    pos = [a for a in rest if not a.startswith("-")]
    return pos[:-1]


NOT_PLAIN = ("#", "$'", "${", "$(", "`", "\\")  # forms the parser here does not read: comments, quoting, expansions
REDIRS = r"(?:\s+\d*>{1,2}&?\s*\S+)*"  # `2>&1`, `> /tmp/x` after a dump word still print the environment
DUMP_WORDS = re.compile(r"(?<![\w.$-])(?:env|printenv)(?![\w.-])"
                        r"|(?<![\w.$-])set" + REDIRS + r"\s*(?:$|[;&|)}`#'\"\\\n])"
                        r"|(?<![\w.$-])(?:export|declare|typeset|readonly)(?:\s+-\w+)*" + REDIRS + r"\s*(?:$|[;&|)}`#'\"\\\n])"
                        r"|(?<![\w.$-])(?:export|declare|typeset|readonly)\s+-\w*p", re.M)


def plain(cmd):
    """The command holds none of NOT_PLAIN: only then are its words read by the parser and its exemptions applied."""
    return not any(t in cmd for t in NOT_PLAIN)


def flat(cmd):
    """The text with line continuations, quotes and backslashes removed, as the shell joins `e\\nv`, `e""nv` or
    `.e\\<newline>nv` into one word."""
    return re.sub(r"[\\'\"]", "", cmd.replace("\\\n", ""))


def env_read(cmd, depth=0):
    """A command that gives a .env file to a program, redirects input from it, sources, copies or moves it; read with the
    parser of archive_runs: the program word after wrappers; substitutions, eval, a shell's -c string and echo piped into
    a shell parsed again by this function, and past that depth any .env name counts. Listing and testing it, grep -c/-q/-l
    on it, a copy into it, find by its name and an output redirect into it are not reads."""
    if depth >= 3:  # past the depth any .env name counts
        return bool(ENV_WORD.search(cmd))
    if any(env_read(command_text(s), depth + 1) for s in substituted(cmd)):
        return True
    parts = split_cmd(cmd)
    for k in range(0, len(parts), 2):
        args, reads = part_words(parts[k])
        if reads:
            return True
        inner = shell_text(parts, k, args)
        if inner is not None:
            if env_read(command_text(inner), depth + 1):
                return True
            continue
        i = cmd_start(args)
        if i >= len(args):
            continue
        prog, rest = os.path.basename(args[i]), args[i + 1:]
        if prog in ENV_FILE_OK or prog == "git" and args[git_sub(args, i):][:1] in (["check-ignore"], ["add"]):
            continue  # git add of a secret has its own refusal
        if names_only(prog, rest) or prog == "find" and not FIND_EXEC & set(rest):
            continue  # find without -exec prints names only
        if prog in COPIES:
            rest = copy_sources(prog, rest)
        if any(ENV_WORD.search(a) for a in [args[i]] + rest):
            return True
    return False


def env_alone(rest):
    """env followed only by its options and assignments: it prints the environment."""
    j = 0
    while j < len(rest):
        if rest[j] in ENV_VALUED:
            j += 2
        elif rest[j].startswith("-") or re.fullmatch(r"\w+=\S*", rest[j]):
            j += 1
        else:
            return False
    return True


def env_dump(cmd, depth=0):
    """'dump' for a command that prints the whole environment (env, printenv, set, export/declare/typeset/readonly without names
    or -p), 'secret' for printenv or declare -p of a secret variable, else None; parsed again like env_read."""
    for s in substituted(cmd) if depth < 3 else []:
        d = env_dump(command_text(s), depth + 1)
        if d:
            return d
    parts = split_cmd(cmd)
    for k in range(0, len(parts), 2):
        raw = wrapper_values_cut(part_words(parts[k])[0])  # `env -u X printenv`: X is no program
        inner = shell_text(parts, k, raw)
        if inner is not None:
            if depth >= 3:  # past the depth any dump word of the handed-on text counts
                if DUMP_WORDS.search(flat(command_text(inner))):
                    return "dump"
                continue
            d = env_dump(command_text(inner), depth + 1)
            if d:
                return d
            continue
        # a word ends at a glued redirection or a subshell end, as in archive_runs; /usr/bin/env is env
        w = [os.path.basename(y) if os.path.basename(y) in WRAPPERS else y for y in (re.split(r"[<>)&]", x, 1)[0] for x in raw) if y]
        i = cmd_start(w)
        # the last env before the program runs it: `env env`, `env -i env` print the environment
        e = next((j for j in reversed(range(min(i, len(w)))) if w[j] == "env"), None)
        if e is not None and env_alone(w[e + 1:]):
            return "dump"
        if i >= len(w):
            continue
        prog, args = os.path.basename(w[i]), w[i + 1:]
        names, opts = [a for a in args if not a.startswith("-")], [a for a in args if a.startswith("-")]
        if prog == "printenv" and not names or prog == "set" and not args or \
                prog in ("export", "declare", "typeset", "readonly") and not names:
            return "dump"
        if (prog == "printenv" or prog in ("declare", "typeset") and any("p" in o for o in opts)) and any(map(secret_var, names)):
            return "secret"
    return None


ENV_FLAGS = {"-i", "-", "--ignore-environment"}


def nested(t, i):
    """Index after the $(…), <(…), >(…), ${…} or `…` that starts at i, read with its own quotes; None when unclosed."""
    if t[i] == "`":
        j = i + 1
        while j < len(t) and t[j] != "`":
            j += 2 if t[j] == "\\" else 1
        return j + 1 if j < len(t) else None
    opn, close = ("{", "}") if t[i + 1] == "{" else ("(", ")")
    depth, j = 1, i + 2
    while j < len(t):
        c = t[j]
        if c == "\\":
            j += 2
        elif c == "'":
            j = t.find("'", j + 1) + 1 or None
        elif c == '"':
            j = dquoted(t, j)
        elif c == "`" or c in "$<>" and t[j + 1:j + 2] == "(" or c == "$" and t[j + 1:j + 2] == "{":
            j = nested(t, j)
        else:
            depth += (c == opn) - (c == close)
            j += 1
            if not depth:
                return j
        if j is None:
            return None
    return None


def dquoted(t, i):
    """Index after the double-quoted string that starts at i; None when unclosed."""
    j = i + 1
    while j is not None and j < len(t):
        c = t[j]
        if c == '"':
            return j + 1
        if c == "\\":
            j += 2
        elif c == "`" or c == "$" and t[j + 1:j + 2] in ("(", "{"):
            j = nested(t, j)
        else:
            j += 1
    return None


def shell_segments(t):
    """The simple commands of t as the shell splits them: [(words as (start, end) spans, separator after, start)], or None when
    the quoting cannot be read (an open quote, a trailing backslash, an unclosed substitution). A redirection's fd and
    target are no words: `env A.B=1 2>&1 > /tmp/x` has the words env and A.B=1."""
    segs, words, start, j, n, redir, begin, op = [], [], None, 0, len(t), False, 0, -1
    while j < n:
        c, nxt = t[j], t[j + 1:j + 2]
        sep = None
        if c in "|&" and op == j:
            pass  # right after a redirection operator the scanner read (not an escaped `\>`): `>|`, `>>|`, `&>|`, `>&|`
        elif c in "\n;()|" or c == "&" and nxt != ">":
            sep = t[j:j + 2] if t[j:j + 2] in ("||", "&&", ";;", "|&") else c
        if sep or c in " \t" or c in "<>" and nxt != "(":
            if start is not None:
                if redir or c in "<>" and re.fullmatch(r"\d+|&|\{\w+\}", t[start:j]):  # a target, an fd: `2>`, `&>`, `{fd}>`
                    redir = False
                else:
                    words.append((start, j))
                start = None
            redir = c in "<>" or redir and not sep
            if sep:
                segs.append((words, sep, begin))  # an empty one keeps the separator: `(grep x f) | sh`
                words, begin = [], j + len(sep)
            j += len(sep) if sep else 2 if c in "<>" and nxt == "&" else 1  # `>&` and `<&` are one operator: `>& 2`
            if c in "<>":
                op = j
            continue
        if start is None:
            start = j
        if c == "\\":
            j = j + 2 if j + 1 < n else None
        elif c == "'":
            j = t.find("'", j + 1) + 1 or None
        elif c == '"':
            j = dquoted(t, j)
        elif c == "`" or c in "$<>" and nxt == "(" or c == "$" and nxt == "{":
            j = nested(t, j)
        else:
            j += 1
        if j is None:
            return None
    if start is not None and not redir:
        words.append((start, n))
    return segs + [(words, "", begin)] if words else segs


def one_quote(x):
    """The word is one single- or double-quoted string."""
    end = x.find("'", 1) + 1 if x[:1] == "'" else dquoted(x, 0) if x[:1] == '"' else None
    return end == len(x)


# a word anywhere in the command, in quotes and substitutions too, that may run a text: a list of the places a shell can
# stand at (`xargs sh`, `"$(sh x)"`, `trap 'sh x' 0`, `A="a b" sh x`) is never whole
RUN_WORDS = re.compile(r"(?<![\w.-])(?:sh|bash|zsh|dash|ksh|csh|tcsh|fish|source|eval|alias|function|xargs|trap|builtin|parallel|script"
                       r"|stdbuf|setsid|arch|watch|noglob|nocorrect|coproc|repeat)(?![\w.-])"
                       r"|(?<!\S)-(?:exec|ok)(?:dir)?\b|(?:^|[\s;&|(`{])\.\s+(?:--\s|[^\s|;&)<>-])")

SYSTEM_BIN = re.compile(r"\A/(?:usr/|opt/homebrew/)?s?bin/(?=[^/]+$)")


def runs_later(text, segs, depth=0):
    """A command of text may run what an earlier one wrote as text, or shadow a text reader: a word of RUN_WORDS, a program
    given by a path outside the system folders or by a word that is not literal, a function definition; in the
    substitutions too."""
    if depth == 0 and RUN_WORDS.search(flat(text)) or depth > 3 or segs is None:
        return True
    for k, (spans, sep, _) in enumerate(segs):
        w = [text[s:e] for s, e in spans]
        f = wrapper_values_cut([SYSTEM_BIN.sub("", flat(x)) for x in w])  # /usr/bin/env is env; `env -u X ./x`: X is no program
        p = cmd_start(list(f))
        # a `=` in the program word is an assignment cmd_start cannot read: `A="a b" ./x`, `A+=1 ./x`
        if p < len(f) and f[p] not in ("[", "[[") and (re.search(r"^[.-]$|[$`*?\[=]", f[p]) or "/" in f[p]) \
                or any(x.startswith("-/") for x in f[:p + 1]):  # a folder named `-`: `time -/x`
            return True
        if len(w) == 1 and sep == "(" and segs[k + 1:k + 2] and segs[k + 1][:2] == ([], ")"):  # `cat() { …`
            return True
    return any(runs_later(x, shell_segments(x), depth + 1) for x in substituted(text))


COMPOUND = {"{", "}", "if", "then", "elif", "else", "fi", "for", "while", "until", "select", "do", "done"}


def heredoc_text(raw):
    """raw without the bodies of its heredocs (their markers a space) when every one has a quoted marker and goes only to
    text readers; raw itself where a marker may not start a heredoc for the shell, or its body may reach a program running
    it: any other `<<`, an UNCUT form, `((`, case, an open quote or a trailing backslash on the marker's line, a missing
    closing marker, `<(` or `>(`, a compound command and a pipe into another program, or runs_later
    (requirement Text in a command that is not plain)."""
    lines, out, marks, i, at = raw.split("\n"), [], [], 0, 0
    while i < len(lines):
        line, last, bare = lines[i], 0, ""
        i += 1
        found = list(HEREDOC.finditer(line))
        for m in found:
            if not m.group(2) or re.search(r"[^\S \t]", m.group()) or line[m.end():m.end() + 1] not in ("", " ", "\t", ";", "|", "&", ")", "<", ">"):
                return raw
            while i < len(lines) and (lines[i].lstrip("\t") if m.group(1) else lines[i]) != m.group(3):
                i += 1
            if i == len(lines):
                return raw
            i += 1
            bare += line[last:m.start()] + " "
            marks.append([at + len(bare), 0])
            bare, last = bare + "HEREDOC ", m.end()
        bare += line[last:]
        at += len(bare) + 1
        for x in marks[len(marks) - len(found):]:
            x[1] = at  # where the line after the marker's line starts
        out.append(bare)
    text = "\n".join(out)
    if not marks or "<<" in text.replace("\\\n", "") or "((" in text or "<(" in text or ">(" in text or UNCUT.search(text) or re.search(r"\bcase\b", text):
        return raw
    text += "\n:"  # a last command, so the end of the last line is seen as every other
    try:
        segs = shell_segments(text)
        if runs_later(text, segs):
            return raw
    except RecursionError:
        return raw
    # each marker, put back as a word, is a word of its own for the shell, and its line ends outside quotes: the scanner
    # reads left to right, so the first one is right by the text before it and each next one by the ones before
    owner = {s: k for k, (spans, _, _) in enumerate(segs) for s, _ in spans}
    begins = {begin for _, _, begin in segs}

    def reader(k):
        spans, _, begin = segs[k]
        w = [flat(text[s:e]) for s, e in spans]
        p = cmd_start(list(w))
        return p < len(w) and os.path.basename(w[p]) in TEXT_SINKS and not any(x.startswith("-") for x in w[:p]) \
            and not re.search(r"[<>]", text[begin:spans[p][1]])

    readers = [reader(k) for k in range(len(segs))]
    text_only = readers + [False]  # the segment and every one after it in its pipeline
    for k in reversed(range(len(segs))):
        text_only[k] = readers[k] and (segs[k][1] not in ("|", "|&") or text_only[k + 1])
    into_other = any(segs[k - 1][1] in ("|", "|&") and not readers[k] for k in range(1, len(segs)))
    # a compound command anywhere: which pipe carries whose output is not read
    if into_other and any(sep in ("(", ")") or any(text[s:e] in COMPOUND for s, e in spans) for spans, sep, _ in segs):
        return raw
    for s, eol in marks:
        k = owner.get(s)
        if k is None or eol not in begins or not text_only[k]:
            return raw
    for s, _ in reversed(marks):
        text = text[:s] + text[s + len("HEREDOC"):]
    return text[:-2]


def dump_text(raw, files=False):
    """raw with the spans the shell reads as text replaced by a space: a whole quoted argument of grep or rg and an env
    that runs a program that is no dump word (requirement Environment dumps refused), with `files` only a whole quoted
    search pattern of grep or rg when nothing runs_later; raw itself where this reading may differ from the shell's: a #, an
    UNCUT form, a heredoc, case, an open quote, a trailing backslash."""
    if "#" in raw or UNCUT.search(raw) or HEREDOC.search(raw) or re.search(r"\bcase\b", raw):
        return raw
    try:
        segs = shell_segments(raw)
    except RecursionError:
        return raw
    if segs is None:
        return raw
    subst = lambda x: substitution(x) or "${" in x
    dump = lambda x: subst(x) or DUMP_WORDS.search(flat(x)) or re.search(r"[*?\[]", x)  # a glob may expand to a dump word
    # a nested env (`env env ls`) is read on as env, only as a literal word: a substitution, a `$`, a backquote or a glob
    # may be anything
    nested = lambda x: os.path.basename(flat(x)) == "env" and not subst(x) and not re.search(r"[$`*?\[]", x)
    # output that may reach a program running it (a pipe into anything but a bare text reader, >(…)) keeps every search counted
    readers = TEXT_SINKS - {"python", "python3", "node"}
    piped = ">(" in raw or any(segs[k - 1][1] in ("|", "|&") and os.path.basename(flat(raw[slice(*segs[k][0][0])]) if segs[k][0] else "")
                               not in readers for k in range(1, len(segs)))
    cuts = []
    # a redirection before the program word (zsh `>!`, `>&!` included) may hide its grammar: that segment is not cut
    redirected = lambda begin, end: re.search(r"[<>]", raw[begin:end])
    for k, (spans, _, begin) in enumerate(segs):
        w = [raw[s:e] for s, e in spans]
        f = [flat(x) for x in w]
        e = next((i for i, x in enumerate(f) if os.path.basename(x) == "env"), None)
        # an option before the program (`sudo -u grep`, `exec -a grep`) may take the next word as its value: no cut
        if not files and e is not None and cmd_start(f[:e]) == e and not any(x.startswith("-") for x in f[:e]):
            j, p = e + 1, len(w)  # an env that cannot be read leaves the whole segment counted
            while j < len(w) and (nested(w[j]) or not dump(w[j])):
                if nested(w[j]):
                    j += 1
                elif f[j] in ENV_FLAGS or "=" in f[j] and not f[j].startswith("-"):  # env takes any word with = as an assignment
                    j += 1
                elif f[j] in ENV_VALUED and j + 1 < len(w) and not dump(w[j + 1]):
                    j += 2
                elif not f[j].startswith("-") and not redirected(begin, spans[j][1]):
                    cuts += spans[e:j + 1]
                    p = j
                    break
                else:
                    break
        else:
            p = cmd_start(list(f))
            if any(x.startswith("-") for x in f[:p]) or p < len(f) and redirected(begin, spans[p][1]):
                continue
        prog = os.path.basename(f[p]) if p < len(f) else ""
        if piped or prog not in ("grep", "rg") or prog == "rg" and any(x.startswith(("--pre", "--hostname-bin")) for x in f[p + 1:]):
            continue
        args = [p + 1 + i for i in grep_words(prog, f[p + 1:])[1]] if files else range(p + 1, len(w))
        cuts += [spans[i] for i in args if one_quote(w[i]) and not subst(w[i])]
    out, last = [], 0
    for s, e in sorted(cuts):
        out += [raw[last:s], " "]
        last = e
    text = "".join(out) + raw[last:]
    try:
        return raw if files and runs_later(text, shell_segments(text)) else text
    except RecursionError:
        return raw


def guard_secrets_bash(cmd, cwd, raw=None):
    """cmd is the command without text (command_text), raw the whole. A guard against the agent's accidental reads, not a
    boundary (docs/hooks.md lists known bypasses): the parser and its exemptions apply only when the command outside its
    text-reader heredoc bodies is plain; otherwise any .env name and any dump word counts outside the heredoc bodies of
    heredoc_text and the text spans of dump_text."""
    raw = cmd if raw is None else raw
    readable = plain(strip_heredocs(raw))
    for m in re.finditer(r"(?i)\b(?:echo|printf)\b([^;&|\n]*)", cmd):
        if any(map(secret_var, re.findall(r"\$\{?(?!#)([A-Za-z_]\w*)", m.group(1)))):
            deny("The command prints a secret variable. Check that it exists without printing it: test -n \"$NAME\" && echo set.")
    bare = raw if readable else heredoc_text(raw)
    text = raw if readable else dump_text(bare)
    if env_dump(cmd) or not readable and (DUMP_WORDS.search(text) or DUMP_WORDS.search(flat(text))):
        deny("The command prints the whole environment or a secret. Ask for a specific non-secret variable.")
    for m in re.finditer(r"(?<![>\d])>\s*(" + ENV_FILE + ")", cmd):
        p = os.path.join(cwd, os.path.expanduser(m.group(1)))
        if os.path.exists(p):
            deny("Overwriting %s with > erases the user's keys. Append an empty field with >>." % m.group(1))
    if re.search(r"\bgit\b[^;&|\n]*\badd\b", cmd):
        add = re.search(r"\badd\b([^;&|\n]*)", cmd).group(1)
        if re.search(ENV_SEARCH, add):
            deny("Do not add .env to git: it holds secrets.")
        if re.search(r"(?:^|\s)(-A|--all|\.|-u)(?:\s|$)", add):
            root = git_root(cwd)
            out = sh(["git", "-c", "core.quotepath=off", "status", "--porcelain", "--untracked-files=all"], cwd=root or cwd)
            bad = [l[3:] for l in out.splitlines() if re.fullmatch(ENV_FILE, os.path.basename(l[3:].strip('"')))]
            if bad:
                deny("git add would take files with secrets: %s. Add them to .gitignore or add files by name." % ", ".join(bad))
    text = raw if readable else dump_text(bare, files=True)
    if env_read(cmd) if readable else ENV_WORD.search(text) or ENV_WORD.search(flat(text)):
        deny("The command reads .env (a path given to a program, an input redirect, source, a copy or a move): it holds the user's "
             "keys. Do not print secrets. Check that a key exists like this: grep -c '^NAME=.' .env or test -n \"$NAME\".")


WT_RULE = ("The project has one working folder. Copies: the built-in Claude Code worktree or a temporary folder "
           "(scratchpad or /tmp) through git worktree add; remove them after yourself.")
WT_WRAPPERS = ("env", "exec", "command", "nohup", "time", "caffeinate")


def codex_worktree_cli(cmd):
    """A codex run with the built-in --worktree: Codex puts the copy into ~/.codex/worktrees.
    Words inside quotes (commit text etc.) do not count as a command."""
    for seg in re.split(r"&&|\|\||[;&|\n()]", cmd):
        try:
            words = shlex.split(seg)
        except ValueError:
            words = seg.split()
        i = 0
        while i < len(words) and (re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=.*", words[i]) or words[i] in WT_WRAPPERS):
            i += 1
        if i >= len(words):
            continue
        prog, args = os.path.basename(words[i]), words[i + 1:]
        if prog == "codex" and any(a == "--worktree" or a.startswith("--worktree=") for a in args):
            return "codex --worktree puts the copy into ~/.codex/worktrees"
    return None


WT_PLAIN = ("Only the plain form passes: git worktree add [-q | --quiet] [-b <name> | -B <name> | --detach | -f] <path> [<commit>], "
            "a command of its own, the path literal or after ~, $HOME, $TMPDIR or ${TMPDIR:-/tmp}, under a temporary folder")
WT_PREFIX = re.compile(r"(~|\$HOME|\$TMPDIR|\$\{TMPDIR:-/tmp\})(?=/|$)")


def wt_add(w):
    """The words of one command hold a worktree add: the words `worktree add` anywhere, or a git program word whose
    subcommand is a variable, follows an alias option, or is `worktree` followed by an expansion."""
    if any(a == "worktree" and w[k + 1:k + 2] == ["add"] for k, a in enumerate(w)):
        return True
    v = list(w)
    i = cmd_start(v)
    if i >= len(v) or os.path.basename(v[i]) != "git":
        return False
    s = git_sub(v, i)
    sub, nxt = (v[s:s + 2] + ["", ""])[:2]
    return bool(re.search(r"[$`]", sub) or sub == "worktree" and re.search(r"[$`]", nxt)) or any("alias." in x for x in v[i + 1:s])


def wt_nested(w, depth=0):
    """A worktree add in the words of eval or in the -c string of a shell, read as commands."""
    for k, a in enumerate(w):
        prog = os.path.basename(a)
        if prog == "eval" or prog in SHELLS and any(re.fullmatch(r"-\w*c\w*", x) for x in w[k + 1:k + 3]):
            inner = " ".join(w[k + 1:])
            return any(wt_add(split_words(p)) or depth < 3 and wt_nested(split_words(p), depth + 1)
                       for p in split_cmd(inner)[::2] + substituted(inner))
    return False


def wt_plain_problem(w, earlier, cwd):
    """Why a worktree add is not the plain form under a temporary root, or None. earlier: the words of the commands
    before it on the line."""
    if w[:3] != ["git", "worktree", "add"]:
        return "not a plain git worktree add"
    if any(re.search(r"[()<>;&|]", x) for x in w[3:]):
        return "a shell operator or redirection in its words"
    pos, j = [], 3
    while j < len(w):
        if w[j] in ("-b", "-B") and j + 1 < len(w):
            j += 2
        elif w[j] in ("--detach", "-f", "-q", "--quiet"):
            j += 1
        elif w[j].startswith("-"):
            return "option %s" % w[j]
        else:
            pos.append(w[j])
            j += 1
    if not 1 <= len(pos) <= 2 or len(pos) == 2 and re.search(r"[$`]", pos[1]):
        return "the words after the options are not <path> [<commit>]"
    path = pos[0]
    m = WT_PREFIX.match(path)
    prefix, tail = (m.group(1), path[m.end():]) if m else ("", path)
    if re.search(r"[$`*?\[{]", tail) or path.startswith("~") and not prefix:
        return "the path %s holds an expansion" % path
    if any(os.path.basename(x) == "ln" for x in earlier):
        return "an ln earlier on the line"
    if "TMPDIR" in prefix:
        if any(re.fullmatch(r"TMPDIR(\+?=.*)?", x) for x in earlier):
            return "TMPDIR is changed earlier on the line"
        return "the path leaves the temporary folder" if ".." in tail.split("/") else None
    if not prefix and not path.startswith("/") and any(x in ("cd", "pushd", "popd") for x in earlier):
        return "a relative path after a folder change earlier on the line"
    full = HOME + tail if prefix else os.path.join(cwd, path)
    if not any(under(full, r) for r in TMP_ROOTS):
        return "the path %s is outside the temporary folder" % path
    return None


def guard_worktree(cmd, cwd):
    """git worktree add passes only in the plain form under a temporary root (Worktree add by shell words, Worktree
    path line state). A guard against accidents by the forms it reads, not a boundary."""
    text = strip_heredocs(cmd)
    bare = re.sub(r"\$(?=['\"])|[\"'\\]", "", text)
    if UNCUT.search(text) and re.search(r"\bworktree\s+add\b", bare):
        deny("git worktree add refused: the line holds $'…', =(…), a # word or a ${…} the hook cannot read. %s. %s" % (WT_PLAIN, WT_RULE))
    earlier = []
    for part in split_cmd(text)[::2]:
        w = split_words(part)
        why = wt_plain_problem(w, earlier, cwd) if wt_add(w) else "inside eval or a shell -c string" if wt_nested(w) else None
        if why:
            deny("git worktree add refused: %s. %s. %s" % (why, WT_PLAIN, WT_RULE))
        earlier += [x.lstrip("({!") for x in w]
    if any(wt_add(split_words(p)) for s in substituted(text) for p in split_cmd(s)[::2]):
        deny("git worktree add refused: inside a substitution. %s. %s" % (WT_PLAIN, WT_RULE))
    why = codex_worktree_cli(cmd)
    if why:
        deny("%s. For Codex a copy goes only into a temporary folder: git worktree add, then codex exec -C <worktree>. %s" % (why, WT_RULE))


# the forms strip_patterns leaves uncut and every ${, a plain parameter expansion too: read again with quotes ignored
UNREADABLE = re.compile(UNCUT.pattern + r"|\$\{")
MERGE_API = re.compile(r"(?:^|/)pulls/[^/\s?#]+/merge/?(?:[?#].*)?$")  # gh api sends a query string with the path
MERGE_RULE = ("A direct merge (gh pr merge, gh api .../pulls/<n>/merge) in a project with a solo-sdd/ tree skips the gates of "
              "sdd-pr.py merge: human merge, behind, code scanning, «Owner only:» paths and checklists. Merge by the /ship skill: "
              "python3 ~/.local/bin/sdd-pr.py open <worktree> <main> <title>, then wait <url>, then "
              "sdd-pr.py merge <url> <squash|merge|rebase> <hash>.")


def gh_merge_words(w):
    """The words of one command, quotes removed, run gh pr merge or gh api …/pulls/<n>/merge."""
    i = cmd_start(w)
    if i >= len(w) or os.path.basename(w[i]) != "gh":
        return False
    pos, j = [], i + 1
    while j < len(w):
        if w[j] in ("-R", "--repo"):
            j += 2
            continue
        if not w[j].startswith("-"):
            pos.append(w[j])
        j += 1
    return pos[:2] == ["pr", "merge"] or pos[:1] == ["api"] and any(MERGE_API.search(x) for x in pos[1:])


def shell_words(seg):
    """The words of seg split at unquoted space, tab and newline, with their quotes and backslashes kept; a $(…) or `…`
    stays inside its word, its parentheses counted as substituted counts them."""
    out, cur, q, depth, i = [], [], None, 0, 0
    while i < len(seg):
        c = seg[i]
        if c == "\\" and q != "'":
            cur.append(seg[i:i + 2])
            i += 2
            continue
        if depth and q != "`":
            depth += {"(": 1, ")": -1}.get(c, 0)
        elif q:
            q = None if c == q else q
            if c == "$" and q == '"' and seg[i + 1:i + 2] == "(":
                depth, c, i = 1, "$(", i + 1
        elif c in "'\"`":
            q = c
        elif c == "$" and seg[i + 1:i + 2] == "(":
            depth, c, i = 1, "$(", i + 1
        elif c in " \t\n":
            if cur:
                out.append("".join(cur))
                cur = []
            i += 1
            continue
        cur.append(c)
        i += 1
    return out + (["".join(cur)] if cur else [])


REDIR_WORD = re.compile(r"\d*(?:&>>|&>|>>|>&|>\||<&|<>|<<<|<<|>|<)-?")  # an operator alone: its target is the next word


PROG_NAMES = {"git", "gh", "eval", *SHELLS, *WRAPPERS}


def assignment_words(y):
    """The words of one leading assignment word. One holding a substitution (TS=$(date +%s)) stays one word, its quotes
    kept: split_words would cut it at the space inside and take the piece after it for the program. One whose
    substitution, backquote or quote is unclosed (Broken input) is read from its first program name on."""
    if not substitution(y):
        return split_words(y)
    if len(shell_words(y + " x")) == 2:  # the word ends where it should: closed
        return [y]
    p = split_words(y)
    return p[next((k for k, x in enumerate(p) if os.path.basename(x) in PROG_NAMES), len(p)):]


def gh_merges(cmd, depth=0, subs=None, match=gh_merge_words):
    """A gh pr merge or gh api …/pulls/<n>/merge run, read as archive_runs reads an archive: the program word after
    wrappers and assignments; substitutions (each a command list again), eval and a shell's -c string are parsed again;
    an argument of another program is not a run. subs: the substitutions to read instead of those of cmd. match: the
    test of one command's words (the merge guard's by default)."""
    if depth < 3 and any(gh_merges(command_text(x), depth + 1, match=match) for x in (substituted(cmd) if subs is None else subs)):  # its heredocs and messages are text too
        return True
    for part in split_cmd(cmd)[::2]:
        # a redirection (>/dev/null, 2>&1, `> out` with its target) is not a word of the command, wherever it stands; it is
        # told by its unquoted operator, so the words are read with their quotes first and unquoted after
        kept, skip = [], False
        for y in shell_words(part):
            if skip or REDIR_WORD.match(y):
                skip = not skip and bool(REDIR_WORD.fullmatch(y))
                continue
            kept.append(y)
        raw, lead = [], True
        for y in kept:  # only the assignments before the program: a later NAME=$(…) word is split as the shell splits it
            lead = lead and (y in ("(", "{", "!") or bool(re.match(r"[({!]*[A-Za-z_]\w*=", y)))
            raw += assignment_words(y) if lead else split_words(y)
        w = [os.path.basename(x) if os.path.basename(x) in WRAPPERS else x for x in (re.split(r"[<>)&]", y, 1)[0] for y in raw)]
        # an assignment with a quoted value holding spaces (FOO='a b') is unquoted here, cmd_start would take it for the program
        w = ["A=x" if re.fullmatch(r"[A-Za-z_]\w*=[\s\S]*", x) else x for x in w]
        i = cmd_start(w)
        prog = os.path.basename(w[i]) if i < len(w) else ""
        if depth < 3 and prog == "eval":
            if gh_merges(" ".join(eval_words(raw, i)), depth + 1, match=match):
                return True
        elif depth < 3 and prog in SHELLS:
            c = next((k for k in range(i + 1, len(w)) if re.fullmatch(r"-\w*c\w*", w[k])), None)
            if c is not None and c + 1 < len(w) and gh_merges(raw[c + 1], depth + 1, match=match):
                return True
        elif match(w[i:]):  # cmd_start has already stripped a leading ( { ! in place: the match reads from the program
            return True
    return False


def command_runs(text, raw, match):
    """Whether a command of the line passes match. text is command_text: messages, patterns and heredoc bodies for text
    readers are cut. Its substitutions are taken from raw: strip_message requotes a part, which hides a heredoc marker
    inside its substitution. A form it cannot cut (UNREADABLE) is read once more with quotes ignored."""
    return gh_merges(text, subs=substituted(strip_heredocs(raw)), match=match) or bool(
        UNREADABLE.search(text) and gh_merges_unquoted(text, match))


def gh_merges_unquoted(cmd, match=gh_merge_words):
    """For a form whose quotes this reader cannot follow (UNREADABLE): every stretch between shell separators, quotes
    ignored, is read as a command, so a gh merge hidden by a moved quote boundary is found; a message or comment that
    does not start a stretch with gh is still text. Words are read as gh_merges reads them: no backslash, a wrapper by
    its name."""
    def word(x):
        x = x.replace("\\", "").strip("'\"")
        return os.path.basename(x) if os.path.basename(x) in WRAPPERS else x
    return any(match([word(x) for x in seg.split()]) for seg in re.split(r"&&|\|\||[;&|\n()`]|\$\(", cmd))


def guard_merge(text, cwd, raw):
    if not command_runs(text, raw, gh_merge_words):
        return
    root = git_root(cwd)
    if root and os.path.isdir(os.path.join(root, "solo-sdd")):
        deny(MERGE_RULE)


# git's own option names (`git push -h`, `git reset -h`); a test checks them against the git on PATH
PUSH_FORCE_OPTS = ("--force", "--force-with-lease", "--force-if-includes", "--mirror")
PUSH_VALUE_OPTS = ("--repo", "--receive-pack", "--exec", "--push-option", "--recurse-submodules")
RESET_HARD_OPT = "--hard"
HISTORY_RULE = ("A forced push (`--mirror` is one) and a hard reset are refused: the global rules (section 13) say \"No `--force` and no "
                "`git reset --hard`\". Instead of a forced push, make a new commit and push it normally; instead of a hard "
                "reset, keep the work with `git stash` or drop one file's edits with `git restore <path>`.")


def long_prefix(a, names):
    """a (before `=`) is a long option of `names` or a prefix of one, as git's parse-options reads `--force-w`; an
    ambiguous prefix git refuses anyway counts too."""
    name = a.split("=", 1)[0]
    return len(name) > 2 and any(n.startswith(name) for n in names)


def push_forced(args):
    """The arguments of git push force an update: a force option (also in a short cluster before the value letter -o),
    or a refspec starting with +, also after --."""
    k = 0
    while k < len(args):
        a = args[k]
        k += 1
        if a == "--":
            return any(x.startswith("+") for x in args[k:])
        if a.startswith("--"):
            if long_prefix(a, PUSH_FORCE_OPTS):
                return True
            k += "=" not in a and long_prefix(a, PUSH_VALUE_OPTS)  # its value is the next word
        elif a.startswith("-") and len(a) > 1:
            for n, ch in enumerate(a[1:]):
                if ch == "o":  # the rest is its value, or the next word is
                    k += n == len(a) - 2
                    break
                if ch == "f":
                    return True
        elif a.startswith("+"):
            return True
    return False


def git_history_words(w):
    """The words of one command, quotes removed, run git push with a force or git reset with --hard (before --)."""
    i = cmd_start(w)
    if i >= len(w) or os.path.basename(w[i]) != "git":
        return False
    j = git_sub(w, i, GIT_GLOBAL_VALUED | {"--attr-source", "--config-env"})  # git 2.54 reads their value as the next word
    sub, args = w[j:j + 1], w[j + 1:]
    if sub == ["push"]:
        return push_forced(args)
    return sub == ["reset"] and any(long_prefix(a, (RESET_HARD_OPT,)) for a in (args[:args.index("--")] if "--" in args else args))


def git_history_runs(text, raw):
    """A forced push or a hard reset run, read as guard_merge reads a merge (Forced push refused, Hard reset refused)."""
    return command_runs(text, raw, git_history_words)


def guard_history(text, raw):
    """In any project: an accident guard by the plain forms, not a boundary; branch protection is the boundary for a push."""
    if git_history_runs(text, raw):
        deny(HISTORY_RULE)


STATUS_FIELDS = ("STATUS", "CHANGE", "BRANCH", "WORKTREE", "COMMIT", "ARCHIVE", "VALIDATE", "TESTS", "LIVE",
                 "REVIEW", "AGENTS", "HOOKS", "NOT_VERIFIED", "NOTES")
STATUS_VALUES = ("archived", "not_ready", "blocked")


def parse_status(message):
    """Fields of the status block, or None if the message has no line starting with STATUS:."""
    lines = [l.lstrip() for l in message.splitlines()]
    if not any(l.startswith("STATUS:") for l in lines):
        return None
    fields = {}
    for l in lines:
        m = re.match(r"(%s):(.*)" % "|".join(STATUS_FIELDS), l)
        if m:
            fields.setdefault(m.group(1), m.group(2).strip())
    return fields


EXIT_FORM = r"exit(?:s|ed)?(?: with)?(?: code| status)?|return ?code|rc"
EXIT_OPEN = r"[(\[{\"'`]"  # one may stand before the number: `exited (1)`
EXIT_0 = r"(?i)(?:%s)(?: ?[:=] ?| |(?=" + EXIT_OPEN + "))" + EXIT_OPEN + r"?0(?:[ ;,)\]}\"'`]|$)"
# a non-zero exit in any place; after a plain `exit` any signs may stand before the number: `exit ** 1`
EXIT_BAD = r"(?i)\b(?:exit\b\W*|(?:%s)\b ?[:=]? ?" + EXIT_OPEN + r"?-?)0*[1-9][0-9]*"


def exit_parts(value):
    """(the texts the exits are looked for in, the words of an exit there): what follows each " -> ", where `code` at the start
    is an exit too; without an arrow the whole value."""
    value = " ".join(value.split())  # a long run of spaces would backtrack
    arrows = [x.strip() for x in value.split("->")]
    return (arrows[1:], EXIT_FORM + "|^code") if len(arrows) > 1 else (arrows, EXIT_FORM)


def exit_failure(value):
    """The words of the first non-zero exit after the first arrow (without an arrow, anywhere), else ""."""
    parts, form = exit_parts(value)
    return next((m.group() for m in (re.search(EXIT_BAD % form, p) for p in parts) if m), "")


def exit_zero(value):
    """The exit after the first " -> " (without an arrow, at the start) is 0 in one of the forms of EXIT_FORM or, after an
    arrow, `code 0`; notes and other commands after it are allowed (`npm test -> exit 0 (250 files); lint -> exit 0`), a
    non-zero exit after the first arrow (without an arrow, anywhere) is not."""
    parts, form = exit_parts(value)
    zero = EXIT_0 % form
    # an exit right after an arrow is a zero one: neither `-> code 1` nor `-> exit 0x` nor `-> exit failed`
    head = r"(?i)exit\b|(?:%s)\b ?[:=]? ?%s?-?[0-9]" % (form, EXIT_OPEN)
    return bool(re.match(zero, parts[0])) and not exit_failure(value) and not any(
        re.match(head, p) and not re.match(zero, p) for p in parts)


def live_problems(value):
    """LIVE is one command: outside quotes and without `\\` there is no `&&`, `||`, `;`, `|` and no leading `cd ` (the text before the first arrow is checked).
    An unclosed quote: the rest counts as quoted, no refusal."""
    cmd, sign, q, i = re.split(r"\s*->\s*", value)[0], None, None, 0
    if cmd.lstrip().startswith("cd "):
        sign = "cd "
    while sign is None and i < len(cmd):
        c = cmd[i]
        if q:
            q = None if c == q else q
            i += 1 if c == "\\" and q == '"' else 0
        elif c == "\\":
            i += 1
        elif c in "'\"":
            q = c
        else:
            sign = next((s for s in ("&&", "||", ";", "|") if cmd.startswith(s, i)), None)
        i += 1
    return [] if sign is None else ["LIVE: the command has «%s» outside quotes: one command from the WORKTREE root is needed; make a multi-step scenario "
                                    "a stand (a script in the repository) and give its call in LIVE, the dispatcher shortens the output" % sign]


def archived_problems(f, cwd):
    problems = ["field missing or empty: %s" % n for n in STATUS_FIELDS if not f.get(n)]
    wt = os.path.join(cwd, os.path.expanduser(f["WORKTREE"])) if f.get("WORKTREE") else git_root(cwd)
    if not wt or not os.path.exists(os.path.join(wt, ".git")):
        return problems + ["WORKTREE is not a git working copy (no folder or no .git in it): %s" % (wt or "git root for cwd not found")]
    wt = nfc(os.path.realpath(wt))
    head = git_strict(["git", "rev-parse", "HEAD"], cwd=wt).strip()
    commit = f.get("COMMIT", "")
    if commit and not (re.fullmatch(r"[0-9a-fA-F]{7,}", commit) and head.startswith(commit.lower())):
        problems.append("COMMIT %s is not the start of the last commit HEAD %s (at least 7 hex digits needed)" % (commit, head))
    name = f.get("CHANGE", "")
    arch = f.get("ARCHIVE", "")
    tree = process_root(wt)
    if arch:
        a = nfc(os.path.realpath(os.path.join(wt, arch)))
        if not (os.path.isdir(a) and a.startswith(os.path.join(wt, tree, "changes", "archive") + "/")):
            problems.append("ARCHIVE %s is not an existing folder inside %s/changes/archive/ in %s" % (arch, tree, wt))
        elif name and not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}-" + re.escape(nfc(name)), os.path.basename(a)):
            problems.append("ARCHIVE %s is not the archive of CHANGE %s: the folder name must be <YYYY-MM-DD>-%s" % (arch, name, name))
    if name and os.path.exists(os.path.join(wt, tree, "changes", name)):
        problems.append("%s/changes/%s is still in %s: the change was not moved to the archive" % (tree, name, wt))
    main = main_checkout(wt, run=git_strict)
    if name and os.path.exists(os.path.join(main, process_root(main), "changes", name, "CLAIM")):
        problems.append("the CLAIM of change %s is still in the main folder %s: remove it" % (name, main))
    for n in ("VALIDATE", "TESTS"):
        if f.get(n) and not exit_zero(f[n]):
            words = exit_failure(f[n])
            problems.append("%s: after the first « -> » there must be «exit 0», and no non-zero exit code after it; %snow: %s"
                            % (n, "read as a non-zero exit: «%s»; " % words if words else "", f[n]))
    return problems + live_problems(f.get("LIVE", ""))


def status_problems(message, cwd):
    """Mismatches of the orchestrator status with git and files; an empty list means all is right or this is not a status."""
    f = parse_status(message)
    if f is None:
        return []
    if f.get("STATUS") not in STATUS_VALUES:
        return ["STATUS «%s» is not one of: %s" % (f.get("STATUS", ""), ", ".join(STATUS_VALUES))]
    if f["STATUS"] != "archived":
        return ["field missing or empty: %s" % n for n in ("CHANGE", "NOTES") if not f.get(n)]
    return archived_problems(f, cwd)


def guard_question(ti, cwd):
    """An AskUserQuestion window in the reply language: questions, option labels and descriptions together; an input
    of another shape passes."""
    qs = ti.get("questions") if isinstance(ti, dict) else None
    if not isinstance(qs, list):
        return
    parts = []
    for q in qs:
        if isinstance(q, dict):
            parts.append(q.get("question"))
            for o in q.get("options") if isinstance(q.get("options"), list) else []:
                if isinstance(o, dict):
                    parts += [o.get("label"), o.get("description")]
    lang = wrong_language("\n".join(p for p in parts if isinstance(p, str)), reply_language(git_root(cwd) or cwd))
    if lang:
        deny("The question window is not in %s. Rewrite the questions and options in %s." % (lang, lang))


def fail_closed(name, fn, *args):
    """fn(*args) of a secret check or of the input it is built from; an exception is logged and refuses the call."""
    try:
        return fn(*args)
    except Exception as e:
        log_error("guard " + name, e)
        deny("The guard hook could not finish its `%s` check, so the call is refused (the secret checks fail closed); "
             "the error is in ~/.claude/hook-state/errors.log." % name)


WRITE_TOOLS = ("Write", "Edit", "MultiEdit", "NotebookEdit")
SECRET_TOOLS = WRITE_TOOLS + ("Read", "Grep", "Bash", "Monitor")  # the tools a secret check reads; their unreadable input fails closed


def guard_input(inp):
    """(tool, tool_input, session id, cwd) of a PreToolUse input. Raises on input that is not an object and, for a tool
    of SECRET_TOOLS, on a `tool_input` that is not an object or a `cwd` that is not a string (absent or null is absent)."""
    if not isinstance(inp, dict):
        raise TypeError("the input is not a JSON object")
    tool, ti, cwd = inp.get("tool_name"), inp.get("tool_input"), inp.get("cwd")
    if tool in SECRET_TOOLS:
        if not isinstance(ti, (dict, type(None))):
            raise TypeError("tool_input is not an object")
        if not isinstance(cwd, (str, type(None))):
            raise TypeError("cwd is not a string")
    return tool, ti or {}, inp.get("session_id", ""), os.path.realpath(cwd or os.getcwd())


def text_field(ti, *keys):
    """The first non-empty of the string fields `keys` of a tool input, else ""; a present field that is not a string raises."""
    values = [ti.get(k) for k in keys if ti.get(k) is not None]
    bad = [v for v in values if not isinstance(v, str)]
    if bad:
        raise TypeError("%s is not a string: %s" % ("/".join(keys), type(bad[0]).__name__))
    return next((v for v in values if v), "")


def skill_input(inp):
    """(command, cwd) of a PreSkillShellCommand input; raises on a `tool_input` that is not an object and on a command
    or `cwd` that is absent, null or not a string (an empty `cwd` too): a skill's command is never checked elsewhere."""
    ti = inp.get("tool_input")
    if not isinstance(ti, dict):
        raise TypeError("tool_input is not an object")
    cmd, cwd = ti.get("command"), inp.get("cwd")
    if not isinstance(cmd, str):
        raise TypeError("tool_input.command is not a string: %s" % type(cmd).__name__)
    if not isinstance(cwd, str) or not cwd:
        raise TypeError("cwd is not a non-empty string: %s" % type(cwd).__name__)
    return cmd, os.path.realpath(cwd)


def guard_skill_shell(inp):
    """PreSkillShellCommand (Claude Code 2.1.332+): a skill's or a command's inline shell command, whatever its
    `tool_name`, gets the Bash checks that read only the command and `cwd`; the worktree, archive and claim steps act on
    the session's own work and do not run."""
    cmd, cwd = fail_closed("guard input", skill_input, inp)
    text = fail_closed("guard_secrets_bash", command_text, cmd)
    fail_closed("guard_secrets_bash", guard_secrets_bash, text, cwd, cmd)
    guard_override_bash(cmd)
    guard_models_bash(text, cmd)
    guard_merge(text, cwd, cmd)
    guard_history(text, cmd)


def cmd_guard(inp):
    global EVENT
    EVENT = "PreToolUse"
    if isinstance(inp, dict) and inp.get("hook_event_name") == "PreSkillShellCommand":
        EVENT = "PreSkillShellCommand"
        return guard_skill_shell(inp)
    tool = inp.get("tool_name") if isinstance(inp, dict) else None
    if tool in SECRET_TOOLS or not isinstance(inp, dict):
        tool, ti, sid, cwd = fail_closed("guard input", guard_input, inp)
    else:
        tool, ti, sid, cwd = guard_input(inp)
    if tool in WRITE_TOOLS:
        path = fail_closed("guard_env_write", text_field, ti, "file_path", "notebook_path")
        if not path:
            return
        path = fail_closed("guard_env_write", lambda p: os.path.join(cwd, os.path.expanduser(p)), path)
        fail_closed("guard_env_write", guard_env_write, tool, path, cwd)
        guard_override_write(tool, ti, path)
        guard_scope(sid, cwd, path)
        guard_claim(sid, path, tool, ti)
    elif tool in ("Read", "Grep"):
        fail_closed("guard_env_read", text_field, ti, "file_path")
        fail_closed("guard_env_read", guard_env_read, ti, cwd)
    elif tool in ("Bash", "Monitor"):
        cmd = fail_closed("guard_secrets_bash", text_field, ti, "command")
        text = fail_closed("guard_secrets_bash", command_text, cmd)
        fail_closed("guard_secrets_bash", guard_secrets_bash, text, cwd, cmd)
        guard_override_bash(cmd)
        guard_models_bash(text, cmd)
        guard_worktree(cmd, cwd)
        guard_merge(text, cwd, cmd)
        guard_history(text, cmd)
        guard_archive(sid, text, cwd, inp)
        if tool == "Bash":  # a watch may outlive another session's CLAIM write: it creates no CLAIM of this session
            note_claim_cmd(inp, cmd)
    elif tool == "Agent":
        guard_models_agent(ti, bool(inp.get("agent_id")), cwd)
    elif tool == "AskUserQuestion":
        guard_question(ti, cwd)
    elif tool == "SubagentHandback":
        problems = status_problems(ti.get("message") or "", cwd)
        if problems:
            deny("Status not accepted by the hook, mismatches:\n- " + "\n- ".join(problems) +
                 "\nIf they cannot be fixed, hand in `STATUS: not_ready` with the reason in `NOTES`.")


# ---------- stop: Stop ----------

# The source of the transcript reader; its copy in sdd_eval.py is written by scripts/sync_blocks.py.
# transcript-events:begin
# the tags the host puts before the free text (summary, result) of a background task's notice
NOTICE_HEAD = re.compile(r"(?:\s*<(task-id|tool-use-id|output-file|status)>[^<]*</\1>)*")


def host_notice(d):
    """(tool_use_id, status) of a background task's notice that the host wrote, else None. Who wrote the line is read
    from its fields: a file, a typed message or an agent's text may quote a notice."""
    origin, att, text = d.get("origin"), d.get("attachment"), None
    if d.get("type") == "user" and isinstance(origin, dict) and origin.get("kind") == "task-notification":
        text = d["message"].get("content") if isinstance(d.get("message"), dict) else None
    elif (d.get("type") == "attachment" and isinstance(att, dict) and att.get("type") == "queued_command"
          and att.get("commandMode") == "task-notification"):
        text = att.get("prompt")
    if not isinstance(text, str):
        return None
    head = NOTICE_HEAD.match(text.partition("<task-notification>")[2]).group()
    ids, statuses = (re.findall("<%s>([^<]*)<" % tag, head) for tag in ("tool-use-id", "status"))
    return (ids[0].strip(), statuses[0].strip()) if len(ids) == len(statuses) == 1 else None


def transcript_events(f, results=False):
    """Edits and tool calls of a transcript in order: ("edit", path) for a tool or Bash edit, ("tool", name, input,
    tool_use_id); with results also ("result", tool_use_id, outcome) for each tool result of a user line, the outcome
    "error", "launched" (only a background launch) or "completed", and for each host_notice, the outcome its status."""
    for raw in f:
        if b'"tool_use"' not in raw and b"bashEditDiff" not in raw and not (
                results and (b'"tool_result"' in raw or b"<task-notification>" in raw)):
            continue
        try:
            d = json.loads(raw)
        except Exception:
            continue
        if not isinstance(d, dict):
            continue
        r, m = d.get("toolUseResult"), d.get("message")
        content = m.get("content") if isinstance(m, dict) else None
        content = content if isinstance(content, list) else []
        if isinstance(r, dict) and isinstance(r.get("bashEditDiff"), dict):
            for fp in r["bashEditDiff"].get("changedFiles") or []:
                yield "edit", fp
        notice = host_notice(d) if results else None
        if notice:
            yield ("result",) + notice
        if results and d.get("type") == "user":
            launched = isinstance(r, dict) and (r.get("isAsync") is True or r.get("status") == "async_launched")
            for p in content:
                if isinstance(p, dict) and p.get("type") == "tool_result" and isinstance(p.get("tool_use_id"), str):
                    yield "result", p["tool_use_id"], ("error" if p.get("is_error") not in (None, False) else
                                                       "launched" if launched else "completed")
        if d.get("type") != "assistant":
            continue
        for p in content:
            if not isinstance(p, dict) or p.get("type") != "tool_use":
                continue
            name, ti = p.get("name", ""), p.get("input") or {}
            if name in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
                fp = ti.get("file_path") or ti.get("notebook_path")
                if fp:
                    yield "edit", fp
            else:
                yield "tool", name, ti, p.get("id")
# transcript-events:end


def browser_signs():
    """{"tools", "skills", "bash"}: the built-in browser signs plus the lists of non-empty strings of the policy's
    `browser` key. A missing key or part adds nothing; a broken one, or a file that cannot be read or parsed, adds
    nothing and writes one errors.log line naming it, so the rest of `stop` still runs."""
    signs = {"tools": BROWSER_TOOLS, "skills": BROWSER_SKILLS, "bash": BROWSER_BASH}
    try:
        doc = policy()
        if not isinstance(doc, dict):
            raise ValueError("not a JSON object")
    except Exception as e:
        log_error("stop model-policy.json", e)
        return signs
    key = doc.get("browser", {})
    if not isinstance(key, dict):
        log_error("stop browser", ValueError("not an object"))
        return signs
    for part in signs:
        extra = key.get(part, [])
        if isinstance(extra, list) and all(isinstance(x, str) and x for x in extra):
            signs[part] = signs[part] + tuple(extra)
        else:
            log_error("stop browser.%s" % part, ValueError("not a list of non-empty strings"))
    return signs


def scan_transcript(path, signs):
    edited, browser, pushed = set(), False, False
    try:
        f = open(path, "rb")
    except Exception:
        return edited, browser, pushed
    with f:
        for ev in transcript_events(f):
            if ev[0] == "edit":
                edited.add(ev[1])
                continue
            name, ti = ev[1], ev[2]
            if name.startswith(signs["tools"]):
                browser = True
            elif name == "Skill" and str(ti.get("skill", "")).split(":")[-1] in signs["skills"]:
                browser = True
            elif name == "Bash":
                c = ti.get("command") or ""
                browser = browser or any(b in c for b in signs["bash"])
                pushed = pushed or bool(re.search(r"\bgit\b[^;&|\n]*\bpush\b|gh pr create", c))
    return edited, browser, pushed


def tail_entries(path):
    """The transcript entries of the last 3 MB, newest first; an unreadable file or line gives none."""
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 3000000))
            lines = f.read().splitlines()
    except Exception:
        return
    for raw in reversed(lines):
        try:
            d = json.loads(raw)
        except Exception:
            continue
        if isinstance(d, dict):
            yield d


def part_texts(c):
    """Text of a message content: a string, or the string `text` of its text parts."""
    if isinstance(c, str):
        return [c]
    return [p["text"] for p in c if isinstance(p, dict) and p.get("type") == "text" and isinstance(p.get("text"), str)] \
        if isinstance(c, list) else []


def entry_texts(d):
    m = d.get("message")
    return part_texts(m.get("content") if isinstance(m, dict) else None)


def last_text(inp):
    if inp.get("last_assistant_message"):
        return inp["last_assistant_message"]
    for d in tail_entries(inp.get("transcript_path") or ""):
        if d.get("type") == "assistant":
            texts = entry_texts(d)
            if texts:
                return "\n".join(texts)
    return ""


def user_turn(d):
    """(origin kind or None, content) of a user entry or of a message queued while the agent worked, or of a message the
    user typed in Codex (an `event_msg` of type `user_message`, or `item_completed` of a `UserMessage`); else None."""
    if d.get("type") == "user" and not (d.get("isMeta") or d.get("isCompactSummary") or d.get("toolUseResult")):
        origin, m = d.get("origin"), d.get("message")
        return (origin.get("kind") if isinstance(origin, dict) else d.get("turnOrigin"),
                m.get("content") if isinstance(m, dict) else None)
    a = d.get("attachment")
    if d.get("type") == "attachment" and isinstance(a, dict) and a.get("type") == "queued_command":
        origin = a.get("origin")
        return origin.get("kind") if isinstance(origin, dict) else None, a.get("prompt")
    p = d.get("payload")
    if d.get("type") == "event_msg" and isinstance(p, dict):  # a Codex rollout: what the user typed, not the injected items
        if p.get("type") == "user_message":
            return None, p.get("message")
        item = p.get("item")
        if p.get("type") == "item_completed" and isinstance(item, dict) and item.get("type") == "UserMessage":
            return None, item.get("content")
    return None


def last_user_text(path):
    """The last message the user wrote: a user entry that is no tool result, hook feedback (isMeta), compact summary
    or system reminder only, or a message queued while the agent worked, whose origin (`origin.kind`, else
    `turnOrigin`) is human; an older entry with neither is the user unless it starts with a harness marker (`<…>`
    output or notification, `[Request interrupted…]`). A message of images only is the user's, with no text."""
    for d in tail_entries(path):
        turn = user_turn(d)
        if not turn or turn[0] not in (None, "human"):
            continue
        kind, content = turn
        text = re.sub(r"<system-reminder>.*?</system-reminder>", "", "\n".join(part_texts(content)), flags=re.S).strip()
        if text and not (kind is None and text[0] in "<["):
            return text
        if not text and isinstance(content, list) and any(isinstance(p, dict) and p.get("type") == "image" for p in content):
            return ""
    return ""


# translat, in English, the Cyrillic stems angl- and perev(o|e|yo)d-
TRANSLATION = re.compile(r"translat|\bin\s+english\b|\u0430\u043d\u0433\u043b|\u043f\u0435\u0440\u0435\u0432[\u043e\u0435\u0451]\u0434", re.I)


CYRILLIC = "[\u0430-\u044f\u0451\u0410-\u042f\u0401]"
REPLY_LANGS = {"ru": ("Russian", CYRILLIC, 0.3), "en": ("English", "[A-Za-z]", 0.7)}


def wrong_language(text, lang):
    """Language name when the reply is not in lang (ru, en), else None; other values (off): no check."""
    if lang not in REPLY_LANGS:
        return None
    name, letters, share = REPLY_LANGS[lang]
    t = re.sub(r"```.*?```|^:::writing.*?^:::[ \t]*$|^[ \t]*>[^\n]*$|`[^`]*`|https?://\S+|(?:~|\.{0,2})?/[\w./-]+", " ", text,
               flags=re.S | re.M)
    cyr, lat = len(re.findall(CYRILLIC, t)), len(re.findall(r"[A-Za-z]", t))
    own = len(re.findall(letters, t))
    return name if cyr + lat >= 80 and own / float(cyr + lat) < share else None


def dirty_paths(root):
    out = sh(["git", "status", "--porcelain", "-z"], cwd=root)
    paths, items, i = set(), out.split("\0"), 0
    while i < len(items):
        e = items[i]
        if len(e) > 3:
            paths.add(nfc(os.path.realpath(os.path.join(root, e[3:]))))
            if e[0] in "RC":
                i += 1
        i += 1
    return paths


INTEGRATION_RUN = "solo-sdd check --point checks --changed"


def integration_reasons(by_root):
    """A reason per repository (by_root: {git root: files of it the session edited}) with a solo-sdd/ tree where an
    enabled integration of the point checks has an `applies` matching an edited file that `check --changed` sees (one
    changed_files lists) and no record of the point checks exists for the current tree. Each repository is read under
    its own guard: a broken description is logged and gives no reason, a broken config or record read is logged and
    the repository gives no reason."""
    out = []
    for root, files in sorted(by_root.items()):
        if process_root(root) != "solo-sdd":
            continue
        try:
            listed = listed_names(parse_settings(read_settings_text(root)).get(LISTED, ""))
            found = {e["name"]: e for e in find_integrations(root, HOME) if e["name"] and not e["shadowed"]} if listed else {}
            rel = [os.path.relpath(p, root).replace(os.sep, "/") for p in sorted(files)]
            hits = []
            for name in listed:
                e = found.get(name)
                if e and e["error"]:
                    log_error("stop integration %s" % name, ValueError(e["error"]))
                elif e and "checks" in e["fields"]["points"] and any(
                        fnmatch.fnmatchcase(p, g) for p in rel for g in (e["fields"]["applies"] or ["*"])):
                    hits.append(name)
            if hits:  # only edits `check --changed` sees: committed on the base, ignored or reverted ones are not
                rel = sorted(set(rel) & {nfc(p) for p in changed_files(root)})
                hits = [n for n in hits if any(fnmatch.fnmatchcase(p, g) for p in rel
                                               for g in (found[n]["fields"]["applies"] or ["*"]))]
            if not hits:
                continue
            points = read_json(os.path.join(repo_dir(root, HOME), tree_hash(root) + ".json")).get("points")
            if not (isinstance(points, dict) and isinstance(points.get("checks"), dict)):
                out.append("%s: the integrations %s apply to this session's edits and no run is recorded for the "
                           "current tree. Run `%s` (in a change: `--change <id>`) or say why not." %
                           (root, ", ".join(hits), INTEGRATION_RUN))
        except Exception as e:
            log_error("stop integrations", e)
    return out


def ui_file(path):
    """The edited file counts as interface by ui.extensions of its repository, and its ui-check gate is on."""
    s = gate_settings(git_root(path))
    exts = tuple(e.strip() for e in s["ui.extensions"][0].split(",") if e.strip())
    return path.endswith(exts) and s["hooks.stop.ui-check"][0] == "on"


def cmd_stop(inp):
    if inp.get("stop_hook_active"):
        return
    if any(isinstance(t, dict) and t.get("status") == "running" and t.get("type") not in ("shell", "monitor")
           for t in inp.get("background_tasks") or []):
        return  # background agents are running: the dispatcher waits; a dev server or a watch alone does not count
    sid, cwd = inp.get("session_id", ""), os.path.realpath(inp.get("cwd") or os.getcwd())
    tp = inp.get("transcript_path") or ""
    signs = browser_signs()
    edited, browser, pushed = scan_transcript(tp, signs)
    # a browser check counts for the session's subagents too; edits and push are taken only from the main transcript
    for sub in glob.glob(glob.escape(re.sub(r"\.jsonl$", "", tp)) + "/subagents/agent-*.jsonl") if tp else []:
        browser = browser or scan_transcript(sub, signs)[1]
    edited = {nfc(os.path.realpath(os.path.join(cwd, p))) for p in edited}
    edited = {p for p in edited if "/scratchpad/" not in p}
    reasons = []

    by_root = {}
    for p in edited:
        r = git_root(p)
        if r:
            by_root.setdefault(r, set()).add(p)
    for root, files in sorted(by_root.items()):
        if gate_setting(root, "hooks.stop.uncommitted") == "off":
            continue
        dirty = sorted(files & dirty_paths(root))
        if dirty:
            names = ", ".join(os.path.relpath(p, root) for p in dirty[:5]) + (" …" if len(dirty) > 5 else "")
            reasons.append("%s has uncommitted edits of this session (%d: %s). Commit and push (/ship) "
                           "or say «not ready» and why." % (root, len(dirty), names))

    for cdir in sorted({c[0] for c in map(change_file, edited) if c and c[1] != "archive"}):
        tasks = read_head(os.path.join(cdir, "tasks.md"), 200000)
        if tasks and os.path.isdir(cdir) and re.search(r"^\s*- \[[xX]\]", tasks, re.M) and not re.search(r"^\s*- \[ \]", tasks, re.M) \
                and gate_setting(change_project(cdir), "hooks.stop.unarchived") == "on":
            reasons.append("Change %s: every task is checked but it is not archived. Run verify, sync, archive and remove the CLAIM, "
                           "or say what is missing." % os.path.basename(cdir))

    root = git_root(cwd)
    if pushed and root and gate_setting(root, "hooks.stop.open-pr") == "on" and gate_setting(root, "delivery.merge-by") != "human":
        # a person merges: an open PR is the expected end, whatever the switch says
        pr = sh(["gh", "pr", "view", "--json", "state,url"], cwd=root, timeout=10)
        try:
            pr = json.loads(pr) if pr else {}
        except Exception:
            pr = {}
        if pr.get("state") == "OPEN":
            reasons.append("PR %s is open and not merged. Merge it and update the main branch (/ship) if the merge does not start "
                           "a production deploy. If it does, ask the user." % pr.get("url"))

    ui = sorted(p for p in edited if not re.search(r"\.(test|spec)\.", p) and ui_file(p))
    if ui and not browser:
        reasons.append("The interface changed (%s) but the session had no browser check. Check on desktop and phone "
                       "(/ui-check) or say why the check is impossible." % ", ".join(os.path.basename(p) for p in ui[:4]))

    reasons += integration_reasons(by_root)

    text = last_text(inp)
    lang = wrong_language(text, reply_language(root or cwd))
    if lang and TRANSLATION.search(last_user_text(tp)):
        lang = None
    if lang:
        reasons.append("The final reply is not in %s. Rewrite it in %s." % (lang, lang))

    if not reasons:
        return
    key = hashlib.sha1(("\n".join(reasons) + (text if reasons[-1].startswith("The final reply") else "")).encode()).hexdigest()
    p = state_path(sid, "stop")
    if (read_head(p, 100) or "").strip() == key:
        return
    with open(p, "w") as f:
        f.write(key)
    emit({"decision": "block", "reason": "Readiness gate (Stop hook):\n- " + "\n- ".join(reasons) +
          "\nIf an item is deliberately not done, say so in the reply in one line. With the same set of items the hook does not fire again."})


# ---------- beat / end / status ----------

def cmd_beat(inp):
    sid, ev = inp.get("session_id", ""), inp.get("hook_event_name", "")
    st = load_state(sid)
    now = time.time()
    st["cwd"] = inp.get("cwd") or st.get("cwd")
    if ev == "PreToolUse":
        ti, tool = inp.get("tool_input") or {}, inp.get("tool_name", "")
        detail = ti.get("description") or ti.get("command") or ti.get("file_path") or ti.get("skill") or ti.get("prompt") or ""
        if ti.get("file_path"):
            detail = os.path.basename(ti["file_path"])
        st.update(phase="run", tool=tool, detail=re.sub(r"\s+", " ", str(detail))[:60], since=now)
    elif ev == "PostToolUse":
        st.update(phase="done", since=now)
    elif ev == "SubagentStart" and inp.get("agent_id"):
        st.setdefault("subagents", {})[inp["agent_id"]] = inp.get("agent_type", "")
    elif ev == "SubagentStop":
        st.setdefault("subagents", {}).pop(inp.get("agent_id", ""), None)
    elif ev == "UserPromptSubmit":
        st.update(phase="think", since=now)
    elif ev == "Stop":
        st.update(phase="idle", since=now)
    save_state(sid, st)


ERROR_LINES = 1000


def cmd_end(inp):
    sid = inp.get("session_id", "")
    # the trim first: a failure of the cleanup below must not keep the log growing
    log = os.path.join(STATE, "errors.log")
    if os.path.exists(log):
        with open(log, "rb") as f:
            lines = f.readlines()
        if len(lines) > ERROR_LINES:
            # ponytail: a line another hook appends between the read and the write is lost; a lock if that is ever seen
            with open(log, "wb") as f:
                f.writelines(lines[-ERROR_LINES:])
    st = load_state(sid)
    for claim in st.get("claims", []) + [l for l in claim_log(sid) if l.startswith("/")]:
        body = read_head(claim, 300) or ""
        if sid and sid in body:
            os.remove(claim)
    for p in (state_path(sid), state_path(sid, "claims"), state_path(sid, "cmds"), state_path(sid, "scope"), state_path(sid, "stop")):
        if os.path.exists(p):
            os.remove(p)
    for n in os.listdir(STATE):
        p = os.path.join(STATE, n)
        if n.endswith((".json", ".claims", ".cmds", ".scope", ".stop")) and time.time() - os.path.getmtime(p) > 7 * 86400:
            os.remove(p)


def fmt_age(sec):
    sec = int(sec)
    return "%ds" % sec if sec < 60 else "%dm%02ds" % (sec // 60, sec % 60) if sec < 3600 else "%dh%02dm" % (sec // 3600, sec % 3600 // 60)


def cmd_status(inp):
    st = load_state(inp.get("session_id", ""))
    model = (inp.get("model") or {}).get("display_name", "")
    folder = os.path.basename((inp.get("workspace") or {}).get("current_dir") or inp.get("cwd") or "")
    age = fmt_age(time.time() - st.get("since", time.time()))
    phase = st.get("phase")
    if phase == "run":
        now = "▶ %s: %s · %s" % (st.get("tool"), st.get("detail"), age)
    elif phase == "done":
        now = "✓ last action %s ago: %s" % (age, st.get("tool"))
    elif phase == "think":
        now = "… thinking %s" % age
    elif phase == "idle":
        now = "⏸ waiting for you %s" % age
    else:
        now = ""
    subs = len(st.get("subagents") or {})
    print(" · ".join(x for x in (model, folder, now, ("subagents: %d" % subs) if subs else "") if x))


def main():
    global EVENT
    EVENT = "PreToolUse"  # stdin that cannot be read names no event
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        inp = fail_closed("guard input", json.load, sys.stdin) if cmd == "guard" else json.load(sys.stdin)
        {"context": cmd_context, "subagent-context": cmd_subagent_context, "guard": cmd_guard, "stop": cmd_stop, "beat": cmd_beat,
         "end": cmd_end, "status": cmd_status, "claims": cmd_claims}[cmd](inp)
    except SystemExit:
        raise
    except Exception as e:
        log_error(cmd, e)
    return 0


if __name__ == "__main__":
    sys.exit(main())
