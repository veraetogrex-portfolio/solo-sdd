"""solo-sdd doctor: environment checks, one line each: `ok|warn|fail <what>: <detail>`."""
import datetime, json, os, re, shutil, subprocess, sys

from solo_sdd import hooks, init, integration_run, integrations, keywords, layout, process_format, providers, resources, settings, update_check


def _version(text):
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", text or "")
    return tuple(int(x) for x in m.groups()) if m else None


def _call(args):
    try:
        p = subprocess.run(args, capture_output=True, text=True, timeout=30, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError) as e:
        return None, str(e)
    return (p.stdout + p.stderr, None) if p.returncode == 0 else (None, f"code {p.returncode}")


def _python():
    cur = sys.version_info[:3]
    yield ("ok" if cur >= (3, 9) else "fail", "python", ".".join(map(str, cur)) + ("" if cur >= (3, 9) else ", 3.9+ needed"))
    out, err = _call(["/usr/bin/python3", "--version"])
    v = _version(out)
    if v and v >= (3, 9):
        yield "ok", "python-hooks", "/usr/bin/python3 " + ".".join(map(str, v))
    else:
        yield "fail", "python-hooks", f"hooks need /usr/bin/python3 3.9+; {'version ' + '.'.join(map(str, v)) if v else (err or 'not found')}"


def _update(network):
    yield update_check.row(network)


def _layout(state):
    kinds = {}
    foreign = 0
    for kind, _, _, block in layout.copies(state):
        kinds[kind] = kinds.get(kind, 0) + 1
        foreign += kind == "first" and not block
    lost = f"no source {kinds['no source']}: solo-sdd update removes them" if kinds.get("no source") else ""
    tail = lost and "; " + lost
    bad = [k for k in ("missing", "drift", "unreachable") if kinds.get(k)]
    if bad:
        yield "fail", "layout", ", ".join(f"{k} {kinds.get(k, 0)}" for k in ("missing", "drift", "unreachable")) + "; see solo-sdd status" + tail
    elif kinds.get("first") or kinds.get("outdated"):
        yield "warn", "layout", (f"first {kinds.get('first', 0)}, outdated {kinds.get('outdated', 0)}; solo-sdd install"
                                 + (f" (foreign files {foreign}: --replace-foreign)" if foreign else "") + tail)
    elif lost:
        yield "warn", "layout", lost
    else:
        yield "ok", "layout", f"copies {sum(kinds.values())}"


def _hooks(state):
    if state.get("_codex_hooks"):
        if hooks.codex_placed():
            yield "ok", "codex hooks", "in place in %s" % hooks.CODEX
        else:
            yield "fail", "codex hooks", "entries not in place in %s; run solo-sdd install --hooks" % hooks.CODEX
    if not state.get("_hooks"):
        yield "ok", "hooks", "claude hooks not connected" if state.get("_codex_hooks") else "not connected"
        return
    try:
        s, _ = hooks.load(hooks.path())
        placed = s is not None and "hooks" not in (hooks.apply(s)[1] or {})  # the other settings of the step are no hook entries
    except ValueError:
        placed = False
    if placed:
        yield "ok", "hooks", "in place"
    else:
        yield "fail", "hooks", "entries not in place; run solo-sdd install --hooks"


def _skill_shell(state):
    """Doctor skill shell guard: the PreSkillShellCommand entry against the version of the claude on PATH install reads."""
    try:
        s, _ = hooks.load(hooks.path())
    except ValueError:
        s = None
    connected = hooks.skill_connected(s or {})
    name = "skill shell guard"
    if not connected and not state.get("_hooks"):
        yield "ok", name, "off, hooks not connected"
        return
    version, why = hooks.claude_version()
    if version is None:
        yield ("warn", name, "connected, Claude Code version unknown: %s" % why) if connected else ("ok", name, "off, %s" % why)
        return
    v = ".".join(map(str, version))
    if version >= hooks.SKILL_MIN:
        yield ("ok", name, "on, Claude Code %s" % v) if connected else (
            "warn", name, "off on Claude Code %s, which runs it; run solo-sdd install --hooks" % v)
    else:
        yield ("warn", name, "connected on Claude Code %s, which opens a startup dialog for it; run solo-sdd install --hooks, "
               "or remove an entry you wrote from ~/.claude/settings.json" % v) if connected else ("ok", name, "off, Claude Code %s" % v)


def _claude_config_dir(state):
    """Doctor Claude config folder: CLAUDE_CONFIG_DIR moves Claude Code off ~/.claude, where solo-sdd lays its files.
    Reads only the environment and realpath; a `~` or relative value counts as another folder: Claude Code takes it as
    written, in each session's own folder."""
    value = os.environ.get("CLAUDE_CONFIG_DIR", "")
    if not value:
        yield "ok", "claude-config-dir", "~/.claude"
        return
    shown = "".join(c if c.isprintable() else repr(c)[1:-1] for c in value)
    if os.path.isabs(value) and os.path.realpath(value) == os.path.realpath(os.path.expanduser("~/.claude")):
        yield "ok", "claude-config-dir", f"CLAUDE_CONFIG_DIR={shown} is ~/.claude"
        return
    note = ("; ~ is not expanded" if value.startswith("~")
            else "" if os.path.isabs(value) else "; a relative path is read in each session's folder")
    yield ("fail" if state.get("_hooks") else "warn"), "claude-config-dir", (
        f"CLAUDE_CONFIG_DIR={shown}: Claude Code does not load ~/.claude/settings.json, where solo-sdd connects its hooks,"
        " nor, since 2.1.348, ~/.claude/CLAUDE.md, where the global rules go" + note)


def _policy(state):
    """The deployed model policy the guard hook reads; only with hooks connected."""
    if not state.get("_hooks"):
        return
    path = os.path.expanduser("~/.claude/hooks/model-policy.json")
    try:
        with open(path, encoding="utf-8") as f:
            if not isinstance(json.load(f), dict):
                raise ValueError("not a JSON object")
    except (OSError, ValueError) as e:
        yield "fail", "model policy", f"{path}: {e}; the guard hook skips its model checks"
        return
    yield "ok", "model policy", "parsed"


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


def _hook_errors(days=7):
    path = os.path.expanduser("~/.claude/hook-state/errors.log")
    n, last = recent_errors(path, days)
    if n is None:
        yield "warn", "hook errors", f"unreadable, {path}: {last}"
    elif n:
        yield "warn", "hook errors", f"{n} in the last {days} days, last: {last}"
    else:
        yield "ok", "hook errors", "none"


def _guard():
    try:
        s, _ = hooks.load(hooks.path())
    except ValueError:
        s = None
    if s is not None and hooks.guard_connected(s):
        yield "ok", "process guard", "connected"
    else:
        yield "warn", "process guard", "not connected"


def _sandbox():
    try:
        s, _ = hooks.load(hooks.path())
    except ValueError as e:
        yield "warn", "sandbox read", f"unknown, settings unreadable: {e}"
        return
    state, detail = hooks.sandbox_read(s or {})
    yield ("warn" if state == "gap" else "ok"), "sandbox read", detail


def _depth():
    value = os.environ.get(hooks.D) or None
    if value is None:
        try:
            s, _ = hooks.load(hooks.path())
        except ValueError:
            s = None
        value = ((s or {}).get("env") or {}).get(hooks.D)
    try:
        n = int(value)
    except (TypeError, ValueError):
        n = None
    if n is None or n < 2:
        yield "warn", "depth", f"{'not set' if n is None else n}, 2+ needed; run solo-sdd install --hooks"
    else:
        yield "ok", "depth", str(n)


def _source(state):
    src = state.get("_source")
    if not src:
        yield "warn", "source", "no layout yet"
    elif os.path.realpath(src) != os.path.realpath(layout.REPO):
        yield "warn", "source", f"laid out from {src}, run from {layout.REPO}"
    else:
        yield "ok", "source", src


def _gh():
    if shutil.which("gh") is None:
        yield "warn", "gh", "missing; ship and spec-dispatch need it"
    else:
        yield "ok", "gh", "found"


def _agents(folder="."):
    path = os.path.join(folder, "AGENTS.md")
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            found = keywords.migrate_agents(f.read())[1]
    except OSError:
        yield "ok", "agents", "no AGENTS.md here"
        return
    if found:
        yield "warn", "agents", keywords.migrate_hint(path, found)
    else:
        yield "ok", "agents", "English keywords"


CODEX_LIMIT = 32768  # Codex default project_doc_max_bytes


_ESCAPE = r"""\\(?:["\\bfnrt]|u[0-9A-Fa-f]{4}|U[0-9A-Fa-f]{8})"""
_TOKEN = re.compile(  # a string or a comment, whichever starts first
    r'"""(?:[^"\\]|%s|\\[ \t]*\n|"(?!""))*""""{0,2}' % _ESCAPE + r"|'''(?:[^']|'(?!''))*''''{0,2}"
    r'|"(?:[^"\\\n]|%s)*"' % _ESCAPE + r"|'[^'\n]*'|#[^\n]*")
_KEY = r"(?:[A-Za-z0-9_-]+|\0)(?:[ \t]*\.[ \t]*(?:[A-Za-z0-9_-]+|\0))*"  # \0 stands for a string taken out
_TABLE = re.compile(r"\[[ \t]*%s[ \t]*\]|\[\[[ \t]*%s[ \t]*\]\]" % (_KEY, _KEY))
_PAIR = re.compile(r"(%s)[ \t]*=[ \t]*(.*)" % _KEY)
_INT, _DIGITS, _TIME = r"(?:0|[1-9](?:_?[0-9])*)", r"[0-9](?:_?[0-9])*", r"[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]+)?"
_SCALAR = re.compile(
    r"\0|true|false|[+-]?(?:inf|nan)|[+-]?%s(?:\.%s)?(?:[eE][+-]?%s)?" % (_INT, _DIGITS, _DIGITS)
    + r"|0x[0-9A-Fa-f](?:_?[0-9A-Fa-f])*|0o[0-7](?:_?[0-7])*|0b[01](?:_?[01])*"
    + r"|%s|[0-9]{4}-[0-9]{2}-[0-9]{2}(?:[Tt ]%s(?:[Zz]|[+-][0-9]{2}:[0-9]{2})?)?" % (_TIME, _TIME))
_NAMES = re.compile(r"\[[ \t\n]*(?:\0[ \t\n]*(?:,[ \t\n]*\0[ \t\n]*)*(?:,[ \t\n]*)?)?\]")


def _toml_char(code):
    if code > 0x10FFFF or 0xD800 <= code < 0xE000:
        raise ValueError("an escape that is no character")
    return chr(code)


def _toml_name(token):
    """The text of a quoted part of a key or a table name: a string on one line."""
    if token[:3] in ('"""', "'''"):
        raise ValueError("a multi-line string as a name")
    return _toml_string(token)


def _toml_string(token):
    """The text of a TOML string token."""
    n = 3 if token[:3] in ('"""', "'''") else 1
    body = token[n:-n]
    if n == 3 and body.startswith("\n"):
        body = body[1:]
    if token[0] == "'":
        return body
    plain = {"b": "\b", "t": "\t", "n": "\n", "f": "\f", "r": "\r"}
    return re.sub(r"\\(?:u([0-9A-Fa-f]{4})|U([0-9A-Fa-f]{8})|([ \t]*\n[ \t\n]*)|(.))",
                  lambda m: _toml_char(int(m[1] or m[2], 16)) if m[1] or m[2] else "" if m[3] else plain.get(m[4], m[4]), body)


def _toml_depth(line, stack):
    """`stack` of open brackets after `line`; ValueError on a wrong pair, on a line that ends right inside an inline table and
    on text after the value's last bracket."""
    for i, c in enumerate(line):
        if c in "[{":
            stack.append(c)
        elif c in "]}":
            if not stack or stack.pop() != {"]": "[", "}": "{"}[c]:
                raise ValueError("brackets do not match")
            if not stack and line[i + 1:].strip(" \t"):
                raise ValueError("text after a value")
    if stack[-1:] == ["{"]:  # inside an array of the table a line may end
        raise ValueError("an inline table over several lines")


def _toml_keys(text):
    """The two top-level keys from config.toml where tomllib is missing (Python < 3.11). Every line is a blank, a
    comment, a table header or part of a `key = value`; any other raises ValueError, so a broken file is not half read."""
    # ponytail: an error inside closed brackets (`[a b]`), a date out of range and a table that repeats or conflicts pass unnoticed; a whole TOML parser if that matters
    text = text.replace("\r\n", "\n")
    if re.search(r"[\0-\x08\x0b-\x1f\x7f]", text):
        raise ValueError("a control character")
    strings = []

    def take(m):
        if m[0][0] == "#":
            return ""
        strings.append(m[0])
        return "\0"
    flat = _TOKEN.sub(take, text)
    if '"' in flat or "'" in flat:
        raise ValueError("a string does not close")
    rest, out, seen, top = iter(strings), {}, set(), True
    lines = iter(flat.split("\n"))
    for line in lines:
        line = line.strip(" \t")
        if not line:
            continue
        if line[0] == "[":
            if not _TABLE.fullmatch(line):
                raise ValueError("not a table header")
            for _ in range(line.count("\0")):
                _toml_name(next(rest))
            seen, top = set(), False
            continue
        pair = _PAIR.fullmatch(line)
        if not pair:
            raise ValueError("not a key = value")
        key = tuple(_toml_name(next(rest)) if part == "\0" else part for part in re.findall(r"[A-Za-z0-9_-]+|\0", pair[1]))
        if key in seen:
            raise ValueError("a key set twice")
        seen.add(key)
        value, stack = [pair[2]], []
        if pair[2][:1] in ("[", "{"):
            _toml_depth(pair[2], stack)
            while stack:
                line = next(lines, None)
                if line is None:
                    raise ValueError("a bracket does not close")
                value.append(line)
                _toml_depth(line, stack)
        elif not _SCALAR.fullmatch(pair[2]):
            raise ValueError("not a value")
        value = "\n".join(value).strip(" \t")
        held = [_toml_string(next(rest)) for _ in range(value.count("\0"))]
        if top and key == ("project_doc_max_bytes",):
            out[key[0]] = int(value, 0)  # another type raises
        elif top and key == ("project_doc_fallback_filenames",):
            if not _NAMES.fullmatch(value):
                raise ValueError("not a list of strings")
            out[key[0]] = held
    return out


def _codex_config(home):
    """(limit, fallback names, note) from $CODEX_HOME/config.toml; defaults when missing or broken."""
    try:
        with open(os.path.join(home, "config.toml"), encoding="utf-8") as f:
            text = f.read()
    except FileNotFoundError:
        return CODEX_LIMIT, [], None
    except (OSError, ValueError):
        text = None
    data = None
    if text is not None:
        try:
            try:
                import tomllib
            except ImportError:
                data = _toml_keys(text)
            else:
                data = tomllib.loads(text)
        except ValueError:
            pass
    if data is not None:
        limit = data.get("project_doc_max_bytes", CODEX_LIMIT)
        names = data.get("project_doc_fallback_filenames", [])
        if type(limit) is int and limit >= 0 and isinstance(names, list) and all(isinstance(n, str) for n in names):
            # like Codex: a fallback entry that is not a plain file name is ignored
            return limit, [n for n in names if n not in ("", ".", "..") and "/" not in n and "\0" not in n], None
    return CODEX_LIMIT, [], "config.toml unreadable, defaults used"


def _first(folder, names, skip_blank):
    """(path, bytes) of the file Codex takes in a folder, or None. A file blank after trimming is not loaded:
    the global scope then tries the next name (skip_blank), a project folder takes the first existing file only."""
    for name in names:
        path = os.path.join(folder, name)
        if not os.path.isfile(path):
            continue
        try:
            with open(path, "rb") as f:
                data = f.read()
        except OSError:  # Codex loads nothing from a project folder whose file it cannot read
            if skip_blank:
                continue
            return None
        if data.decode("utf-8", "replace").strip():
            return path, len(data)
        if not skip_blank:
            return None
    return None


def _size_row(files, limit, glob=None):
    """Level and detail: project files against the limit, largest first; the global file is outside the budget."""
    tail = f"; global {glob[0]} {glob[1]} outside the budget" if glob else ""
    if limit == 0:
        return "warn", "project_doc_max_bytes = 0: Codex loads no project instructions" + tail
    if not files and not glob:
        return "ok", "no Codex instructions found"
    total = sum(size for _, size in files)
    listed = ", ".join(f"{path} {size}" for path, size in sorted(files, key=lambda f: -f[1])) or "no project instructions"
    if total > limit:  # a file of exactly the remaining budget is loaded whole
        return "fail", f"{total} of {limit} bytes; Codex drops everything after {limit} bytes; {listed}{tail}"
    return ("warn" if total * 5 >= limit * 4 else "ok"), f"{total} of {limit} bytes; {listed}{tail}"


def _rules_size(folder="."):
    """Doctor rules size: the project instructions Codex would load in this folder against project_doc_max_bytes."""
    home = os.environ.get("CODEX_HOME") or os.path.expanduser("~/.codex")
    limit, fallback, note = _codex_config(home)
    here = os.path.realpath(folder)
    chain, cur = [here], here
    while not os.path.exists(os.path.join(cur, ".git")):
        parent = os.path.dirname(cur)
        if parent == cur:  # no git root: Codex checks only the current folder
            chain = [here]
            break
        cur = parent
        chain.insert(0, cur)
    files = [_first(d, ["AGENTS.override.md", "AGENTS.md", *fallback], False) for d in chain]
    glob = _first(home, ("AGENTS.override.md", "AGENTS.md"), True)
    level, detail = _size_row([f for f in files if f], limit, glob)
    yield level, "rules-size", detail + (f"; {note}" if note else "")


def _providers(state, folder="."):
    """One line per chosen agent with its capability gaps; a project naming agents the installation lacks."""
    agents = layout.chosen(state)
    for name in agents:
        level, detail = providers.row(name)
        yield level, "agent " + name, detail
    tree = process_format.find_tree(folder)
    try:
        found = settings.parse_settings(settings.read_settings_text(str(tree.parent))) if tree else {}
    except (OSError, ValueError):
        return  # a broken settings file is named by solo-sdd config
    missing = [n for n in found.get("agents", "").split(", ") if n and n not in agents]
    if missing:
        want = ",".join(n for n in providers.ALL if n in agents or n in missing)
        yield "warn", "project-agents", "solo-sdd/config names %s, not installed; solo-sdd install --agents %s" % (", ".join(missing), want)


def _integrations(folder=".", home=None):
    """Inside a project: a fail row per integration error, then a row per enabled readable integration with its
    source, points, tool and last run (a project one with its command); `none enabled` when nothing is."""
    tree = process_format.find_tree(folder)
    if tree is None:
        return
    root, home = str(tree.parent), home if home is not None else os.path.expanduser("~")
    try:
        found = settings.parse_settings(settings.read_settings_text(root))
    except (OSError, ValueError) as e:
        yield "fail", "integrations", str(e)
        return
    entries = integrations.find_integrations(root, home, integrations.all_sources())
    listed = integrations.enabled_names(entries, found)  # the bundled ones on by default included
    errors = integrations.integration_errors(entries, listed, settings.SETTINGS_FILE)
    if not listed:
        yield "ok", "integrations", "none enabled"
    for name, error in errors:
        yield "fail", "integration " + (name or "-"), error
    used, broken, last = {e["name"]: e for e in entries if e["name"] and not e["shadowed"]}, {n for n, _ in errors}, integration_run.last_runs(root, home)
    for name in listed:
        if name in broken:
            continue
        e, f = used[name], used[name]["fields"]
        missing = bool(f["requires"]) and shutil.which(f["requires"]) is None
        run = "%s %s" % last[name] if name in last else "none"
        tool = "requires %s %s" % (f["requires"], "missing" if missing else "found") if f["requires"] else "requires none"
        detail = "%s, points %s, %s, last run %s" % (e["source"], "/".join(f["points"]), tool, run)
        yield ("warn" if missing else "ok"), "integration " + name, detail + (", command " + f["command"] if e["source"] == "project" else "")


def _project_rules(folder=".", home=None):
    """Inside a project with rules.scope project: the project-rules line by the decision init writes by, writing
    nothing; under global scope, outside a project or with a broken settings file (named by _integrations) none."""
    tree = process_format.find_tree(folder)
    if tree is None:
        return
    root = str(tree.parent)
    try:
        text = settings.read_settings_text(root)
        if settings.read_settings(root)["rules.scope"][0] != "project":
            return
        sections = init.rules_sections(root, home if home is not None else os.path.expanduser("~"), text)
    except integrations.IntegrationError as e:  # a ValueError: caught first
        yield "warn", "project-rules", "%s; the block is not checked" % e
        return
    except (OSError, ValueError):
        return
    outcome, detail, _, _ = init.rules_state(root, "project", sections)
    rules = os.path.join(resources.ROOT, "global", "AGENTS.md")
    if outcome == "ok":
        yield "ok", "project-rules", "the solo-sdd block in %s is current" % init.RULES
    elif outcome == "updated":
        yield "warn", "project-rules", "the solo-sdd block in %s is from an older solo-sdd; refresh: solo-sdd init" % init.RULES
    elif outcome == "created":
        yield "warn", "project-rules", "%s has no solo-sdd block; solo-sdd init writes it" % init.RULES
    elif outcome == "drift":
        yield "warn", "project-rules", "%s: %s, kept as is; the rules of this version: %s" % (init.RULES, detail, rules)
    else:
        yield "warn", "project-rules", detail


def rows(network=False):
    """[(level, name, detail)] of every check, printing nothing; the settings screen shows them too. The version line
    asks the registry only with `network`: `doctor` itself, never the settings screen."""
    state = layout.load_state()
    return [*_python(), *_update(network), *_layout(state), *_hooks(state), *_skill_shell(state), *_claude_config_dir(state), *_policy(state), *_hook_errors(), *_guard(), *_sandbox(), *_depth(), *_source(state), *_providers(state), *_gh(), *_agents(), *_integrations(),
            *_project_rules(), *_rules_size()]


def run(network=True):
    """`doctor`: asks the registry when the cache is a day old; the home menu's Doctor entry reads the cache only, its
    own check runs off the drawing thread."""
    rows_ = rows(network=network)
    for level, name, detail in rows_:
        print(f"{level} {name}: {detail}")
    return 1 if any(r[0] == "fail" for r in rows_) else 0
