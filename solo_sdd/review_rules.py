"""`solo-sdd review-rules`: the REVIEW.md files that apply to the diff of a change, each read at the base ref, so a
change cannot write the rules of its own review."""
import os

from solo_sdd import integration_run as R, settings

NAME = "REVIEW.md"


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


def base_ref(top):
    """The merge base of HEAD with the base branch, in the order of integration_run.base_ref but by full ref names
    only, so a tag, a local branch named like the remote one, `@` or `HEAD` cannot stand for the base."""
    try:
        value = settings.read_settings(top)["delivery.base"][0]
    except settings.SettingsError as e:
        raise Refused(str(e))
    try:
        R.git(top, "rev-parse", "--verify", "-q", "HEAD")
    except R.CheckError:
        raise Refused("no base")
    for ref in (["refs/remotes/origin/" + value, "refs/heads/" + value] if value else ["refs/remotes/origin/HEAD"]):
        try:
            return R.git(top, "merge-base", "HEAD", ref).decode().strip()
        except R.CheckError:
            pass
    raise Refused("no base branch")


def base_value(top, ref):
    """delivery.base as solo-sdd/config sets it at ref ("" without the file)."""
    if not git(top, "ls-tree", "-z", "--name-only", ref, "--", settings.SETTINGS_FILE):
        return ""
    text = git(top, "cat-file", "blob", "%s:%s" % (ref, settings.SETTINGS_FILE)).decode("utf-8", "replace")
    return settings.parse_settings(text).get("delivery.base", "")


def lines(cwd):
    """The printed lines; raises Refused with the reason."""
    top = git(cwd, "rev-parse", "--show-toplevel").decode("utf-8", "surrogateescape").rstrip("\n")
    ref = base_ref(top)
    out = git(top, "diff", "--name-only", "--no-renames", "-z", ref) + \
        git(top, "ls-files", "--others", "--exclude-standard", "-z")
    changed = {os.fsdecode(p) for p in out.split(b"\0") if p}
    if any(p.splitlines() != [p] for p in changed):  # every line break str.splitlines knows
        raise Refused("path with a newline")
    if settings.SETTINGS_FILE in changed:
        try:
            moved = base_value(top, ref) != settings.read_settings(top)["delivery.base"][0]
        except settings.SettingsError as e:
            raise Refused(str(e))
        if moved:
            raise Refused("delivery.base changed by this change")
    folders = {""}
    for p in changed:
        parts = p.split("/")[:-1]
        folders.update("/".join(parts[:i]) for i in range(1, len(parts) + 1))
    files = {d: (d + "/" if d else "") + NAME for d in folders}
    order = sorted(folders, key=lambda d: d.split("/") if d else [])
    listed = git(top, "ls-tree", "-z", ref, "--", *[files[d] for d in order]).split(b"\0")
    found = {os.fsdecode(e.split(b"\t", 1)[1]) for e in listed if e[:6] in (b"100644", b"100755")}  # files, no links
    body, shown = [], False
    for d in order:
        f = files[d]
        if f in found:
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
