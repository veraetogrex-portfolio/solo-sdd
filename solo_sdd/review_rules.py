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


def base_value(top, ref):
    """delivery.base as solo-sdd/config sets it at ref ("" without the file)."""
    if not git(top, "ls-tree", "-z", "--name-only", ref, "--", settings.SETTINGS_FILE):
        return ""
    text = git(top, "cat-file", "blob", "%s:%s" % (ref, settings.SETTINGS_FILE)).decode("utf-8", "replace")
    return settings.parse_settings(text).get("delivery.base", "")


def lines(cwd):
    """The printed lines; raises Refused with the reason."""
    top = git(cwd, "rev-parse", "--show-toplevel").decode("utf-8", "surrogateescape").rstrip("\n")
    try:
        ref = R.base_ref(top)
    except settings.SettingsError as e:
        raise Refused(str(e))
    if ref is None:
        raise Refused("no base")
    if ref == "HEAD":
        raise Refused("no base branch")
    out = git(top, "diff", "--name-only", "--no-renames", "-z", ref) + \
        git(top, "ls-files", "--others", "--exclude-standard", "-z")
    changed = {os.fsdecode(p) for p in out.split(b"\0") if p}
    if any("\n" in p or "\r" in p for p in changed):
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
    found = set(os.fsdecode(p) for p in git(top, "ls-tree", "-z", "--name-only", ref, "--",
                                            *[files[d] for d in order]).split(b"\0") if p)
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
        print("review rules: %s" % e)
        return 1
    print("\n".join(out))
    return 0
