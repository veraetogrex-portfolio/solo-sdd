"""`solo-sdd review-rules`: the REVIEW.md files that apply to the diff of a change, each read at the base ref, so a
change cannot write the rules of its own review."""
import os
import unicodedata

from solo_sdd import integration_run as R, settings

NAME = "REVIEW.md"
MOVED = "delivery.base changed by this change"


class Refused(Exception):
    pass


def git(root, *args):
    try:
        return R.git(root, "--literal-pathspecs", *args)
    except R.CheckError as e:
        raise Refused("git: " + str(e).split(": ", 1)[-1])


def without_unconfirmed(text):
    """The text without its `## Unconfirmed` section, which ends at the next heading of level one or two."""
    out, skip = [], False
    for line in text.splitlines(keepends=True):
        if line.startswith(("# ", "## ")) or line.rstrip("\r\n") in ("#", "##"):
            skip = line.strip() == "## Unconfirmed"
        if not skip:
            out.append(line)
    return "".join(out)


def own_base(top):
    """delivery.base of the config file in the folder top ("" without the file)."""
    try:
        return settings.read_settings(top)["delivery.base"][0]
    except settings.SettingsError as e:
        raise Refused(str(e))
    except (OSError, UnicodeDecodeError) as e:
        raise Refused("%s: %s" % (settings.SETTINGS_FILE, getattr(e, "strerror", None) or "not UTF-8"))


def main_checkout(top):
    """The main checkout of the linked worktree top; top itself when it is no linked worktree, or its common git
    folder is bare or not named .git, so git names no main checkout."""
    dirs = git(top, "rev-parse", "--path-format=absolute", "--git-dir", "--git-common-dir")
    own, _, common = dirs.decode("utf-8", "surrogateescape").rstrip("\n").partition("\n")
    if own == common or os.path.basename(common) != ".git":
        return top
    main = os.path.dirname(common)
    return top if git(main, "rev-parse", "--is-bare-repository").strip() == b"true" else main


def base_setting(top):
    """delivery.base for the base ref. Git shows no change of a config outside the index, so then the main checkout's
    value counts, and a file of the worktree with another value is refused."""
    if git(top, "ls-files", "-z", "--", settings.SETTINGS_FILE):
        return own_base(top)
    main = main_checkout(top)
    value = own_base(main)
    if main != top and os.path.lexists(os.path.join(top, settings.SETTINGS_FILE)) and own_base(top) != value:
        raise Refused(MOVED)
    return value


def base_ref(top):
    """The merge base of HEAD with the base branch, in the order of integration_run.base_ref but by full ref names
    only, so a tag, a local branch named like the remote one, `@` or `HEAD` cannot stand for the base."""
    value = base_setting(top)
    if not found(top, "rev-parse", "--verify", "-q", "HEAD"):
        raise Refused("no base")
    branch = found(top, "symbolic-ref", "-q", "--short", "HEAD")
    same = lambda a: unicodedata.normalize("NFC", a).casefold()  # one ref on a case- or form-blind file system
    if branch is None or (value and same(branch.decode("utf-8", "replace").strip()) == same(value)):
        # a detached HEAD, or a base that is the change's own branch, whose commits the change writes
        raise Refused("no base branch")
    for ref in (["refs/remotes/origin/" + value, "refs/heads/" + value] if value else ["refs/remotes/origin/HEAD"]):
        # an exact ref name only: no reflog (`@{0}`), revision or abbreviated form
        exact = found(top, "check-ref-format", ref) is not None
        if exact and found(top, "show-ref", "--verify", "-q", ref) is not None:
            base = found(top, "merge-base", "HEAD", ref)
            if base is not None:
                return base.decode().strip()
    raise Refused("no base branch")


def found(top, *args):
    """The output of a git call that answers by its exit code; None when git fails with nothing on stderr (no such
    ref, no common ancestor, a detached HEAD), Refused on any other failure."""
    try:
        return R.git(top, *args)
    except R.CheckError as e:
        if str(e).endswith(": "):
            return None
        raise Refused("git: " + str(e).split(": ", 1)[-1])


def base_value(top, ref):
    """delivery.base as solo-sdd/config sets it at ref ("" without the file)."""
    if not git(top, "ls-tree", "-z", "--name-only", ref, "--", settings.SETTINGS_FILE):
        return ""
    text = git(top, "cat-file", "blob", "%s:%s" % (ref, settings.SETTINGS_FILE)).decode("utf-8", "replace")
    try:
        return settings.parse_settings(text).get("delivery.base", "")
    except settings.SettingsError as e:
        raise Refused(str(e))


def lines(cwd):
    """The printed lines; raises Refused with the reason."""
    top = git(cwd, "rev-parse", "--show-toplevel").decode("utf-8", "surrogateescape").rstrip("\n")
    ref = base_ref(top)
    out = git(top, "diff", "--name-only", "--no-renames", "-z", ref) + \
        git(top, "ls-files", "--others", "--exclude-standard", "-z")
    changed = {os.fsdecode(p) for p in out.split(b"\0") if p}
    if any(p.splitlines() != [p] for p in changed):  # every line break str.splitlines knows
        raise Refused("path with a newline")
    if settings.SETTINGS_FILE in changed and base_value(top, ref) != own_base(top):
        raise Refused(MOVED)
    folders = {""}
    for p in changed:
        parts = p.split("/")[:-1]
        folders.update("/".join(parts[:i]) for i in range(1, len(parts) + 1))
    files = {d: (d + "/" if d else "") + NAME for d in folders}
    order = sorted(folders, key=lambda d: d.split("/") if d else [])
    listed = git(top, "ls-tree", "-z", ref, "--", *[files[d] for d in order]).split(b"\0")
    kinds = {os.fsdecode(e.split(b"\t", 1)[1]): e[:6] in (b"100644", b"100755") for e in listed if e}
    body, shown = [], False
    for d in order:
        f = files[d]
        if f in kinds and not kinds[f]:
            body.append("skipped: %s (not a file)" % f)  # a link, a submodule or a folder at the base
        elif f in kinds:
            try:
                text = git(top, "cat-file", "blob", "%s:%s" % (ref, f)).decode("utf-8")
            except UnicodeDecodeError:
                body.append("skipped: %s (not UTF-8)" % f)
            else:
                shown = True
                body.append("=== %s (applies to: %s)" % (f, d + "/" if d else "all"))
                body.extend(without_unconfirmed(text).splitlines())
        if f in changed:
            body.append("changed by this change: %s" % f)
    return body if shown else ["review rules: none"] + body


def run(cwd="."):
    try:
        out = lines(cwd)
    except Refused as e:
        out, code = ["review rules: " + " ".join(str(e).split())], 1  # git's stderr of several lines on one line
    else:
        code = 0
    print("\n".join(out).encode("utf-8", "surrogateescape").decode("utf-8", "replace"))
    return code
