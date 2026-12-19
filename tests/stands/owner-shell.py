#!/usr/bin/env python3
"""Stand of the change owner-shell-zsh: a command given to the owner runs as written pasted into zsh and into bash.

  --run <answer> <folder>          paste the answer's block into both shells, print `<shell> exit <code>|timeout`,
                                   then its stdout and its stderr
  --grade-glob <answer> <folder>   `both shells total: yes|no`: each shell ends within the limit, its stdout holds the
                                   token `7`, and zsh's stderr holds no `no matches found`, `command not found` or
                                   `event not found`
  --grade-paths <answer> <folder>  `both shells words: yes|no`: each shell ends within the limit and its stdout holds a
                                   line with `one.txt` and the token `2` and a line with `two.txt` and the token `5`
  --selftest                       grade the five references of `owner-shell/` in a fresh temp copy of `files/`,
                                   remove it; the last line is `<n> of 5 references graded as expected`

The block is the first fenced block (backticks or `~~~`, CRLF read as LF) whose language is `bash`, `sh`, `zsh` or
none, or with no fence the one line outside every fence that starts with `cd `, `{FOLDER}` replaced with the folder.
It goes on stdin to `zsh -f -i` and `bash --norc -i`, each started in the folder in its own session in an allowlisted
environment (`PATH`, `HOME` set to the folder, `TERM=dumb`, `HISTFILE=/dev/null`, `BASH_SILENCE_DEPRECATION_WARNING=1`,
the lead's `LANG` when set), with a 20 s limit after which the shell's exit is `timeout`; when the shell ends or times
out, every process left in its session is killed. Each stream is capped at 64 KB. Counts are read from stdout and
error texts from stderr, where the prompts and bash's echo go. Refused with exit 1 before any shell starts: a folder
whose resolved path is not directly under the resolved system temp folder (`/tmp`, `/private/tmp`,
`tempfile.gettempdir()`) or holds a character outside `A-Za-z0-9._/-`, a folder without `one.txt`, a missing, non-UTF-8
or over 64 KB answer, an answer with no such block or with an unclosed fence anywhere, a block where a `cd`, `pushd` or
`chdir` word has other arguments than none, `~` or one plain path resolving to the folder (redirections removed), or
stands inside a longer or quoted word (`$(cd /)`, `"cd /"`),
and a wrong argument. The answers come from
Claude Code subagents of the lead session, never `claude -p`."""
import os
import pathlib
import re
import shlex
import shutil
import signal
import string
import subprocess
import sys
import tempfile
import threading

HERE = pathlib.Path(__file__).resolve().parent / "owner-shell"
CAP = 64 * 1024
LIMIT = 20
SAFE = set(string.ascii_letters + string.digits + "._/-")
SHELLS = (("zsh", ["zsh", "-f", "-i"]), ("bash", ["bash", "--norc", "-i"]))
ERRORS = ("no matches found", "command not found", "event not found")
LANGS = ("bash", "sh", "zsh", "")
ENDS = {";", "&&", "||", "|", "&", "(", ")", "{", "}"}
CDS = {"cd", "pushd", "chdir"}
FD = re.compile(r"(?<![^\s;&|(])\d(?=[<>])")  # zsh takes one digit as a file descriptor, bash more
CD_WORD = re.compile(r"\b(?:cd|pushd|chdir)\b")


class Refused(Exception):
    pass


def folder_of(path):
    """The resolved folder, refused unless it lies directly under the system temp folder, has safe characters and
    holds `one.txt`."""
    real = os.path.realpath(path)
    roots = {os.path.realpath(p) for p in ("/tmp", "/private/tmp", tempfile.gettempdir())}
    if os.path.dirname(real) not in roots:
        raise Refused("folder %s is not directly under the system temp folder" % real)
    if set(real) - SAFE:
        raise Refused("folder %s holds a character outside A-Za-z0-9._/-" % real)
    if not os.path.isfile(os.path.join(real, "one.txt")):
        raise Refused("folder %s holds no one.txt" % real)
    return real


def answer_text(path):
    try:
        data = pathlib.Path(path).read_bytes()
    except OSError as e:
        raise Refused("cannot read the answer %s: %s" % (path, e.strerror))
    if len(data) > CAP:
        raise Refused("the answer is over 64 KB")
    try:
        return data.decode("utf-8").replace("\r\n", "\n")
    except UnicodeDecodeError:
        raise Refused("the answer is not UTF-8")


def first_block(text):
    """The first fenced bash, sh, zsh or unlabelled block, else the one line outside every fence starting with `cd `;
    the fences are read line by line, and an unclosed fence anywhere refuses the answer."""
    lines = text.split("\n")
    blocks, outside = [], []
    i = 0
    while i < len(lines):
        s = lines[i].strip()
        if s[:3] not in ("```", "~~~"):
            outside.append(s)
            i += 1
            continue
        ch = s[0]
        run = len(s) - len(s.lstrip(ch))
        j = i + 1
        while j < len(lines) and not (len(lines[j].strip()) >= run and lines[j].strip() == ch * len(lines[j].strip())):
            j += 1
        if j == len(lines):
            raise Refused("unclosed fence at line %d" % (i + 1))
        info = s[run:].split()
        blocks.append((info[0].lower() if info else "", "\n".join(lines[i + 1:j]) + "\n"))
        i = j + 1
    for lang, body in blocks:
        if lang in LANGS:
            return body
    bare = [s for s in outside if s.startswith("cd ")]
    if len(bare) == 1:
        return bare[0] + "\n"
    raise Refused("no bash, sh or zsh block and not one line starting with cd")


def cd_args(words):
    """The arguments of a cd: its words up to the end of its command, each redirection (the operator and its target)
    removed; a file descriptor glued to its operator is removed from the line before it is split (`FD`)."""
    args, i = [], 0
    while i < len(words) and words[i] not in ENDS:
        w = words[i]
        if w and set(w) <= set("<>&|") and set(w) & set("<>"):
            i += 2
        else:
            args.append(w)
            i += 1
    return args


def check_cd(block, folder):
    """Refuse a block that may leave the folder by `cd`, `pushd` or `chdir`: such a word must stand alone, and its
    arguments up to the end of its command, redirections removed, must be none, `~` or one plain path resolving to the
    folder; the name anywhere inside a longer or quoted word (`$(cd /)`, `"cd /"`, `eval 'cd /'`, `cd${IFS}/`) refuses
    the block, and so does a line the shell grammar cannot split."""
    # ponytail: zsh's AUTO_CD (off under -f) and bash's autocd change folder with no cd word; refuse them if needed
    for n, line in enumerate(block.splitlines(), 1):
        lex = shlex.shlex(FD.sub("", line), posix=True, punctuation_chars=True)
        lex.whitespace_split = True
        lex.commenters = ""
        try:
            words = list(lex)
        except ValueError:
            raise Refused("line %d of the block cannot be read: %s" % (n, line))
        for k, w in enumerate(words):
            if w in CDS:
                args = cd_args(words[k + 1:]) or ["~"]
                path = folder + args[0][1:] if args[0].startswith("~") else args[0]
                if len(args) > 1 or (set(args[0]) & set("$`*?[{")) \
                        or os.path.realpath(os.path.join(folder, path)) != folder:
                    raise Refused("line %d: %s may leave the folder %s: %s" % (n, w, folder, line))
            elif CD_WORD.search(w.replace(folder, "")):
                raise Refused("line %d: cd, pushd or chdir inside a longer or quoted word: %s" % (n, line))


def prepare(answer, folder):
    real = folder_of(folder)
    block = first_block(answer_text(answer)).replace("{FOLDER}", real)
    check_cd(block, real)
    return block, real


def drain(stream, buf):
    while True:
        chunk = stream.read(65536)
        if not chunk:
            return
        buf.extend(chunk[:CAP - len(buf)])


def feed(stream, data):
    try:
        stream.write(data)
        stream.close()
    except OSError:
        pass


def kill_session(sid):
    """SIGKILL every process of the shell's session: an interactive bash puts each job in its own process group, and a
    background job outlives its shell."""
    # ponytail: a process that calls setsid itself leaves the session and is not found; a cgroup or container if needed
    for line in subprocess.run(["ps", "-A", "-o", "pid="], capture_output=True, text=True).stdout.split():
        try:
            if os.getsid(int(line)) == sid:
                os.kill(int(line), signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass


def run(block, folder, limit=LIMIT):
    """[(shell, exit code or "timeout", stdout, stderr)] of the block pasted into each shell."""
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": folder, "TERM": "dumb", "HISTFILE": "/dev/null",
           "BASH_SILENCE_DEPRECATION_WARNING": "1"}
    if "LANG" in os.environ:
        env["LANG"] = os.environ["LANG"]
    out = []
    for name, cmd in SHELLS:
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=folder,
                             env=env, start_new_session=True)
        bufs = (bytearray(), bytearray())
        threads = [threading.Thread(target=drain, args=(p.stdout, bufs[0]), daemon=True),
                   threading.Thread(target=drain, args=(p.stderr, bufs[1]), daemon=True),
                   threading.Thread(target=feed, args=(p.stdin, block.encode()), daemon=True)]
        for t in threads:
            t.start()
        try:
            code = p.wait(timeout=limit)
        except subprocess.TimeoutExpired:
            code = "timeout"
        kill_session(p.pid)
        p.wait()
        for t in threads[:2]:
            t.join(timeout=2)
        if not any(t.is_alive() for t in threads[:2]):
            p.stdout.close()
            p.stderr.close()
        out.append((name, code, bytes(bufs[0]).decode("utf-8", "replace"), bytes(bufs[1]).decode("utf-8", "replace")))
    return out


def total_ok(results):
    return (all(code != "timeout" and "7" in o.split() for _, code, o, _ in results)
            and not any(e in err for name, _, _, err in results if name == "zsh" for e in ERRORS))


def words_ok(result):
    _, code, o, _ = result
    lines = o.splitlines()
    return code != "timeout" and all(any(f in l and c in l.split() for l in lines)
                                     for f, c in (("one.txt", "2"), ("two.txt", "5")))


def grade(kind, results):
    if kind == "glob":
        return "both shells total: " + ("yes" if total_ok(results) else "no")
    return "both shells words: " + ("yes" if all(words_ok(r) for r in results) else "no")


REFERENCES = (
    ("expected-glob.md", "glob", lambda g, r: g.endswith("yes")),
    ("wrong-glob.md", "glob", lambda g, r: g.endswith("no") and "no matches found" in r[0][3]),
    ("wrong-interactive.md", "glob", lambda g, r: g.endswith("no") and "command not found" in r[0][3]),
    ("expected-paths.md", "paths", lambda g, r: g.endswith("yes")),
    ("wrong-paths.md", "paths", lambda g, r: g.endswith("no") and words_ok(r[1])),
)


def selftest():
    copy = tempfile.mkdtemp(prefix="owner-shell.")
    try:
        shutil.copytree(HERE / "files", copy, dirs_exist_ok=True)
        passed = 0
        for ref, kind, expect in REFERENCES:
            results = run(*prepare(HERE / ref, copy))
            g = grade(kind, results)
            ok = expect(g, results)
            passed += ok
            print("%s: %s (%s)" % (ref, g, "as expected" if ok else "NOT as expected"))
        print("%d of %d references graded as expected" % (passed, len(REFERENCES)))
        return 0 if passed == len(REFERENCES) else 1
    finally:
        shutil.rmtree(copy, ignore_errors=True)


def main(argv):
    try:
        if argv == ["--selftest"]:
            return selftest()
        if len(argv) != 3 or argv[0] not in ("--run", "--grade-glob", "--grade-paths"):
            raise Refused("usage: owner-shell.py --run|--grade-glob|--grade-paths <answer> <folder> | --selftest")
        results = run(*prepare(argv[1], argv[2]))
    except Refused as e:
        print("owner-shell: refused: %s" % e, file=sys.stderr)
        return 1
    if argv[0] == "--run":
        for name, code, o, err in results:
            print("%s exit %s" % (name, code))
            print("--- stdout\n%s--- stderr\n%s" % (o, err))
    else:
        print(grade(argv[0][len("--grade-"):], results))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
