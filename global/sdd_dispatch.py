#!/usr/bin/env python3
"""sdd-dispatch.py: dispatcher mechanics: accept (status acceptance), land-local (merge in local mode)."""
import importlib.util
import os
import pathlib
import re
import shutil
import signal
import subprocess
import sys
import tempfile

USAGE = """usage:
  sdd-dispatch.py accept <status file>
  sdd-dispatch.py land-local <MAIN> <WORKTREE> <id> [--check <command>]...
  accept codes: 0 matches, 1 mismatches, 2 block not parsed, or status not archived (commands not run)
  land-local codes: 0 merged, 1 step failed, 2 main not clean, 3 check red with the change, 4 main red, 6 merge or transport conflict,
    8 waits for the owner (delivery.owner-only paths, .github/workflows or solo-sdd/config) or a human merge (delivery.merge-by: human)"""
VALIDATE_CMD = "openspec validate --all --strict --no-interactive"
HERE = os.path.dirname(os.path.abspath(__file__))
NOT_FOUND = "solo-sdd not found: neither the solo-sdd command nor python3 -m solo_sdd"
DEFAULT_TIMEOUT = 600
MAX_TIMEOUT = 2147483  # about 24 days: the wait of subprocess passes milliseconds as a C int


SETTING = [DEFAULT_TIMEOUT]  # dispatch.check-timeout of the main folder, set by land-local once it reads the settings


def timeout():
    """Seconds of SDD_DISPATCH_TIMEOUT when it is a whole number of ASCII digits from 1 to MAX_TIMEOUT, else the
    setting (600 before land-local reads it), at most MAX_TIMEOUT."""
    v = os.environ.get("SDD_DISPATCH_TIMEOUT", "")
    return int(v) if re.fullmatch(r"[0-9]+", v) and 0 < int(v) <= MAX_TIMEOUT else min(SETTING[0], MAX_TIMEOUT)


class Timeout(Exception):
    def __init__(self, cmd, sec):
        self.sec = sec
        super().__init__("%s: timeout after %d s" % (cmd, sec))


def call(args, cwd=None, merge=False, name=None):
    """Runs args in its own process group with the timeout; on timeout the whole group is killed and Timeout raised:
    a child that keeps the output pipe open would otherwise keep the wait going after the shell ends."""
    sec = timeout()
    p = subprocess.Popen(args, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT if merge else subprocess.PIPE, start_new_session=True)
    try:
        out, err = p.communicate(timeout=sec)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except OSError:
            pass
        try:
            p.communicate(timeout=5)
        except subprocess.TimeoutExpired:  # ponytail: a grandchild in its own session still holds the pipe; left to the OS
            p.kill()
        raise Timeout(name or " ".join(args), sec)
    return subprocess.CompletedProcess(args, p.returncode, out, err)


# A copy of a block of global/work_hooks.py (this script is deployed alone): edit it there, then run
# python3 scripts/sync_blocks.py.
# process-root:begin
TREE_MARKS = ("project.md", "specs", "changes")


def process_root(project):
    """`solo-sdd` when the project holds that tree (project.md, specs/ or changes/), else `openspec`, read until import.
    solo_sdd/process_format.py (find_tree) keeps the same rule in its own form."""
    return "solo-sdd" if any(os.path.exists(os.path.join(project, "solo-sdd", n)) for n in TREE_MARKS) else "openspec"
# process-root:end


def validate_cmd(root, legacy=VALIDATE_CMD):
    """The validation command of the project's process tree: legacy on openspec/; on solo-sdd/ the solo-sdd command,
    else the module, else None (never openspec there)."""
    if process_root(root) != "solo-sdd":
        return legacy
    if shutil.which("solo-sdd"):
        return "solo-sdd validate --all"
    try:
        probe = call(["python3", "-m", "solo_sdd", "--version"], cwd=root).returncode
    except OSError:  # a Timeout goes up: the caller names it
        probe = 1
    return "python3 -m solo_sdd validate --all" if probe == 0 else None


def run(cmd, cwd=None, shell=False):
    """stdout+stderr output together, the exit code is taken from the command itself; shell: bash with pipefail.
    Raises Timeout."""
    name = cmd if shell else " ".join(map(os.path.basename, cmd[:2])) + " " + " ".join(cmd[2:3])
    p = call(["bash", "-o", "pipefail", "-c", cmd] if shell else cmd, cwd, True, name.strip())
    return p.returncode, p.stdout.decode("utf-8", "replace")


def git(main, *args):
    """A timeout is a failed git step: code 1, stderr `<command>: timeout after <n> s`."""
    try:
        p = call(["git", "-C", main] + list(args), name="git " + " ".join(args))
    except Timeout as t:
        return subprocess.CompletedProcess(args, 1, "", str(t))
    return subprocess.CompletedProcess(p.args, p.returncode, p.stdout.decode("utf-8", "replace"),
                                       p.stderr.decode("utf-8", "replace"))


def conflicted(path):
    """Unmerged paths as git names them: -z keeps a name with a space or a non-ASCII letter whole and unquoted."""
    return [f for f in git(path, "diff", "--name-only", "-z", "--diff-filter=U").stdout.split("\0") if f]


# The document reader of solo_sdd/process_format.py (the validator), copied: this script is deployed alone.
# Edit it there, then run python3 scripts/sync_blocks.py.
# doc-reader:begin
FENCE_OPEN = re.compile(r"^\s*(`{3,}|~{3,})")
FENCE_CLOSE = re.compile(r"^\s*(`{3,}|~{3,})\s*$")
H2 = re.compile(r"^##\s+(.+?)\s*$")
CODE_OR_COMMENT = re.compile(r"(`+).*?\1|<!--")


def read_lines(path):
    text = path.read_text(encoding="utf-8-sig")
    return text.replace("\r\n", "\n").replace("\r", "\n").split("\n")


def blank_comments(lines):
    """The lines with HTML comments blanked, one for one: a comment never counts as a header, task or text.
    `<!--` inside a code block or an inline code span is code, not a comment; an unclosed comment runs to the end."""
    out, comment, fence = [], False, None
    for line in lines:
        if fence:
            out.append(line)
            m = FENCE_CLOSE.match(line)
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence):
                fence = None
            continue
        m = None if comment else FENCE_OPEN.match(line)
        if m:
            fence = m.group(1)
            out.append(line)
            continue
        kept, pos = "", 0
        while pos < len(line):
            if comment:
                end = line.find("-->", pos)
                comment, pos = (True, len(line)) if end < 0 else (False, end + 3)
                continue
            t = CODE_OR_COMMENT.search(line, pos)
            if not t:
                kept += line[pos:]
                break
            kept += line[pos:t.start()] if t.group() == "<!--" else line[pos:t.end()]
            comment, pos = t.group() == "<!--", t.end()
        out.append(kept)
        m = FENCE_OPEN.match(kept)  # a fence right after a closing sign: fence_mask reads the blanked line
        if m:
            fence, comment = m.group(1), False
    return out


def read_doc(path):
    """Lines of a process document with its HTML comments blanked."""
    return blank_comments(read_lines(path))


def read_fences(lines):
    """(True for lines inside code blocks and for the fences themselves, the number of the line that opens a block
    never closed or None)."""
    mask, ch, n, start = [], None, 0, None
    for i, line in enumerate(lines, 1):
        if ch is None:
            m = FENCE_OPEN.match(line)
            if m:
                ch, n, start = m.group(1)[0], len(m.group(1)), i
            mask.append(bool(m))
        else:
            mask.append(True)
            m = FENCE_CLOSE.match(line)
            if m and m.group(1)[0] == ch and len(m.group(1)) >= n:
                ch = start = None
    return mask, start


def fence_mask(lines):
    return read_fences(lines)[0]


def sections(lines, mask):
    """[(## name, body lines, body lines outside code blocks)] in file order."""
    out = []
    for line, masked in zip(lines, mask):
        m = None if masked else H2.match(line)
        if m:
            out.append((m.group(1), [], []))
        elif out:
            out[-1][1].append(line)
            if not masked:
                out[-1][2].append(line)
    return out
# doc-reader:end


SPAN = re.compile(r"(?<!`)(`+)(?!`)(.+?)(?<!`)\1(?!`)")


def live_in_scenario(path, cmd):
    """None when cmd, whitespace collapsed, equals a code span of the ## Live Scenario section read as the validator
    reads it (comments blanked, code blocks are not spans); else the mismatch line."""
    try:
        lines = read_doc(pathlib.Path(path))
    except (OSError, UnicodeDecodeError):
        lines = []
    body = {name: plain for name, _, plain in sections(lines, fence_mask(lines))}.get("Live Scenario")  # the last, as validate
    if body is None:
        return "LIVE: no Live Scenario in %s" % path
    spans = {" ".join(m.group(2).split()) for line in body for m in SPAN.finditer(line)}
    if " ".join(cmd.split()) in spans:
        return None
    return "LIVE: %s — not in the Live Scenario of %s" % (cmd, path)


def tail(text, n):
    return text.rstrip("\n").splitlines()[-n:]


CUT = "… earlier lines cut"


def cut_tail(text, n):
    """The last n lines, after a CUT line when the text had more (the mismatch lines of accept)."""
    lines = text.rstrip("\n").splitlines()
    return ([CUT] if len(lines) > n else []) + lines[-n:]


def field(text, name):
    m = re.search(r"^[ \t]*%s:[ \t]*(.*?)[ \t\r]*$" % name, text, re.M)
    return m.group(1) if m else ""


def live_matches(expect, out):
    """Containment with every whitespace run collapsed to one space in both texts."""
    return " ".join(expect.split()) in " ".join(out.split())


def accept(path):
    try:
        text = open(path, encoding="utf-8", errors="replace").read()
    except OSError as e:
        print("block not parsed: file not readable: %s" % e)
        return 2
    if not text.strip():
        print("block not parsed: file empty")
        return 2
    if not re.search(r"^[ \t]*STATUS:", text, re.M):
        print("block not parsed: no STATUS: line")
        return 2
    status = field(text, "STATUS")
    if status != "archived":
        print("status not archived: %s, commands not run" % status)
        return 2
    wt, validate, live, arch = (field(text, f) for f in ("WORKTREE", "VALIDATE", "LIVE", "ARCHIVE"))
    for name, val in (("WORKTREE", wt), ("VALIDATE", validate), ("LIVE", live)):
        if not val:
            print("block not parsed: field %s empty" % name)
            return 2
    live_cmd, sep, expect = live.partition(" -> ")
    if not sep or not expect.strip():
        print("block not parsed: LIVE has no ' -> ' or the text after it is empty")
        return 2
    if not os.path.isdir(wt):
        print("block not parsed: no WORKTREE folder: %s" % wt)
        return 2
    bad = 0
    try:
        vcmd = validate_cmd(wt, validate.partition(" -> ")[0])
        code, out = run(vcmd, wt, True) if vcmd else (1, "")
    except Timeout as t:
        vcmd, code, out = None, t, ""
    if isinstance(code, Timeout):
        bad = 1
        print("VALIDATE: timeout after %d s" % code.sec)
    elif not vcmd:
        bad = 1
        print("VALIDATE: " + NOT_FOUND)
    elif code:
        bad = 1
        print("VALIDATE: %s — stated exit 0, got exit %d" % (vcmd, code))
        for l in cut_tail(out, 3):
            print("    " + l)
    expect = expect.strip()
    vpath = os.path.join(wt, arch, "verification.md")
    if not arch or not os.path.realpath(vpath).startswith(os.path.realpath(wt).rstrip("/") + "/"):
        miss = "LIVE: no Live Scenario in %s (ARCHIVE empty or outside WORKTREE)" % vpath
    else:
        miss = live_in_scenario(vpath, live_cmd)
    if miss:
        print(miss)
        return 1
    try:
        code, out = run(live_cmd, wt, True)
    except Timeout as t:
        print("LIVE: timeout after %d s" % t.sec)
        return 1
    found = live_matches(expect, out)
    if code or not found:
        bad = 1
        got = ["exit %d" % code] if code else []
        if not found:
            got.append("text missing")
        print("LIVE: %s — stated «%s», got %s" % (live_cmd, expect, ", ".join(got)))
        for l in cut_tail(out, 3):
            print("    " + l)
    if not bad:
        print("status matches")
    return bad


def worktree_script():
    for n in ("sdd-worktree.py", "sdd_worktree.py"):
        p = os.path.join(HERE, n)
        if os.path.exists(p):
            return p
    return os.path.join(HERE, "sdd-worktree.py")


def load_pr():
    """Shared owner-path functions from sdd-pr.py next to the script, or None."""
    for n in ("sdd-pr.py", "sdd_pr.py"):
        p = os.path.join(HERE, n)
        if os.path.exists(p):
            try:
                spec = importlib.util.spec_from_file_location("sdd_pr_shared", p)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                return mod
            except Exception as e:
                print("sdd-pr.py not loaded: %s" % e)
                return None
    return None


def plan_run(main, wt, *names):
    """`sdd-worktree.py plan`, with names its `texts` of them, with the timeout, its output as text."""
    sub = "texts" if names else "plan"
    try:
        r = call([sys.executable, worktree_script(), sub, main, wt, *names], name="sdd-worktree.py " + sub)
    except Timeout as t:
        raise ValueError("transport plan: %s" % t)
    return subprocess.CompletedProcess(r.args, r.returncode, r.stdout.decode("utf-8", "replace"),
                                       r.stderr.decode("utf-8", "replace"))


def owner_wait(pr, main, wt, branch):
    """(code, message): 1 when a check fails, 8 on owner paths, else (0, '')."""
    try:
        r = call(["git", "-C", main, "diff", "--name-only", "-z", "--no-renames", "HEAD..." + branch],
                 name="git diff HEAD..." + branch)
    except Timeout as t:
        return 1, "not merged: diff: %s" % t
    if r.returncode:
        return 1, "not merged: diff: " + r.stderr.decode("utf-8", "replace").strip()
    files = [f for f in r.stdout.decode("utf-8", "replace").split("\0") if f]

    def head(path="AGENTS.md"):  # the default: an older sdd-pr.py next to the script
        r = git(main, "ls-tree", "-z", branch, "--", path)
        if r.returncode == 0 and not r.stdout:  # the branch has none
            return None
        if r.returncode == 0 and not r.stdout.startswith("100"):
            return pr.NOT_A_FILE
        r = r if r.returncode else git(main, "show", branch + ":" + path)
        if r.returncode:
            raise ValueError("head %s: %s" % (pr.shown(path), r.stderr.strip()))
        return r.stdout
    try:
        hits = pr.owner_paths(main, files, wt, head, lambda *x: plan_run(main, wt, *x))
    except (OSError, ValueError, AttributeError) as e:  # AttributeError: an older sdd-pr.py next to the script
        return 1, "not merged: %s" % e
    if hits:
        return 8, "not merged: waits for the owner: " + ", ".join(hits)
    return 0, ""


def wt_run(sub, main, wt):
    try:
        code, out = run([sys.executable, worktree_script(), sub, main, wt])
    except Timeout as t:
        code, out = 1, str(t)
    if out.strip():
        print(out.rstrip("\n"))
    return code, out


def rollback(main, wt, prev):
    """reset --keep to the commit before merge, then undo the transfer. Returns the error text or ''."""
    r = git(main, "reset", "--keep", prev)
    if r.returncode:
        return "reset: " + r.stderr.strip()
    try:
        code, out = run([sys.executable, worktree_script(), "undo", main, wt])
    except Timeout as t:
        code, out = 1, str(t)
    if code:
        return "undo: " + out.strip()
    return ""


def stuck(main, err):
    print("merged %s, rollback failed: %s" % (git(main, "rev-parse", "HEAD").stdout.strip(), err))
    return 1


def run_check(cmd, main):
    """A check timeout is a red check: code 1 and the timeout line as its output."""
    try:
        return run(cmd, main, True)
    except Timeout as t:
        return 1, str(t)


def overwritten(main, branch):
    """Untracked files of MAIN that the branch adds, edits or retypes: (paths, error text). Git treats an ignored file as
    expendable, so such a merge (a branch cut before an ignore line that touches an archived file) overwrites MAIN's
    copy, and `merge --abort` or the rollback reset deletes it, whatever its content."""
    base = git(main, "merge-base", "HEAD", branch)
    if base.returncode:
        return [], "merge-base: " + base.stderr.strip()
    return untracked_written(main, base.stdout.strip(), branch)


def written_over(repo, written, untracked, fold):
    """The untracked entries (git's own list, ignored files, links and nested repositories as `sub/` included) that
    writing the paths deletes: the same path, an entry where a written path needs a directory, an entry inside a
    directory a path turns into a file; fold compares case-insensitively, as a case-insensitive disk does."""
    key = str.lower if fold else str
    names, under = {}, {}
    for u in untracked:
        k = key(u.rstrip("/"))
        names.setdefault(k, u)
        parts = k.split("/")
        for n in range(1, len(parts)):
            under.setdefault("/".join(parts[:n]), []).append(u)
    hits = []
    for w in written:
        parts = key(w).split("/")
        for n in range(1, len(parts) + 1):
            u = names.get("/".join(parts[:n]))
            if u and (not u.endswith("/") or n == len(parts) or inside(repo, w, n)):
                hits.append(u)
        hits += under.get(key(w), [])
    return list(dict.fromkeys(hits))


def inside(repo, path, n):
    """A path under a nested repository (its first n parts) writes over a file there: the path itself, or an inner part
    that is a file or a link where the path needs a directory. git lists none of a nested repository's files."""
    parts = path.split("/")
    for m in range(n + 1, len(parts) + 1):
        full = os.path.join(repo, *parts[:m])
        if m < len(parts) and os.path.isdir(full) and not os.path.islink(full):
            continue
        return os.path.lexists(full)
    return False


def untracked_written(repo, old, new):
    """Untracked entries of repo the move from commit old to new deletes: (paths, error text)."""
    out = []
    for args in (("diff", "--name-only", "-z", "--no-renames", "--diff-filter=d", old, new), ("ls-files", "-z", "--others")):
        r = git(repo, *args)
        if r.returncode:
            return [], "%s: %s" % (args[0], r.stderr.strip() or "code %d" % r.returncode)
        out.append([f for f in r.stdout.split("\0") if f])
    return written_over(repo, out[0], out[1], os.path.lexists(os.path.join(repo, ".GIT"))), ""


def rebase(main, wt, branch, prev):
    """Rebases branch onto prev in a temporary worktree, then moves WORKTREE to the result with `reset --keep`:
    a rebase in WORKTREE would check out prev over its ignored copies (an archive the branch took out of git) and
    replay their removal from its disk. 0 done; 6 a conflict, 1 another failure: the branch and WORKTREE unchanged."""
    r = git(wt, "symbolic-ref", "-q", "HEAD")  # reset --keep moves the branch WORKTREE has checked out
    if r.stdout.strip() != "refs/heads/" + branch:
        print("not merged: rebase: %s is not on %s" % (wt, branch))
        return 1
    tmp = tempfile.mkdtemp(prefix="sdd-rebase-")
    path = os.path.join(tmp, "wt")
    try:
        r = git(main, "worktree", "add", "-q", "--detach", path, branch)
        if not r.returncode:
            r = git(path, "rebase", "-q", prev)
        if r.returncode:
            files = conflicted(path) if os.path.isdir(path) else []
            print("not merged: merge conflict: " + ", ".join(files) if files
                  else "not merged: rebase: " + (r.stderr.strip() or r.stdout.strip()))
            return 6 if files else 1
        new = git(path, "rev-parse", "HEAD").stdout.strip()
    finally:
        git(main, "worktree", "remove", "--force", path)  # its own entry only; an unfinished rebase goes with it
        shutil.rmtree(tmp, ignore_errors=True)
    hit, err = untracked_written(wt, "HEAD", new)  # reset --keep takes an ignored file as expendable
    if err or hit:
        print("not merged: rebase: " + err if err
              else "not merged: rebase would overwrite ignored files in WORKTREE: " + ", ".join(hit))
        return 1
    r = git(wt, "reset", "-q", "--keep", new)  # touches only the files the rebase changed
    if r.returncode:
        print("not merged: rebase: reset: " + "; ".join(r.stderr.strip().splitlines()))
        return 1
    return 0


def merge_branch(main, wt, branch, how, prev):
    """Merges branch into MAIN by delivery.local-merge: 0 merged; 6 a conflict, rolled back; 1 another failure."""
    if how == "squash":  # the title rule of sdd-pr.py land, over the branch's own commits only
        r = git(main, "log", "-1", "--first-parent", "--no-merges", "--diff-filter=ACDMRTB", "--format=%s",
                prev + ".." + branch)
        if r.returncode:
            print("not merged: log: " + r.stderr.strip())
            return 1
        title = r.stdout.strip()
        if not title:
            print("not merged: merge: no title in the last own commit of the branch")
            return 1
        r = git(main, "merge", "-q", "--squash", branch)
        if not r.returncode:
            r = git(main, "commit", "-q", "-m", title)
    elif how == "rebase":
        code = rebase(main, wt, branch, prev)
        if code:
            return code
        r = git(main, "merge", "-q", "--ff-only", branch)
    else:
        r = git(main, "merge", "-q", "--no-ff", "--no-edit", branch)
    if not r.returncode:
        return 0
    files = conflicted(main)
    if files and how == "merge":
        git(main, "merge", "--abort")
        print("not merged: merge conflict: " + ", ".join(files))
        return 6
    # a squash conflict (no MERGE_HEAD to abort) or any other failure, a timeout or a hook included: back to prev from
    # whatever git left (a commit, a staged tree, MERGE_HEAD); MAIN was clean before the merge, nothing transported yet
    git(main, "merge", "--quit")
    r2 = git(main, "reset", "--merge", prev)
    print("not merged: merge conflict: " + ", ".join(files) if files
          else "not merged: merge: " + (r.stderr.strip() or r.stdout.strip()))
    if r2.returncode:
        return stuck(main, "reset: " + r2.stderr.strip())
    return 6 if files else 1


def land_local(main, wt, cid, checks):
    main, wt = os.path.abspath(main), os.path.abspath(wt)
    pr = load_pr()
    if pr is None:
        print("not merged: no sdd-pr.py next to the script")
        return 1
    try:
        values = pr.read_settings(main)
        human, how = values["delivery.merge-by"][0] == "human", values["delivery.local-merge"][0]
        branch = values["delivery.branch-prefix"][0] + cid
        SETTING[0] = int(values["dispatch.check-timeout"][0])
    except (OSError, ValueError, KeyError) as e:  # KeyError: an older sdd-pr.py next to the script
        print("not merged: settings: %s" % e)
        return 1
    if human:  # a person merges the branch; it and the worktree stay
        print("not merged: %s: branch %s" % (pr.HUMAN, branch))
        return 8
    r = git(main, "status", "--porcelain", "-z", "--untracked-files=no")
    if r.returncode:
        print("not merged: status: " + r.stderr.strip())
        return 1
    # -z: names whole and unquoted; a rename or copy entry is followed by its source name as one more field
    dirty, entries = [], iter(r.stdout.split("\0"))
    for e in entries:
        if e:
            dirty.append(e[3:])
            if e[0] in "RC":
                next(entries, None)
    if dirty:
        print("not merged: main folder not clean: " + ", ".join(dirty))
        return 2
    code, msg = owner_wait(pr, main, wt, branch)
    if code:
        print(msg)
        return code
    r = git(main, "rev-parse", "HEAD")
    if r.returncode:
        print("not merged: rev-parse: " + r.stderr.strip())
        return 1
    prev = r.stdout.strip()
    over, err = overwritten(main, branch)
    if err:
        print("not merged: " + err)
        return 1
    if over:
        print("not merged: merge would overwrite untracked files: " + ", ".join(over))
        return 6
    before = pr.agents_text(main)
    code = merge_branch(main, wt, branch, how, prev)
    if code:
        return code
    try:  # again after the merge: its text may give a setting neither side has, or widen what the transfer carries
        hits = pr.agents_hits(main, before, pr.agents_text(main)) or pr.transfer_hits(main, wt, lambda *x: plan_run(main, wt, *x))
        why = ""
    except (OSError, ValueError) as e:
        hits, why = [], str(e)
    if hits or why:
        r = git(main, "reset", "--keep", prev)  # nothing is transported yet
        print("not merged: " + (why or "waits for the owner: " + ", ".join(hits)))
        return stuck(main, "reset: " + r.stderr.strip()) if r.returncode else 1 if why else 8
    code, out = wt_run("transport", main, wt)
    if code:
        if code == 3:
            m = re.search(r"conflict, MAIN not changed: (.*)", out)
            reason, rc = "not merged: transport conflict: " + (m.group(1).strip() if m else ""), 6
            r = git(main, "reset", "--keep", prev)  # on conflict transport did not change MAIN
            err = "reset: " + r.stderr.strip() if r.returncode else ""
        else:
            reason, rc = "not merged: transport: " + out.strip(), 1
            err = rollback(main, wt, prev)
        print(reason)
        if err:
            return stuck(main, err)
        return rc
    try:
        vcmd, why = validate_cmd(main), NOT_FOUND
    except Timeout as t:
        vcmd, why = None, str(t)
    if vcmd is None:
        err = rollback(main, wt, prev)
        print("not merged: " + why)
        return stuck(main, err) if err else 1
    for cmd in checks + [vcmd]:
        code, out = run_check(cmd, main)
        if not code:
            continue
        err = rollback(main, wt, prev)
        if err:
            print("check red: " + cmd)
            for l in tail(out, 20):
                print("    " + l)
            return stuck(main, err)
        code2, out2 = run_check(cmd, main)
        if code2:
            print("main red: " + cmd)
            lines = tail(out2, 20)
            rc = 4
        else:
            print("not merged: check red with the change: " + cmd)
            lines = tail(out, 20)
            rc = 3
        for l in lines:
            print("    " + l)
        return rc
    r = git(main, "rev-parse", "HEAD")
    if r.returncode:
        print("merged, not cleaned: rev-parse: " + r.stderr.strip())
        return 1
    h = r.stdout.strip()
    code, out = wt_run("remove", main, wt)
    if code:
        print("merged %s, not cleaned: remove: %s" % (h, out.strip()))
        return 1
    flag = "-d" if how == "merge" else "-D"  # a squashed branch is not merged by hash; rebase deletes the same way
    r = git(main, "branch", flag, branch)
    if r.returncode:
        print("merged %s, not cleaned: branch %s: %s" % (h, flag, r.stderr.strip()))
        return 1
    print("merged " + h)
    return 0


def main(argv):
    if len(argv) == 2 and argv[0] == "accept":
        return accept(argv[1])
    if len(argv) >= 4 and argv[0] == "land-local":
        rest, checks, i = argv[4:], [], 0
        while i < len(rest):
            if rest[i] != "--check" or i + 1 >= len(rest):
                break
            checks.append(rest[i + 1])
            i += 2
        else:
            return land_local(argv[1], argv[2], argv[3], checks)
    print(USAGE, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
