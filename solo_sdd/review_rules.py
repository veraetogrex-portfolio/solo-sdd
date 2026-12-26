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
    folder is not named .git or is a real bare repository, so git names no main checkout. core.bare alone, which any
    worktree can set for all, does not make it bare: a checkout leaves an index in it or a config next to it."""
    dirs = git(top, "rev-parse", "--path-format=absolute", "--git-dir", "--git-common-dir")
    own, _, common = dirs.decode("utf-8", "surrogateescape").rstrip("\n").partition("\n")
    if own == common or os.path.basename(common) != ".git":
        return top
    main = os.path.dirname(common)
    if any(map(os.path.lexists, (os.path.join(common, "index"), os.path.join(main, settings.SETTINGS_FILE)))):
        return main
    return top if git(main, "rev-parse", "--is-bare-repository").strip() == b"true" else main


def own_branch(top):
    """The short name of the branch checked out at top ("" for a detached HEAD)."""
    return (found(top, "symbolic-ref", "-q", "--short", "HEAD") or b"").decode("utf-8", "replace").strip()


def same(name):
    """One key for the names a case- or form-blind file system takes for one ref."""
    return unicodedata.normalize("NFC", name).casefold()


def default_branch(top, own):
    """(ref, short name) of the default branch, whose config the change does not write: origin/HEAD, else origin/main or
    origin/master, else the local main or master that is not the change's own branch; (None, "") without one. No git
    setting names it: a worktree can set it for all."""
    remote, local = "refs/remotes/origin/", "refs/heads/"
    if git(top, "for-each-ref", "--format=%(refname)", remote + "HEAD"):  # not one whose branch is gone
        name = found(top, "symbolic-ref", "-q", remote + "HEAD") or b""
        return remote + "HEAD", name.decode("utf-8", "surrogateescape").strip()[len(remote):]
    for name, ref in [(n, p + n) for p in (remote, local) for n in ("main", "master") if p == remote or n != same(own)]:
        if found(top, "show-ref", "--verify", "-q", ref) is not None:
            return ref, name
    return None, ""


def base_setting(top, own):
    """(delivery.base for the base ref, whether a source the change does not write confirms it): the main checkout's
    config or the one at the tip of the default branch (a local one only without a main checkout). An indexed value counts
    when one of them has it, or when there is neither. Git shows no change of an unindexed config, so there the main
    checkout's value counts and another one of the worktree is refused; without a main checkout to read, the file at the
    tip, if any, stands for it. With no source only the name of the default branch itself is confirmed."""
    main, (tip, default) = main_checkout(top), default_branch(top, own)
    if main != top and tip and tip.startswith("refs/heads/"):
        tip = None
    if git(top, "ls-files", "-z", "--", settings.SETTINGS_FILE):
        value = own_base(top)
        outside = ([own_base(main)] if main != top else []) + ([base_value(top, tip) or ""] if tip else [])
        if value and outside and value not in outside:
            raise Refused(MOVED)
        return value, bool(outside)
    value = own_base(main)
    other = None
    if os.path.lexists(os.path.join(top, settings.SETTINGS_FILE)):
        other = own_base(top) if main != top else base_value(top, tip) if tip else None
        if other not in (None, value):
            raise Refused(MOVED)
    return value, main != top or other is not None or value in ("", default)


def base_ref(top):
    """(the merge base of HEAD with the base branch, that branch, delivery.base, whether it is confirmed), in the order of
    integration_run.base_ref but by full ref names only, so a tag, a local branch named like the remote one, `@` or `HEAD`
    cannot stand for the base. With branches of origin the base is one of them: a local one the change can make."""
    if not found(top, "rev-parse", "--verify", "-q", "HEAD"):
        raise Refused("no base")
    branch = own_branch(top)
    value, confirmed = base_setting(top, branch)
    if not branch or (value and same(branch) == same(value)):
        # a detached HEAD, or a base that is the change's own branch, whose commits the change writes
        raise Refused("no base branch")
    remote = git(top, "for-each-ref", "--count=1", "--format=%(refname)", "refs/remotes/origin/")
    for ref in ["refs/remotes/origin/" + (value or "HEAD")] + (["refs/heads/" + value] if value and not remote else []):
        # an exact ref name only: no reflog (`@{0}`), revision or abbreviated form
        exact = found(top, "check-ref-format", ref) is not None
        if exact and found(top, "show-ref", "--verify", "-q", ref) is not None:
            base = found(top, "merge-base", "HEAD", ref)
            if base is not None:
                return base.decode().strip(), ref, value, confirmed
            remote = b""  # the branch is there, HEAD has no commit in common with it
    raise Refused("no base branch" + (": origin has no %s" % settings.refused(value) if value and remote else ""))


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
    """delivery.base as solo-sdd/config sets it at ref ("" without the key, None without the file)."""
    entry = git(top, "ls-tree", "-z", ref, "--", settings.SETTINGS_FILE)
    if not entry:
        return None
    if entry[:6] not in (b"100644", b"100755"):
        raise Refused("%s: not a file" % settings.SETTINGS_FILE)
    try:
        text = git(top, "cat-file", "blob", "%s:%s" % (ref, settings.SETTINGS_FILE)).decode("utf-8")
        return settings.parse_settings(text).get("delivery.base", "")
    except UnicodeDecodeError:
        raise Refused("%s: not UTF-8" % settings.SETTINGS_FILE)
    except settings.SettingsError as e:
        raise Refused(str(e))


def other_base(top, branch, value, default):
    """The change set another delivery.base than value, or was cut from a branch with one and left it, which the diff
    from the new base hides: HEAD has another one than the working tree, or a commit of HEAD, neither of the base branch
    nor of the default one, gave the config another one, or replaced another one by what no parent had. A config that
    cannot be read there gives none, and a commit at the edge of a shallow clone, whose parents are cut off, neither."""
    def at(commit):
        try:
            return base_value(top, commit) or ""
        except Refused as e:
            if str(e).startswith("git: "):
                raise
            return ""

    if at("HEAD") not in ("", value):
        return True
    commits = git(top, "rev-list", "--full-history", "HEAD", "^" + branch, *(["^" + default] if default else []),
                  "--", settings.SETTINGS_FILE).decode().split()
    for commit in commits:
        parents = git(top, "rev-parse", commit + "^@").decode().split()
        if not parents and b"\nparent " in git(top, "cat-file", "commit", commit).partition(b"\n\n")[0]:
            continue
        now, before = at(commit), set(map(at, parents))
        if now not in before and (now not in ("", value) or before - {"", value}):
            return True
    return False


def lines(cwd):
    """The printed lines; raises Refused with the reason."""
    top = git(cwd, "rev-parse", "--show-toplevel").decode("utf-8", "surrogateescape").rstrip("\n")
    ref, branch, value, confirmed = base_ref(top)
    out = git(top, "diff", "--name-only", "--no-renames", "-z", ref) + \
        git(top, "ls-files", "--others", "--exclude-standard", "-z")
    changed = {os.fsdecode(p) for p in out.split(b"\0") if p}
    if any(p.splitlines() != [p] for p in changed):  # every line break str.splitlines knows
        raise Refused("path with a newline")
    if settings.SETTINGS_FILE in changed and (base_value(top, ref) or "") != own_base(top):
        raise Refused(MOVED)
    if other_base(top, branch, value, default_branch(top, own_branch(top))[0]):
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
    note = [] if confirmed else ["base not confirmed: only this checkout names delivery.base %s" % value]
    return note + (body if shown else ["review rules: none"] + body)


def run(cwd="."):
    try:
        out = lines(cwd)
    except Refused as e:
        out, code = ["review rules: " + " ".join(str(e).split())], 1  # git's stderr of several lines on one line
    else:
        code = 0
    print("\n".join(out).encode("utf-8", "surrogateescape").decode("utf-8", "replace"))
    return code
