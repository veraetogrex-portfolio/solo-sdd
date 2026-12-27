"""Project settings: `solo-sdd/config` and the `solo-sdd config list|get|set|unset` command.

The block between the settings markers is copied into the scripts of global/ that hold its markers
(they are laid out as separate files and run on /usr/bin/python3 3.9) by python3 scripts/sync_blocks.py: edit it here.
"""
import errno
import json
import os
import re
import subprocess
import sys

from solo_sdd import keywords, process_format as pf, providers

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
# The block above is copied into files that cannot import the package: the agents default is the detected ones here.
REGISTRY["agents"] = REGISTRY["agents"][:2] + (", ".join(providers.detected()), None)

GROUPS = ("process", "delivery", "dispatch", "agents", "hooks", "ui", "git", "integrations", "checklists")
# key or pattern -> (group, what it changes); kept out of the block above: the scripts do not show them
ABOUT = {
    "mode": ("process", "Solo or team project; a team project takes the team default of every key that has one."),
    "delivery.mode": ("delivery", "How finished work reaches the base branch: a local merge or a pull request."),
    "delivery.merge": ("delivery", "How a pull request is merged into the base branch; a local merge follows delivery.local-merge."),
    "delivery.local-merge": ("delivery", "How sdd-dispatch.py land-local merges a change branch in local delivery: a merge commit, one squashed commit, or a rebase."),
    "delivery.merge-by": ("delivery", "Who merges into the base branch: the agent, or a person while the agent waits."),
    "delivery.base": ("delivery", "The branch worktrees start from and merges go into; empty means the remote's default branch."),
    "delivery.promote": ("delivery", "The branches after the base in order, each promoted from the one before by a pull request."),
    "delivery.pr-title": ("delivery", "The rule ship and the dispatcher follow for a pull request title."),
    "delivery.deploy": ("delivery", "What a push or a merge deploys and where, so an agent stops before it and asks."),
    "delivery.owner-only": ("delivery", "Paths a merge waits for the owner on, as globs, besides the CI workflows and the settings file."),
    "delivery.ci-timeout": ("delivery", "The most seconds sdd-pr.py wait and ship give CI before the result infra; a --timeout flag wins."),
    "delivery.ci-stuck": ("delivery", "The seconds a required check may stay missing or not started after the others finished; a --stuck flag wins."),
    "delivery.ci-no-checks": ("delivery", "The seconds a pull request may show no checks at all before the wait ends."),
    "delivery.require-ci": ("delivery", "Whether a pull request needs checks: off merges one without any, as CI: none, while the base branch requires none."),
    "delivery.code-scanning": ("delivery", "What open code scanning alerts do after green checks: gate waits for a fix, warn prints them and merges, off skips them."),
    "delivery.delete-branch": ("delivery", "Whether merge and land delete the branch of a merged pull request, never a line branch."),
    "delivery.draft": ("delivery", "Whether a pull request opens as a draft, marked ready for review right before the merge."),
    "delivery.branch-prefix": ("delivery", "The start of every change branch name: the branch of a change is this prefix and the change id."),
    "delivery.plan-prefix": ("delivery", "The start of the branch spec-plan commits a plan on in pull request delivery, before the first change id."),
    "dispatch.limit": ("dispatch", "The most orchestrators the dispatcher runs at the same time; the Orchestrators item of the AGENTS.md section Working copy is read when the file sets none."),
    "dispatch.shared": ("dispatch", "Paths changes edit often without hindering each other: the dispatch plan sees no conflict on them; a path ending in / shares every file under it."),
    "dispatch.loopback": ("dispatch", "Whether the project's tests need local sockets: on makes a blocked loopback stop the dispatcher before the first launch."),
    "dispatch.check-timeout": ("dispatch", "The most seconds each command of sdd-dispatch.py land-local runs; a valid SDD_DISPATCH_TIMEOUT wins."),
    "worktree.paths": ("dispatch", "Git-ignored files or folders sdd-worktree.py copies into each change worktree besides the process tree and AGENTS.md."),
    "worktree.prepare": ("dispatch", "The command sdd-worktree.py setup runs in a new worktree, such as installing dependencies."),
    "worktree.after-refresh": ("dispatch", "The command sdd-worktree.py refresh runs in the worktree after a transfer without conflicts, such as rebuilding ignored files."),
    "worktree.links": ("dispatch", "Folders linked from the main folder into each worktree: node_modules up to three levels deep, any other at its path from the root."),
    "process.review-rounds": ("process", "The most independent acceptance rounds of one change, plus one extra round for findings on the last fix, before it counts as not done."),
    "process.light-path": ("process", "Whether a small code edit outside every spec may skip the change cycle."),
    "process.light-path.max-files": ("process", "The most files a light path edit may change."),
    "process.max-tasks": ("process", "The most tasks one change may hold; solo-sdd validate refuses more and spec-plan splits a larger unit."),
    "process.bugfix-max-tasks": ("process", "The most tasks of a bug fix change; the smaller of it and process.max-tasks holds."),
    "process.requirement-max-chars": ("process", "The most characters of one requirement text; solo-sdd validate refuses a longer one."),
    "process.audit-every": ("process", "After how many archives spec-next proposes a spec-audit of the main specs."),
    "process.analyze": ("process", "Whether spec-plan and spec-next run the spec-analyze check before code; off skips it and the report says so."),
    "process.analyze-attackers": ("process", "How many Attack: subagents the outside spec-analyze run of spec-plan and spec-next launches before the Judge:; 0 runs one Analyze: subagent."),
    "project.stage": ("process", "The project stage the global rules read: demo or prod; empty decides by the task, and the Mode line of solo-sdd/project.md is read when the file sets none."),
    "artifacts.language": ("process", "The language of the prose spec-plan writes into the change artifacts; headings, keywords, keys and paths stay English."),
    "lessons.write": ("process", "Whether a lesson is written into the Lessons section of AGENTS.md; off gives it in the report as Lesson (not written)."),
    "lessons.max-lines": ("process", "The most lines the Lessons section of AGENTS.md holds before overlapping lines are merged into one line naming their shared cause."),
    "commit.light-prefix": ("process", "The text a light path commit subject starts with; work-status, report and spec-plan count such commits by it as plain text."),
    "reply.language": ("agents", "The language the stop hook expects in the agent's final reply; off checks none."),
    "agents": ("agents", "The agents this project is worked on with; doctor warns about one the installation lacks."),
    "rules.scope": ("agents", "Where the agents get the rules: a block in this project's AGENTS.md, or only the global rules."),
    "agents.orchestrator-model": ("agents", "The model the dispatcher launches each orchestrator on; the guard hook refuses one outside the machine main list."),
    "agents.review-model": ("agents", "The model of the independent reviewer; empty runs it on the session's main model, the guard hook refuses one outside the machine main list."),
    "agents.lookup-model": ("agents", "The model of the search subagents; the guard hook refuses one outside the machine cheap list."),
    "agents.attack-model": ("agents", "The model of the attacker subagents of an outside check; the guard hook refuses one outside the machine cheap list."),
    "agents.test-model": ("agents", "The model of paid product calls in tests, acceptance and experiments, within the machine test allowlist."),
    "agents.dispatcher-effort": ("agents", "The effort the dispatcher session is started with."),
    "agents.executor": ("agents", "Who writes the change code: the lead agent itself, or Codex executors as if the owner named codex-orchestration."),
    "git.ignore": ("git", "What the project keeps out of git: solo-sdd ignore --write puts these .gitignore lines into its block; an item starting with ! keeps a path in."),
    "hooks.stop.uncommitted": ("hooks", "Whether the stop hook returns the agent for uncommitted edits of the session in this repository."),
    "hooks.stop.unarchived": ("hooks", "Whether the stop hook returns the agent for a change of this repository with every task checked and no archive."),
    "hooks.stop.open-pr": ("hooks", "Whether the stop hook returns the agent for an open pull request; delivery.merge-by human keeps it off whatever this says."),
    "hooks.stop.ui-check": ("hooks", "Whether the stop hook returns the agent for an interface edit in this repository without a browser check."),
    "hooks.auto-claim": ("hooks", "Whether the first checked task in tasks.md creates the change's CLAIM; another agent's CLAIM and a WAITING are refused either way."),
    "ui.extensions": ("ui", "The file extensions the stop hook and project-init count as interface files."),
    "ui.widths": ("ui", "The screen widths in pixels ui-check takes screenshots at and spec-plan names in an interface Live Scenario."),
    "integrations": ("integrations", "The integrations enabled in this project, by folder name."),
    "integrations.off": ("integrations", "The bundled integrations switched off in this project, by folder name."),
    "checklist.<name>.paths": ("checklists", "The files a person checks by this list before merging, as globs."),
    "checklist.<name>.file": ("checklists", "The markdown file of the list's items, from the repository root."),
}
KIND_TEXT = {"lang": "a language code of 2 or 3 lowercase letters", "model": "one model name of ASCII letters, digits, ., -, _, [ and ]", "text": "one line, at most %d characters" % TEXT_MAX, "names": "lowercase letters, digits and -, separated by commas",
             "paths": "relative paths, separated by commas", "path": "a relative path",
             "choice": "a branch name", "list": "branch names, separated by commas",
             "exts": "file extensions (. and ASCII letters or digits), separated by commas",
             "ints": "whole numbers from 1, separated by commas"}


def pattern_of(key, registry=REGISTRY):
    """The registry key or the pattern a key is described under; None when the key is unknown."""
    if key in registry or key in PATTERNS:
        return key
    for pattern in PATTERNS:
        head, tail = pattern.split("<name>")
        if key.startswith(head) and key.endswith(tail) and good_name(key[len(head):len(key) - len(tail)]):
            return pattern
    return None


def describe(key, values, registry=REGISTRY):
    """{field: value} of a key, a pattern or a pattern key: values is the `effective` dict; a pattern has no value."""
    name = pattern_of(key, registry)
    kind, allowed, default, team = registry.get(name) or PATTERNS[name]
    group, about = ABOUT.get(name, ("", ""))  # a key of a registry passed to run, described nowhere
    row = {"key": key, "group": group, "about": about,
           "type": "%s: %s" % (kind, ", ".join(allowed) if allowed else KIND_TEXT[kind] if kind != "int" else
                               "a whole number from %d" % INT_MIN.get(name, 1)),
           "allowed": list(allowed) if allowed else None, "default": default, "team_default": team}
    if key not in PATTERNS:
        row["value"], row["source"] = values.get(key, ("", "default"))
    return row


def describe_text(row):
    lines = [row["key"], "  group: " + row["group"], "  about: " + row["about"], "  type: " + row["type"],
             "  default: " + (row["default"] or "(none)"), "  team default: " + (row["team_default"] or "(same)")]
    if "value" in row:
        lines.append("  value: %s (%s)" % (row["value"] or "(none)", row["source"]))
    return "\n".join(lines)


def set_text(text, key, value):
    """The text with the line of key replaced by `key: value` (appended when missing); value None removes it.
    Every other line keeps its bytes and place. The text must parse: a key has at most one line. SettingsError for a
    value one line of the file cannot hold: every line of the file is built here."""
    why = unheld(value or "")
    if why:
        raise SettingsError("%s: %s: '%s'" % (refused(key), why, refused(value)))
    lines = text.splitlines(True)
    for i, ln in enumerate(lines):
        s = ln.strip()
        if s and not s.startswith("#") and s.partition(":")[0].strip() == key:
            if value is None:
                del lines[i]
            else:
                lines[i] = "%s: %s%s" % (key, value, ln[len(ln.rstrip("\r\n")):])
            return "".join(lines)
    if value is None:
        return text
    end = "\r\n" if "\r\n" in text else "\n"
    return text + ("" if not text or text.endswith(("\n", "\r")) else end) + "%s: %s%s" % (key, value, end)


def _below(path, top):
    """The names from the folder top down to path, or None when path is not under it. Folders are compared by identity,
    so another spelling of one (its case, a link above it) is the same folder; a missing part is compared by its parents."""
    names = []
    while True:
        try:
            if os.path.samefile(path, top):
                return names
        except OSError:
            pass
        parent, name = os.path.split(path)
        if parent == path:
            return None
        names.insert(0, name)
        path = parent


def _cut_off(path, last):
    """Whether the target of the link path, which cannot be followed, lacks more than its last part: the system walks
    each part, realpath drops a missing one before `..` as text. last: path is the written file, so a target ending in
    a slash, a folder, is no place for it."""
    while os.path.islink(path):
        path = os.path.join(os.path.dirname(path), os.readlink(path))
        if not last:
            path = path.rstrip("/")
        if not os.path.isdir(os.path.dirname(path)):
            return True
    return os.path.lexists(path)


def link_out(folder, rel):
    """Why the file or folder rel of the project at folder is not written, or None: a link on the way to it that leads
    out of the project's git top level (outside git, out of folder), into a .git folder, in a loop, or through a
    missing folder. Links above folder do not count."""
    parts = rel.replace(os.sep, "/").split("/")
    for i in range(1, len(parts) + 1):
        path, name = os.path.join(folder, *parts[:i]), "/".join(parts[:i])
        if not os.path.islink(path):
            continue
        real, dangling = os.path.realpath(path), False
        try:
            os.stat(path)
        except OSError as e:
            dangling = e.errno in (errno.ENOENT, errno.ENOTDIR)
            if e.errno == errno.ELOOP:
                return "%s is a link to %s that leads in a loop: not written" % (name, shown(os.readlink(path)))
        code, out, _ = git(folder, "rev-parse", "--show-toplevel")
        top = out.rstrip("\n")
        if code or not top or _below(os.path.realpath(folder), top) is None:
            top = folder
        below = _below(real, top)
        if below is None or ".git" in (n.lower() for n in below):
            return "%s is a link to %s, %s: not written" % (
                name, shown(real), "outside the project" if below is None else "in the git folder")
        if dangling and _cut_off(path, i == len(parts)):
            return "%s is a link to %s that leads through a missing folder or a file: not written" % (
                name, shown(os.readlink(path)))
    return None


def folder_refusal(folder, rel):
    """Why the folder rel of the project at folder cannot hold a new file, or None: the link_out reason of a file in
    it, or rel is there, itself or through a link, as something else than a folder."""
    path = os.path.join(folder, rel)
    if os.path.isdir(path):
        return None
    return link_out(folder, rel + "/x") or ("%s is not a folder: not written" % rel if os.path.exists(path) else None)


def write_file(folder, rel, text):
    """The one writer of a project file: replaces it whole through a new file next to it, or raises SettingsError
    (link_out refuses it) or OSError and leaves the old bytes. A link inside the project is written through."""
    from solo_sdd import layout  # layout imports this module through integrations
    why = link_out(folder, rel)
    if why:
        raise SettingsError(why)
    layout.write_raw(os.path.join(folder, rel), text)


def link_refusal(root, rel=SETTINGS_FILE,
                 text="%s is a symlink to %s: not written, put the file itself in its place"):
    """Why the file or folder rel at root is refused, or None: a symlink, wherever it leads, or link_out for the folders
    above it. solo-sdd/config is written, and `import openspec` reads, through no link."""
    path = os.path.join(root, rel)
    if not os.path.islink(path):
        return link_out(root, rel)
    return text % (rel, os.readlink(path))


def read_error(root, e):
    """The message of a failed read before a write of solo-sdd/config at root: its link when it cannot be followed, else e."""
    return isinstance(e, OSError) and link_refusal(root) or str(e)


def write_settings(root, text):
    """The one writer of solo-sdd/config: replaces it whole or leaves the old bytes; SettingsError with the reason."""
    why = link_refusal(root)
    if why:
        raise SettingsError(why)
    try:
        write_file(root, SETTINGS_FILE, text)
    except OSError as e:
        raise SettingsError("cannot write %s: %s" % (SETTINGS_FILE, e.strerror or e))


def json_shown(text):
    """JSON text with every such character but the line ends as its JSON escape: it parses to the same value."""
    return "".join(c if c.isprintable() or c == "\n" else json.dumps(c)[1:-1] for c in text)


def say(*lines, file=None):
    """The print of the `config` command: each argument is one output line, a line break inside it is escaped too."""
    for line in lines:
        print(shown(str(line)), file=file)


IGNORE_HINT = "run: solo-sdd ignore --write"


def tree_refusal(root, value):
    """Why a git.ignore value would hide a file or folder of the project's own solo-sdd/ tree (the archive aside) or
    its AGENTS.md or CLAUDE.md, or None: the names a capability, a change or an integration has on disk."""
    paths = ["AGENTS.md", "CLAUDE.md"]
    top, failed = os.path.join(root, "solo-sdd"), []
    for d, dirs, files in os.walk(top, onerror=failed.append):
        rel = os.path.relpath(d, root).replace(os.sep, "/")
        if rel == "solo-sdd/changes":
            dirs[:] = [x for x in dirs if x.lower() != "archive"]
        paths += [rel + "/" + x + "/" for x in dirs] + [rel + "/" + x for x in files]
    if failed and os.path.isdir(top):  # a folder it cannot list would hide its names: no answer, not an empty one
        return "%s: cannot list %s to check it: %s" % (IGNORE_KEY, failed[0].filename, failed[0].strerror)
    for item in [i.strip() for i in value.split(",") if i.strip()]:
        hides = ignore_hides(item, paths)
        if hides:
            return ignore_refusal(IGNORE_KEY, item, hides)
    return None
BRANCH_KEYS = ("delivery.branch-prefix", "delivery.plan-prefix")


def git(root, *args):
    """git in root -> (code, stdout, stderr); a git that cannot run is code 127 with the reason."""
    try:
        r = subprocess.run(["git", "-C", root] + list(args), capture_output=True, text=True, stdin=subprocess.DEVNULL,
                           timeout=30, env=dict(os.environ, LC_ALL="C"))  # git's own words: "not a git repository"
    except (OSError, subprocess.SubprocessError) as e:
        return 127, "", str(e)
    return r.returncode, r.stdout, r.stderr.strip()


def prefix_refusal(root, old, new):
    """Why the branch prefixes of new cannot replace those of old ({key: (value, source)} both), or None: equal branch
    and plan prefixes, a prefix git takes no branch name under, a local branch of an open change under the old branch
    prefix. Outside a git repository the branches pass; a listing that fails refuses."""
    was, now = [old.get(k, ("",))[0] for k in BRANCH_KEYS], [new.get(k, ("",))[0] for k in BRANCH_KEYS]
    if was == now:
        return None
    if now[0] == now[1]:
        return "delivery.branch-prefix and delivery.plan-prefix would both be %s: a plan branch would read as a change branch" % refused(now[0])
    for key, a, b in zip(BRANCH_KEYS, was, now):
        code, _, err = git(root, "check-ref-format", "--branch", b + "a") if a != b else (0, "", "")
        if code == 127:
            return "%s: cannot run git to check the name: %s" % (key, err)
        if code:
            return "%s: %s is no valid branch name, so %s cannot start one (%s)" % (key, refused(b + "a"), refused(b), refused(err))
    if was[0] == now[0]:
        return None
    code, out, err = git(root, "for-each-ref", "--format=%(refname)", "refs/heads/")
    if code:
        return None if "not a git repository" in err else "delivery.branch-prefix: cannot list the branches: " + err
    base = os.path.join(root, os.path.dirname(SETTINGS_FILE), "changes")
    opened = {d for d in (os.listdir(base) if os.path.isdir(base) else ()) if d != "archive"}
    names = [r[len("refs/heads/"):] for r in out.split()]
    left = [n for n in names if n.startswith(was[0]) and n[len(was[0]):] in opened]
    if left:
        return ("delivery.branch-prefix stays %s: open changes still have branches under it: %s; merge or delete them"
                " first, the dispatcher would no longer see them" % (was[0], ", ".join(left)))
    return None


def project_refusal(root, old, new, ignore=None):
    """Why the project at root cannot take the settings new in place of old (`effective` answers), or None; ignore: the
    git.ignore value a person names, if any. The one check `config set` and `unset`, the settings screen and `init`
    pass before a write."""
    try:
        return prefix_refusal(root, old, new) or (tree_refusal(root, ignore) if ignore else None)
    except OSError as e:
        return "cannot list %s to check the settings: %s" % (e.filename, e.strerror)


def unknown_key(key, registry=REGISTRY):
    return None if entry(key, registry) else "unknown key %s; known: %s" % (refused(key), ", ".join(list(registry) + list(PATTERNS)))


def run(args, cwd=".", registry=REGISTRY):
    """`config list [--json] | describe [<key>] | get <key> | set <key> <value> | unset <key>`; the exit code, or None
    on bad arguments."""
    if not args or (args[0], len(args)) not in (("list", 1), ("describe", 1), ("describe", 2), ("get", 2), ("set", 3),
                                                ("unset", 2)) and args != ["list", "--json"]:
        return None
    tree = pf.find_tree(cwd)
    if tree is None:
        say("no solo-sdd/ tree")
        return 1
    root = str(tree.parent)
    try:
        text = read_settings_text(root)
        agents = agents_delivery(root, registry)
        values = effective(parse_settings(text, registry), registry, agents)
    except (OSError, ValueError) as e:
        say(read_error(root, e) if args[0] in ("set", "unset") else e)
        return 1
    for line in project_lines(root, registry)[1]:
        say("%s: %s" % (PROJECT_FILE, line), file=sys.stderr)
    for line in working_items(agents_text(root), registry)[1]:
        say(line, file=sys.stderr)
    hint = keywords.old_line(os.path.join(root, "AGENTS.md"))
    if hint:
        say(hint, file=sys.stderr)
    if args == ["list"]:
        for key, (value, source) in values.items():
            say("%s %s %s" % (key, value, source))
        return 0
    if args == ["list", "--json"]:
        print(json_shown(json.dumps([describe(key, values, registry) for key in values], indent=2, ensure_ascii=False)))
        return 0
    if args == ["describe"]:
        keys = list(registry) + list(PATTERNS) + [k for k in values if k not in registry]
        for key in keys:
            say(*describe_text(describe(key, values, registry)).split("\n"))
        return 0
    bad = None if args[0] == "describe" and args[1] in PATTERNS else unknown_key(args[1], registry)
    if bad:
        say(bad)
        return 1
    if args[0] == "describe":
        say(*describe_text(describe(args[1], values, registry)).split("\n"))
        return 0
    if args[0] == "get":
        value, source = values.get(args[1], ("", "default"))  # a pattern key not set reads as empty
        say(value)
        say("source: " + source, file=sys.stderr)
        return 0
    value = None
    try:
        if args[0] == "set":
            value = check_value(args[1], args[2], registry)
        new = set_text(text, args[1], value)
    except SettingsError as e:
        say(e)
        return 1
    why = project_refusal(root, values, effective(parse_settings(new, registry), registry, agents),
                          value if args[1] == IGNORE_KEY else None)
    if why:
        say(why)
        return 1
    if args[1] == "integrations":  # the rules block of AGENTS.md changes with this list
        from solo_sdd import integrations  # it imports this module
        return integrations.set_list(root, integrations.listed_names(value or ""))
    if new != text:
        try:
            write_settings(root, new)
        except SettingsError as e:
            say(e)
            return 1
    say("%s: %s" % (args[1], value) if value is not None else "%s: removed, in effect %s" % (
        args[1], effective(parse_settings(new, registry), registry, agents).get(args[1], ("",))[0]))
    if args[1] == IGNORE_KEY:
        say(IGNORE_HINT)
    return 0

