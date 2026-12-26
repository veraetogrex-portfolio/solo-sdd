"""solo-sdd init: prepare a project git repository for spec-driven work and write its settings.

Detection and proposals live in setup_detect.py; the only external programs are git and gh, read-only.
"""
import hashlib, os, sys, unicodedata

from solo_sdd import integrations, providers, resources, rules_block, settings, setup_detect

# path in the project -> template under templates/, None for a folder
TREE = (("solo-sdd/project.md", "solo-sdd/project.md"), ("solo-sdd/analyze.md", "solo-sdd/analyze.md"),
        ("solo-sdd/specs", None), ("solo-sdd/changes", None), ("docs/waiting.md", "docs/waiting.md"))
FOLDERS = ("solo-sdd", "docs") + tuple(rel for rel, template in TREE if template is None)  # what TREE needs as folders
QUESTIONS = ("mode", "agents", "delivery.mode")
NO_CI = "delivery.mode: pr needs a CI workflow in .github/workflows: sdd-pr.py merge refuses a PR without checks"
HEADER = "# solo-sdd settings; change with solo-sdd config set <key> <value> or solo-sdd init --reconfigure\n"
RULES = "AGENTS.md"
RECORD = "solo-sdd/rules-block"  # sha256 of the block body init wrote last: tells an older block from an edited one
GLOBAL = "~/AGENTS.md, ~/.codex/AGENTS.md, ~/.claude/CLAUDE.md"


def value(key, raw):
    """The normalized value of key; ValueError naming the allowed keys or values."""
    bad = settings.unknown_key(key)
    if bad:
        raise ValueError(bad)
    if key == "agents":
        return ", ".join(providers.parse(raw))
    return settings.check_value(key, raw)


def parse(argv):
    """(folder, given, yes, reconfigure) of the arguments after `init`; None for an unknown argument;
    ValueError for a wrong value or a key given twice with different values."""
    folder, given, yes, reconfigure, i = None, {}, False, False, 0

    def put(key, raw):
        v = value(key, raw)
        if given.get(key, v) != v:
            raise ValueError("%s given twice: %s and %s" % tuple(map(settings.refused, (key, given[key], v))))
        given[key] = v
    while i < len(argv):
        a = argv[i]
        if a in ("--yes", "--reconfigure"):
            yes, reconfigure = yes or a == "--yes", reconfigure or a == "--reconfigure"
        elif a in ("--solo", "--team"):
            put("mode", a[2:])
        elif a in ("--agents", "--delivery", "--set"):
            if i + 1 == len(argv):
                return None
            i += 1
            if a == "--set":
                key, eq, raw = argv[i].partition("=")
                if not eq:
                    raise ValueError("--set takes key=value, not '%s'" % settings.refused(argv[i]))
                put(key.strip(), raw)
            else:
                put("agents" if a == "--agents" else "delivery.mode", argv[i])
        elif a.startswith("-") or folder is not None:
            return None
        else:
            folder = a
        i += 1
    return folder or ".", given, yes, reconfigure


def ask(key, current, why=None, read=None):
    """The answer to one question; Enter or end of input keeps current, a wrong value asks again."""
    allowed = settings.REGISTRY[key][1]
    choices = ", ".join(allowed) if allowed else "a whole number from 1"
    if why:
        print("%s: proposed %s (%s)" % (key, current, why))
    while True:
        try:
            got = (read or input)("%s (%s) [%s]: " % (key, choices, current)).strip()
        except EOFError:
            print()
            return current
        if not got:
            return current
        try:
            return value(key, got)
        except ValueError as e:
            print(e)


def first_config(root, given, interactive, read):
    """The text of a new solo-sdd/config: the proposals with their reasons, flags and answers over them."""
    found = setup_detect.detect(root)
    proposed = setup_detect.propose(found)
    lines = [HEADER]
    for key in QUESTIONS:
        guess, why = proposed[key]
        got = given.get(key) or (ask(key, guess, why, read) if interactive else guess)
        if key == "delivery.mode" and not found["ci"] and (found["remote"] or got == "pr"):
            print(NO_CI)
        reason = why if got == guess else "chosen; proposed %s: %s" % (guess, why)
        lines.append("# %s: %s\n%s" % (key, reason, settings.set_text("", key, got)))
    for key in settings.REGISTRY:
        if key in given and key not in QUESTIONS:
            lines.append("# %s: chosen\n%s" % (key, settings.set_text("", key, given[key])))
    return "".join(lines)


def reconfigured(text, given, interactive, read, agents=None):
    """The text with only the lines of keys whose answer differs from the value in effect changed;
    agents: the old sources of settings.agents_delivery (AGENTS.md items, solo-sdd/project.md lines)."""
    current = settings.effective(settings.parse_settings(text), agents=agents)
    for key in list(QUESTIONS) + [k for k in settings.REGISTRY if k not in QUESTIONS]:
        got = given[key] if key in given else ask(key, current[key][0], read=read) if interactive else None
        if got is not None and value(key, got) != value(key, current[key][0]):  # agents: same names, other spelling
            text = settings.set_text(text, key, got)
            current = settings.effective(settings.parse_settings(text), agents=agents)
    return text


def _digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def _read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def rules_body(base, sections):
    """The block body: the base rules, then one `## Integration: <name>` section per (name, text) of sections."""
    return base + "".join("\n## Integration: %s\n\n%s" % (name, rules_block.norm(text)) for name, text in sections)


def rules_sections(folder, home, text):
    """The integration rules sections the block of the project at folder ends with, by its settings text `text`;
    a broken settings text gives none. Raises integrations.IntegrationError, for a listed name with no folder too."""
    try:
        listed = integrations.listed_names(settings.parse_settings(text).get(integrations.LISTED, ""))
    except ValueError:
        listed = []
    return integrations.rules_sections(integrations.find_integrations(folder, home, integrations.all_sources()), listed)


def _rules_text(folder):
    """The text of AGENTS.md; None without one and for a link to a new file link_out lets a write through."""
    try:
        return _read(os.path.join(folder, RULES))
    except FileNotFoundError:
        if settings.link_out(folder, RULES):
            raise
        return None


def _one_file(folder, a, b):
    """Whether the project paths a and b lead to one place through symbolic links, there or missing. The case and the
    Unicode form are dropped: a missing path has no other spelling to compare by; for paths that are there samefile
    decides, and two names of a hard link stay two files."""
    def plain(path):
        return unicodedata.normalize("NFC", path).casefold()
    a, b = (os.path.realpath(os.path.join(folder, rel)) for rel in (a, b))
    if plain(os.path.basename(a)) != plain(os.path.basename(b)):
        return False
    pairs = (os.path.dirname(a), os.path.dirname(b)), (a, b)
    return all(os.path.samefile(x, y) if os.path.exists(x) and os.path.exists(y) else plain(x) == plain(y)
               and os.path.exists(x) == os.path.exists(y) for x, y in pairs)


def layout_clash(folder, rules):
    """Why a link is refused, or None: it leads to a file init lays out or changes under another name (rules: AGENTS.md,
    CLAUDE.md and RECORD count), or to a missing path init lays out as a file where the link stands for a folder or
    the reverse. AGENTS.md and CLAUDE.md may be one file: project_rules leaves the file it wrote the block into.
    Only links are looked at: without one no two of these paths, all named differently, are one file."""
    claude = providers.PROVIDERS["claude"]["project_rules"]
    own = tuple(rel for rel, template in TREE if template) + (settings.SETTINGS_FILE, ".gitignore")
    files = own + ((RECORD, claude, RULES) if rules else ())
    for rel in reversed(FOLDERS + own + (RECORD, RULES, claude)):  # AGENTS.md is named before a folder that leads to the same path
        path = os.path.join(folder, rel)
        if not os.path.islink(path):
            continue
        missing = not os.path.exists(path)
        if rel in FOLDERS:
            others = files if missing else ()
        else:
            others = (FOLDERS if missing else ()) + (files if rel in files else ())
        if any(_one_file(folder, o, rel) for o in others if o != rel and {o, rel} != {RULES, claude}):
            return "%s is a link to %s, a path init lays out: not written" % (rel, settings.shown(os.readlink(path)))
    return None


def rules_state(folder, scope, sections=(), create=True):
    """The decision project_rules writes by, writing and printing nothing: (outcome, detail, body, recorded).
    outcome: "ok"; "created" or "updated" with detail the new text of AGENTS.md; "drift" with detail the note;
    "unreadable" with detail the message; "absent" (no block and create off) and "keep" (global scope, no integration
    section to drop) with detail None. body is the block body of this version, recorded the digest in RECORD or None."""
    path, record = os.path.join(folder, RULES), os.path.join(folder, RECORD)
    source = os.path.join(resources.ROOT, "global", "AGENTS.md")
    try:
        name = source
        body = rules_body(rules_block.norm(_read(source).replace("\r\n", "\n")), sections)  # CRLF clone: same rules
        name = path
        text = _rules_text(folder)
        name = record
        recorded = _read(record).strip() if os.path.lexists(record) else None
    except (OSError, UnicodeDecodeError) as e:
        return "unreadable", "cannot read %s: %s" % (os.path.relpath(name, folder) if name != source else name,
                                                     getattr(e, "strerror", None) or "not UTF-8"), None, None
    parts = None if text is None else rules_block.parse(text)
    if parts not in (None, rules_block.BROKEN):
        crlf = "\r\n" in parts[1]
        parts = parts[:1] + (parts[1].replace("\r\n", "\n"),) + parts[2:]
        if scope == "global":  # under global the block keeps its base rules, of whichever version wrote them
            cut = parts[1].find("\n## Integration: ")
            if cut < 0:
                return "keep", None, body, recorded
            body = parts[1][:cut]
    if parts is None and not create and (recorded is None or text is None):
        return "absent", None, body, recorded
    if parts is rules_block.BROKEN:
        return "drift", "broken solo-sdd markers", body, recorded
    if parts is None and recorded is not None and text is not None:
        return "drift", "the solo-sdd markers were erased", body, recorded
    if parts is None:
        return "created", rules_block.block(body) if text is None else rules_block.append(text, body)[0], body, recorded
    if parts[1] == body:
        return "ok", None, body, recorded
    if recorded == _digest(parts[1]):
        fresh = rules_block.block(body)
        return "updated", parts[0] + (fresh.replace("\n", "\r\n") if crlf else fresh) + parts[2], body, recorded
    return "drift", "the solo-sdd block was edited in place", body, recorded


def rules_writes(state, claude):
    """The project files project_rules writes for a rules_state answer, claude: with CLAUDE.md. After a failed
    read both files count, so a broken or looped link is named as a link."""
    outcome, _, body, recorded = state
    return ([RULES] if outcome in ("created", "updated", "unreadable") else []) + (
        [RECORD] if outcome == "unreadable" or (
            outcome in ("ok", "created", "updated") and recorded != _digest(body)) else []) + (
        [providers.PROVIDERS["claude"]["project_rules"]] if claude else [])


def link_refusal(folder, rels):
    """The first settings.link_out reason of the project files rels, or None."""
    return next(filter(None, (settings.link_out(folder, rel) for rel in rels)), None)


def project_rules(folder, scope, sections=(), create=True):
    """The solo-sdd rules block in the project AGENTS.md (bytes outside it kept) and CLAUDE.md with @AGENTS.md;
    sections: the (name, text) of the integration rules (integrations.rules_sections) the block ends with. An edited
    block or broken markers are drift and stay as they are; a block with CRLF line endings (a Windows checkout) is
    compared as LF and rewritten with CRLF. Without create (integrations enable and disable) only an existing block
    is rewritten and no file is created. Returns 1 when a file cannot be read or written."""
    path = os.path.join(folder, RULES)
    names = ", ".join(name for name, _ in sections)
    if scope == "global":
        try:
            has = rules_block.parse(_read(path)) is not None
        except (OSError, UnicodeDecodeError):
            has = False
        if create:
            print("rules.scope: global, %s gets no block%s; the rules come from the global block (%s): "
                  "solo-sdd install --global-rules" % (RULES, " (an existing one is kept)" if has else "", GLOBAL))
        if names:
            print("rules.scope: global, the rules of %s are not written to %s" % (names, RULES))
        if create or not has:
            return 0
        sections, names = (), ""  # enable and disable drop only the sections of an existing block: none kept stale
    state = outcome, detail, body, recorded = rules_state(folder, scope, sections, create)
    claude = providers.PROVIDERS["claude"]["project_rules"]
    writes = rules_writes(state, create and not os.path.lexists(os.path.join(folder, claude)))
    why = link_refusal(folder, writes)
    if why:
        print(why)
        return 1
    if outcome == "unreadable":
        print(detail)
        return 1
    if outcome == "keep":
        return 0
    if outcome == "absent":
        if names:
            print("the rules of %s are not written: %s has no solo-sdd block; solo-sdd init writes it" % (names, RULES))
        return 0
    note = detail if outcome == "drift" else None
    new = detail if outcome in ("created", "updated") else None
    if note:
        print("drift   %s — %s, kept as is; the rules of this version: %s" % (
            RULES, note, os.path.join(resources.ROOT, "global", "AGENTS.md")))
    for rel in writes:  # a write that would fail is refused before the first one
        target = os.path.realpath(os.path.join(folder, rel))
        if not os.access(target if os.path.lexists(target) else os.path.dirname(target), os.W_OK):
            print("cannot write %s: not writable" % rel)
            return 1
    try:
        for rel in writes:
            if rel == claude and os.path.lexists(os.path.join(folder, claude)):
                continue  # AGENTS.md is a link to it: it holds the block now
            settings.write_file(folder, rel, {RULES: new, RECORD: _digest(body) + "\n", claude: "@%s\n" % RULES}[rel])
            if rel != RECORD:
                print("%s the solo-sdd rules block in %s" % (outcome, RULES) if rel == RULES else "created %s" % rel)
    except OSError as e:
        print("cannot write %s: %s" % (rel, e.strerror))
        return 1
    except settings.SettingsError as e:
        print(e)
        return 1
    return 0


def run(folder=".", given=None, yes=False, reconfigure=False, read=None, home=None):
    given = given or {}
    folder = os.path.abspath(folder)
    if not os.path.exists(os.path.join(folder, ".git")):
        print("not a git repository: git init")
        return 1
    if os.path.isdir(os.path.join(folder, "openspec")) and not os.path.lexists(os.path.join(folder, "solo-sdd")):
        print("openspec/ found, nothing created: convert it with solo-sdd import openspec, then run solo-sdd init again")
        return 0
    why = next(filter(None, (settings.folder_refusal(folder, rel) for rel in FOLDERS)), None)
    if why:
        print("%s; nothing written" % why)
        return 1
    config = os.path.join(folder, settings.SETTINGS_FILE)
    old = new = None
    kept = os.path.lexists(config) and not reconfigure

    def unread(e):  # the settings file cannot be read or holds no settings: a link to another file of init is the cause
        scope = None if kept else given.get("rules.scope")
        print("%s; nothing written" % (os.path.islink(config) and layout_clash(folder, scope != "global") or settings.link_out(
            folder, settings.SETTINGS_FILE) or settings.read_error(folder, e)))
        return 1
    if kept:
        if given:
            print("%s kept, the flags are not applied: solo-sdd init --reconfigure" % settings.SETTINGS_FILE)
    else:
        interactive = not yes and sys.stdin is not None and sys.stdin.isatty()  # stdin closed: sys.stdin is None
        try:
            old = settings.read_settings_text(folder) if os.path.lexists(config) else None
            agents = settings.agents_delivery(folder)
            new = first_config(folder, given, interactive, read) if old is None else reconfigured(
                old, given, interactive, read, agents)
            was, now = (settings.effective(settings.parse_settings(t or ""), agents=agents) for t in (old, new))
        except (OSError, ValueError) as e:
            return unread(e)
        why = settings.link_refusal(folder) if new != old else None
        if why:
            print("%s; nothing written" % why)
            return 1
        named = settings.IGNORE_KEY in given or interactive and old is not None  # by a flag or an answer, Enter included
        why = settings.project_refusal(folder, was, now, now[settings.IGNORE_KEY][0] if named else None)
        if why:
            print(settings.shown(why))  # as `config set` prints it
            return 1
    try:  # the rules are refused before the first write; a broken line is named where the scope is read below
        text = new if new is not None else settings.read_settings_text(folder)
    except (OSError, ValueError) as e:
        return unread(e)
    try:
        sections = rules_sections(folder, home if home is not None else os.path.expanduser("~"), text)
    except integrations.IntegrationError as e:
        print("%s; nothing written" % e)
        return 1
    planned = [rel for rel, _ in TREE if not os.path.lexists(os.path.join(folder, rel))]
    try:
        scope = settings.effective(settings.parse_settings(text))["rules.scope"][0]
    except ValueError:  # the broken line is named where the scope is read below
        scope = "project"
    unreadable = None
    if scope != "global":
        state = rules_state(folder, scope, sections)
        unreadable = state[1] if state[0] == "unreadable" else None
        planned += rules_writes(state, not os.path.lexists(
            os.path.join(folder, providers.PROVIDERS["claude"]["project_rules"])))
    why = link_refusal(folder, planned + [".gitignore"])  # .gitignore always: git reads no linked one
    why = why or layout_clash(folder, scope != "global") or unreadable
    if not why and not os.path.exists(config):  # a link to a missing file: read as empty, never written through
        why = os.path.islink(config) and settings.link_refusal(folder)
    if why:
        print("%s; nothing written" % why)
        return 1
    from solo_sdd import cli  # cli imports this module
    try:
        cli.ignore_read(folder)
    except ValueError as e:
        print(e)
        return 1
    rel = None
    try:
        for rel, template in TREE:
            target = os.path.join(folder, rel)
            if os.path.lexists(target):
                continue
            if template is None:
                os.makedirs(target)
            else:
                settings.write_file(folder, rel, _read(os.path.join(resources.ROOT, "templates", template)))
            print(f"created {rel}{'/' if template is None else ''}")
        rel = settings.SETTINGS_FILE
        if new is not None and new != old:
            settings.write_settings(folder, new)
            print(("created %s" if old is None else "changed %s") % rel)
    except OSError as e:
        print(f"cannot create {rel}: {e.strerror}")
        return 1
    except settings.SettingsError as e:
        print(e)
        return 1
    try:
        scope = settings.read_settings(folder)["rules.scope"][0]
    except (OSError, ValueError) as e:
        print("%s; the rules block is not written" % e)
        return 1
    code = project_rules(folder, scope, sections)
    code = cli.ignore(folder, True) or code  # a refusal keeps the tree and names its reason
    print("next: /project-init")
    return code


def main(argv):
    """`init [folder] [flags]`: the exit code, or None on bad arguments."""
    try:
        args = parse(argv)
    except ValueError as e:
        print(e)
        return 1
    if args is None:
        return None
    return run(*args)
