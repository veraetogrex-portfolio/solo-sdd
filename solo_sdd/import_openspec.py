"""`solo-sdd import openspec [folder] [--write]`: an `openspec/` process tree into `solo-sdd/`; standard library only.

The plan is {path under solo-sdd/: bytes}. `--write` builds it in a sibling temporary folder and renames it into place,
so a failure leaves no half tree; a non-empty `solo-sdd/` must equal the plan exactly (a repeat) or the import refuses."""
import os, pathlib, re, shutil, tempfile

from solo_sdd import settings

SKIP = ".openspec.yaml"
SKIP_SPECS = re.compile(r"^\s*skip_specs:\s*(['\"]?)true\1\s*(#.*)?$", re.I | re.M)
SPECS_NONE = re.compile(r"^\s*Specs:\s*none\s*$", re.I)
CAPABILITIES = re.compile(r"^##\s+Capabilities\s*$")
KEYS = re.compile(r"(Language|Mode):(.*)", re.S)
START = re.compile(r"---([ \t]+#.*)?[ \t]*$")
KEY = re.compile(r"(?:context|\"context\"|'context')[ \t]*:(?=[ \t]|$)")
NOT_YAML = re.compile("[^\t\n\x20-\x7e\x85\xa0-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]")
ESCAPES = dict(zip("0abt\tnvfre \"/\\N_LP", "\0\a\b\t\t\n\v\f\r\x1b \"/\\\x85\xa0\u2028\u2029"))


def unread(why):
    return ValueError("openspec/config.yaml: context: %s" % why)


def comment(line):
    return line.strip(" \t")[:1] in ("", "#")


def indent(line):
    return len(line) - len(line.lstrip(" "))


def context(config):
    """The text of the top-level `context` key of config.yaml as YAML 1.2 reads it: a literal, folded, plain, single- or
    double-quoted value, without the line breaks that end a block; "" for none or null. ValueError for any other form,
    never a cut or empty text."""
    # ponytail: a reader for the one key, not YAML; an error elsewhere in the file goes unseen
    lines = config.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    start = next((i for i, l in enumerate(lines) if not comment(l) and l[:1] != "%" and not START.match(l)), None)
    if start is None:
        return ""
    root, value = indent(lines[start]), None
    i = start
    while i < len(lines) and not re.match(r"(---|\.\.\.)([ \t]|$)", lines[i]):
        m = KEY.match(lines[i][root:]) if indent(lines[i]) == root else None
        i += 1
        if not m:
            continue
        if value is not None:
            raise unread("the key stands twice")
        value = [lines[i - 1][root + m.end():]]
        while i < len(lines) and (indent(lines[i]) > root or comment(lines[i])):
            value.append(lines[i])
            i += 1
        if i < len(lines) and not re.match(r"(---|\.\.\.)([ \t]|$)", lines[i]) and (
                lines[i][root:root + 1] in ("-", "\t") or not re.search(r"^\?[ \t]|:([ \t]|$)", lines[i][root:])):
            raise unread("a list, or a line below it that is not indented with spaces")
    if value is not None:
        return scalar(value, root)
    if re.match(r"[{\[]|-(--)?[ \t]", lines[start][root:]) and re.search(r"\bcontext['\"]?\s*:", config) or any(
            re.match(r"(\?|[&!]\S*)[ \t]+['\"]?context\b", l[root:]) for l in lines[start:] if indent(l) == root):
        raise unread("the top level of the file is not a plain list of keys")
    return ""


def scalar(lines, root):
    """The text of a value: the rest of the key's line and the lines under it, root the indent of the key."""
    if NOT_YAML.search("\n".join(lines)):
        raise unread("a control character")
    start = next((i for i, l in enumerate(lines) if not comment(l)), None)
    if start is None:
        return ""
    lines = lines[start:]
    head = lines[0].strip(" \t")
    if head[0] in "|>":
        return block(head, lines[1:], root)
    if head[0] in "'\"":
        return quoted(head[0], "\n".join(lines).lstrip(" \t"))
    if head[0] in "&*![]{},%@`" or re.match(r"[-?:]([ \t]|$)", head):
        raise unread("not a text (a list, a mapping, an anchor, an alias or a tag)")
    text, end = [], len(lines)
    for i, l in enumerate(lines):
        l = l.strip(" \t")
        cut = re.search(r"(^|[ \t])#", l)
        text.append(l[:cut.start()].rstrip(" \t") if cut else l)
        if cut:
            end = i + 1
            break
    if not all(map(comment, lines[end:])):
        raise unread("text after a comment")
    if any(re.search(r":([ \t]|$)", l) for l in text):
        raise unread("a mapping, or a colon in a text without quotes: write it as a block, `context: |`")
    while not text[-1]:
        text.pop()
    text = fold(text)
    return "" if text in ("null", "Null", "NULL", "~") else text


def block(head, lines, root):
    m = re.match(r"([|>])(?:[+-]?([1-9])?|([1-9])[+-])([ \t]+#.*)?$", head)
    if not m:
        raise unread("a block header that YAML does not know")
    digit = m.group(2) or m.group(3)
    first = next((indent(l) for l in lines if l.strip(" \t") and indent(l) > root), max(map(indent, lines), default=0))
    width = root + int(digit) if digit else max(root + 1, first)
    text = []
    for i, l in enumerate(lines):
        if indent(l) < width and l.strip(" \t"):
            if not all(map(comment, lines[i:])):
                raise unread("a line of the block is indented less than its first one")
            break
        text.append(l[width:])
    return (fold(text, ">") if m.group(1) == ">" else "\n".join(text)).rstrip("\n")


def quoted(quote, text):
    m = re.match(r"'((?:[^']|'')*)'(?!')" if quote == "'" else r'"((?:[^"\\]|\\.)*)"', text, re.S)
    if not m:
        raise unread("a quote that is not closed")
    after = text[m.end():].split("\n")
    if not re.match(r"[ \t]*$|[ \t]+#", after[0]) or not all(map(comment, after[1:])):
        raise unread("text after the closing quote")
    lines = m.group(1).split("\n")
    for i, l in enumerate(lines):
        if i < len(lines) - 1:
            cut = l.rstrip(" \t")
            l = l[:len(cut) + 1] if quote == '"' and escaped(cut) else cut  # an escaped space stays
        lines[i] = l.lstrip(" \t") if i else l
    text = fold(lines, quote)
    if quote == "'":
        return text.replace("''", "'")
    try:
        text = re.sub(r"\\(x[0-9A-Fa-f]{2}|u[0-9A-Fa-f]{4}|U[0-9A-Fa-f]{8}|.)", unescape, text, flags=re.S)
        return text.encode("utf-16", "surrogatepass").decode("utf-16")  # a JSON surrogate pair is one character
    except (KeyError, ValueError, OverflowError):
        raise unread("an escape that YAML does not know")


def unescape(m):
    e = m.group(1)
    return chr(int(e[1:], 16)) if len(e) > 1 else ESCAPES[e]


def escaped(line):
    """Whether the line ends in a backslash that is not itself escaped."""
    return (len(line) - len(line.rstrip("\\"))) % 2 == 1


def fold(lines, kind=""):
    """The lines joined as YAML folds them: one break is a space, n empty lines are n breaks. kind is the quote, `>` for
    a block (a line indented more keeps its breaks) or "" for a plain value. A `Language:` or `Mode:` line keeps its
    break in every kind: folded into its neighbours, the project would lose the mode without a word."""
    key = lambda l: KEYS.match(l) and "\\" not in l
    out, gap, prev = [], 0, None
    for i, l in enumerate(lines):
        if not l and (kind == ">" or 0 < i < len(lines) - 1):
            gap += 1
            continue
        if prev is None:
            out.append("\n" * gap)
        elif kind == '"' and escaped(prev):
            out[-1] = prev[:-1]
            out.append("\n" * gap)
        elif kind == ">" and (prev[0] in " \t" or l[0] in " \t"):
            out.append("\n" * (gap + 1))
        else:
            out.append("\n" * gap or ("\n" if key(prev) or key(l) else " "))
        out.append(l)
        gap, prev = 0, l
    return "".join(out)


def project_text(config):
    """solo-sdd/project.md: `Language:` and `Mode:` lines first, then the rest of the context as it is."""
    keys, rest = [], []
    for line in context(config).split("\n"):
        m = KEYS.match(line)
        if m:
            value = m.group(2).strip()
            keys.append("%s: %s" % (m.group(1), value[:-1] if value.endswith(".") else value))
        else:
            rest.append(line)
    body = "\n".join(rest).strip("\n")
    return "# Project\n\n" + "".join(k + "\n" for k in keys) + ("\n" if keys and body else "") + (body + "\n" if body else "")


def mark_specs_none(proposal):
    """proposal.md with `Specs: none` under `## Capabilities` (the section added at the end when missing)."""
    lines = proposal.split("\n")  # a CRLF line keeps its \r; inserted lines take the ending of their neighbour
    head = next((i for i, l in enumerate(lines) if CAPABILITIES.match(l.rstrip("\r"))), None)
    if head is None:
        nl = "\r\n" if proposal.endswith("\r\n") else "\n"
        return proposal.rstrip("\r\n") + nl.join(["", "", "## Capabilities", "", "Specs: none", ""])
    end = next((i for i in range(head + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    if any(SPECS_NONE.match(l) for l in lines[head + 1:end]):
        return proposal
    cr = "\r" if lines[head].endswith("\r") else ""
    return "\n".join(lines[:head + 1] + [cr, "Specs: none" + cr] + lines[head + 1:])


def source(root, rel):
    """The path of rel under root, checked: every file and folder the import reads passes here, a tree from its top
    down, so no part of a path is a link."""
    why = settings.link_refusal(
        root, rel, "%s is a symlink to %s: not read, put the file or folder itself in its place")
    if why:
        raise OSError("linked %s not supported: %s" % ("folder" if os.path.isdir(root / rel) else "file", why))
    return root / rel


def files(root, top):
    """Relative posix paths of every file under the folder top of root, sorted; a link is refused, not skipped."""
    out, base = [], source(root, top)
    if not base.is_dir():
        return out

    def unreadable(e):
        raise e  # a folder that cannot be listed is a refusal, never a silently missing part of the tree

    for d, dirs, names in os.walk(base, onerror=unreadable):
        dirs.sort()
        for n in sorted(dirs + names):
            source(root, pathlib.Path(d, n).relative_to(root).as_posix())
        out += [pathlib.Path(d, n).relative_to(base).as_posix() for n in names]
    return sorted(out)


def plan(root):
    """({path under solo-sdd/: bytes}, counts, notes) for the openspec/ folder of root."""
    src, config, analyze = (source(root, "openspec" + n) for n in ("", "/config.yaml", "/analyze.md"))
    dirs = lambda p: [d for d in sorted(p.iterdir()) if d.is_dir()] if p.is_dir() else []
    out, notes, count, left = {}, [], {}, ()
    for part in ("specs", "changes"):
        found = files(root, "openspec/" + part)  # checks the links before anything under the folder is read
        if part == "changes":
            texts = [r for r in found if r.lower().endswith(".md")]
            for top in ("", "archive/"):
                names = [top + d.name + "/" for d in dirs(src / part / top) if top or d.name != "archive"]
                bare = tuple(n for n in names if not any(r.startswith(n) for r in texts))
                count[top] = len(names) - len(bare)
                left += bare
            notes += ["left out openspec/changes/%s: no Markdown file" % settings.shown(n[:-1]) for n in left]
        for rel in found:
            if not rel.startswith(left) and pathlib.PurePosixPath(rel).name != SKIP:
                out["%s/%s" % (part, rel)] = (src / part / rel).read_bytes()
    for meta in sorted((src / "changes").rglob(SKIP)):
        prop = "changes/%s/proposal.md" % meta.parent.relative_to(src / "changes").as_posix()
        if prop in out and SKIP_SPECS.search(meta.read_text(encoding="utf-8", errors="replace")):
            new = mark_specs_none(out[prop].decode("utf-8")).encode("utf-8")
            if new != out[prop]:
                out[prop] = new
                notes.append("Specs: none added to solo-sdd/%s (skip_specs: true)" % prop)
    out["project.md"] = project_text(config.read_text(encoding="utf-8-sig") if config.is_file() else "").encode("utf-8")
    if analyze.is_file():
        out["analyze.md"] = analyze.read_bytes()
    counts = (len([d for d in dirs(src / "specs") if (d / "spec.md").is_file()]),
              count[""], count["archive/"])
    return out, counts, notes


def difference(root, want):
    """The first path under solo-sdd/ that differs from the plan: a changed file, else an extra one, else a missing one."""
    dest, have = root / "solo-sdd", set(files(root, "solo-sdd"))
    changed = [r for r in sorted(have & set(want)) if (dest / r).read_bytes() != want[r]]
    return next(iter(changed + sorted(have - set(want)) + sorted(set(want) - have)), None)


def run(folder=".", write=False):
    root = pathlib.Path(folder)
    try:
        if not source(root, "openspec").is_dir():
            print("no openspec/ tree")
            return 1
        want, (specs, open_, archived), notes = plan(root)
        dest = source(root, "solo-sdd")
        diff = False
        if dest.exists() and (not dest.is_dir() or any(dest.iterdir())):
            diff = difference(root, want) if dest.is_dir() else ""
    except (OSError, ValueError) as e:
        print("cannot read the trees, nothing written: %s" % settings.shown(str(e)))
        return 1
    if diff is not False:
        if diff is None:
            print("nothing to import: solo-sdd/ already matches openspec/")
            return 0
        print("solo-sdd/ differs from the import plan at solo-sdd/%s; nothing written" % diff)
        return 1
    print("openspec/ -> solo-sdd/: %d specs, %d open changes, %d archived changes, %d files" % (specs, open_, archived, len(want)))
    for n in notes:
        print(n)
    if not write:
        for rel in want:
            print("create solo-sdd/%s" % rel)
        print("plan only, nothing written; write with: solo-sdd import openspec %s --write" % folder)
        return 0
    tmp = None
    try:
        tmp = pathlib.Path(tempfile.mkdtemp(prefix=".solo-sdd.import-", dir=root))
        built = tmp / "solo-sdd"  # a plain mkdir: the mode the umask gives, not the 0700 of mkdtemp
        for rel, data in want.items():
            (built / rel).parent.mkdir(parents=True, exist_ok=True)
            (built / rel).write_bytes(data)
        if dest.is_dir():
            dest.rmdir()
        os.rename(built, dest)
    except OSError as e:
        print("import failed, nothing written: %s" % e)
        return 1
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)
    for rel in want:
        print("created solo-sdd/%s" % rel)
    print("next: check solo-sdd/ (solo-sdd validate --all), then delete openspec/ yourself")
    return 0


def main(args):
    """`import openspec [folder] [--write]`; the exit code, or None on bad arguments."""
    rest = [a for a in args if a != "--write"]
    if rest[:1] != ["openspec"] or len(rest) > 2 or len(args) - len(rest) > 1 or any(a.startswith("-") for a in rest):
        return None
    return run(*rest[1:], write="--write" in args)

