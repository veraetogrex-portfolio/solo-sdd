#!/usr/bin/env python3
"""Stand of change settings-tui: `solo-sdd settings` driven through a pseudo-terminal.

Each row starts `python3 -m solo_sdd settings` of this tree in a temporary git repository prepared by `init --yes`,
on a pseudo-terminal of the row's size, sends keys and reads the screen through a small vt100 emulator (TERM=vt100,
so the escape sequences curses sends stay few) and the config file. The rows run at 120x80 and 40x12, each with and
without NO_COLOR; one more row edits and saves under TERM=xterm-256color and checks only the file.
Prints one PASS or FAIL line per row and `SUMMARY: all rows passed`, exit 1 on a failure.
"""
import fcntl, os, select, shutil, struct, subprocess, sys, tempfile, termios, time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from solo_sdd import settings, settings_ui  # noqa: E402

KEYS = {"up": "\x1bOA", "down": "\x1bOB", "enter": "\r", "esc": "\x1b", "space": " ", "backspace": "\x7f",
        "ctrl-c": "\x03"}
results = []


class Term:
    """The vt100 subset curses uses here: cursor moves, erase, scroll region, index; attributes are ignored."""

    def __init__(self, rows, cols):
        self.buf = ""
        self.resize(rows, cols)

    def resize(self, rows, cols):
        self.rows, self.cols = rows, cols
        self.grid = [[" "] * cols for _ in range(rows)]
        self.y = self.x = 0
        self.top, self.bot, self.saved = 0, rows - 1, (0, 0)

    def text(self):
        return "\n".join("".join(r).rstrip() for r in self.grid)

    def clamp(self):
        self.y = max(0, min(self.rows - 1, self.y))
        self.x = max(0, min(self.cols - 1, self.x))

    def scroll(self, n, top=None):
        top = self.top if top is None else top
        for _ in range(n):
            del self.grid[top]
            self.grid.insert(self.bot, [" "] * self.cols)

    def scroll_down(self, n, top=None):
        top = self.top if top is None else top
        for _ in range(n):
            del self.grid[self.bot]
            self.grid.insert(top, [" "] * self.cols)

    def index(self):
        if self.y == self.bot:
            self.scroll(1)
        elif self.y < self.rows - 1:
            self.y += 1

    def put(self, c):
        if self.x >= self.cols:  # xenl: the wrap happens on the next character
            self.x = 0
            self.index()
        self.grid[self.y][self.x] = c
        self.x += 1

    def csi(self, params, final):
        if params.startswith("?"):
            return
        args = [int(p) if p.isdigit() else 0 for p in params.split(";")] if params else []
        a = args[0] if args else 0
        n = max(1, a)
        row = self.grid[self.y]
        if final in "Hf":
            self.y, self.x = (a or 1) - 1, ((args[1] if len(args) > 1 else 0) or 1) - 1
            self.clamp()
        elif final in "ABCDGd":
            self.y, self.x = {"A": (self.y - n, self.x), "B": (self.y + n, self.x), "C": (self.y, self.x + n),
                              "D": (self.y, min(self.x, self.cols - 1) - n), "G": (self.y, n - 1),
                              "d": (n - 1, self.x)}[final]
            self.clamp()
        elif final == "K":
            x = min(self.x, self.cols)
            span = range(x, self.cols) if a == 0 else range(0, x + 1) if a == 1 else range(self.cols)
            for i in span:
                if i < self.cols:
                    row[i] = " "
        elif final == "J":
            if a == 2:
                self.grid = [[" "] * self.cols for _ in range(self.rows)]
            else:
                self.csi("1" if a == 1 else "", "K")
                for r in (range(self.y + 1, self.rows) if a == 0 else range(0, self.y)):
                    self.grid[r] = [" "] * self.cols
        elif final == "r":
            self.top, self.bot = (a or 1) - 1, ((args[1] if len(args) > 1 else 0) or self.rows) - 1
            self.y = self.x = 0
        elif final in "LM" and self.top <= self.y <= self.bot:
            (self.scroll_down if final == "L" else self.scroll)(n, self.y)
        elif final in "ST":
            (self.scroll if final == "S" else self.scroll_down)(n)
        elif final == "@":
            row[self.x:self.x] = [" "] * n
            del row[self.cols:]
        elif final == "P":
            del row[self.x:self.x + n]
            row.extend([" "] * (self.cols - len(row)))
        elif final == "X":
            for i in range(self.x, min(self.cols, self.x + n)):
                row[i] = " "
        elif final == "b" and self.x > 0:
            for _ in range(n):
                self.put(row[self.x - 1])

    def feed(self, data):
        s, i = self.buf + data, 0
        while i < len(s):
            c = s[i]
            if c == "\x1b":
                if i + 1 >= len(s):
                    break
                d = s[i + 1]
                if d == "[":
                    j = i + 2
                    while j < len(s) and not "\x40" <= s[j] <= "\x7e":
                        j += 1
                    if j >= len(s):
                        break
                    self.csi(s[i + 2:j], s[j])
                    i = j + 1
                    continue
                if d in "()":
                    if i + 2 >= len(s):
                        break
                    i += 3
                    continue
                if d == "M":
                    if self.y == self.top:
                        self.scroll_down(1)
                    elif self.y > 0:
                        self.y -= 1
                elif d in "DE":
                    self.index()
                    if d == "E":
                        self.x = 0
                elif d == "7":
                    self.saved = (self.y, self.x)
                elif d == "8":
                    self.y, self.x = self.saved
                i += 2
                continue
            if c == "\r":
                self.x = 0
            elif c == "\n":
                self.index()
            elif c == "\b":
                self.x = max(0, min(self.x, self.cols) - 1)
            elif c >= " ":
                self.put(c)
            i += 1
        self.buf = s[i:]


class Session:
    def __init__(self, cwd, rows, cols, env=None, args=("settings",)):
        self.master, self.slave = os.openpty()
        self.name = os.ttyname(self.slave)
        self.size(rows, cols)
        self.term = Term(rows, cols)
        full = dict(os.environ, PYTHONPATH=ROOT, TERM="vt100", NCURSES_NO_PADDING="1")
        full.pop("NO_COLOR", None)
        for key, value in (env or {}).items():  # None unsets a variable of this session
            if value is None:
                full.pop(key, None)
            else:
                full[key] = value
        self.proc = subprocess.Popen([sys.executable, "-m", "solo_sdd", *args], cwd=cwd, env=full, stdin=self.slave,
                                     stdout=self.slave, stderr=self.slave, start_new_session=True,
                                     preexec_fn=lambda: fcntl.ioctl(0, termios.TIOCSCTTY, 0))
        self.read(first=True)

    def size(self, rows, cols):
        fcntl.ioctl(self.slave, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))

    def read(self, first=False, quiet=0.25, limit=15):
        end, seen = time.time() + limit, not first
        while time.time() < end:
            ready = select.select([self.master], [], [], quiet if seen else 1)[0]
            if not ready:
                if seen or self.proc.poll() is not None:
                    return
                continue
            try:
                data = os.read(self.master, 65536)
            except OSError:
                return
            seen = True
            self.term.feed(data.decode("utf-8", "replace"))

    def send(self, *keys):
        for k in keys:
            os.write(self.master, KEYS.get(k, k).encode())
            if k == "esc":
                time.sleep(0.1)  # ESCDELAY
        self.read()
        return self.term.text()

    def resize(self, rows, cols):
        self.term.resize(rows, cols)
        self.size(rows, cols)
        self.read()

    def wait(self, timeout=10):
        try:
            return self.proc.wait(timeout)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            return self.proc.wait()

    def close(self):
        if self.proc.poll() is None:
            self.proc.kill()
            self.proc.wait()
        os.close(self.master)
        os.close(self.slave)


def sdd(cwd, *args):
    p = subprocess.run([sys.executable, "-m", "solo_sdd", *args], cwd=cwd, env=dict(os.environ, PYTHONPATH=ROOT),
                       capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120)
    return p.returncode, p.stdout + p.stderr


def project(base, extra=""):
    d = tempfile.mkdtemp(dir=base)
    subprocess.run(["git", "init", "-q", "-b", "main", d], check=True)
    subprocess.run(["git", "-C", d, "config", "maintenance.auto", "false"], check=True)
    assert sdd(d, "init", "--yes")[0] == 0
    for key, value in (("agents", "claude, codex, other"), ("process.review-rounds", "4")):
        assert sdd(d, "config", "set", key, value)[0] == 0
    if extra:
        with open(os.path.join(d, settings.SETTINGS_FILE), "a", encoding="utf-8", newline="") as f:
            f.write(extra)
    return d


def config(d):
    with open(os.path.join(d, settings.SETTINGS_FILE), encoding="utf-8", newline="") as f:
        return f.read()


def row(label, fn):
    try:
        detail = fn()
        good = detail is None
    except Exception as e:  # a stand row reports, the next row runs
        good, detail = False, "%s: %s" % (type(e).__name__, e)
    results.append(good)
    print(("PASS " if good else "FAIL ") + label + ("" if good else ": " + str(detail)[-900:]))


def to(s, key):
    return s.send(*["down"] * settings_ui.KEYS.index(key))


def flat(text):
    """The screen with its line breaks and runs of spaces collapsed: a wrapped footer or message reads whole."""
    return " ".join(text.split())


def need(cond, what, screen=""):
    if not cond:
        raise AssertionError(what + ("\n--- screen ---\n" + screen if screen else ""))


def run_size(base, rows, cols, env, tag):
    big = cols >= 80
    about = {k: settings.ABOUT[k][1] for k in settings_ui.KEYS}

    def opened():
        d = project(base)
        s = Session(d, rows, cols, env)
        try:
            t = s.term.text()
            need("solo-sdd settings" in t and settings_ui.KEYS[0] in t, "title and the first key", t)
            need(about[settings_ui.KEYS[0]][:cols - 2] in t, "the first key's description", t)
            if big:
                need(all(k in t for k in settings_ui.KEYS) and "delivery" in t, "every key and the groups", t)
            t = s.send("down")
            need(about[settings_ui.KEYS[1]][:cols - 2] in t, "Down: the next key's description", t)
            row = settings.describe(settings_ui.KEYS[1], {})
            need("default %s, team default %s" % (row["default"] or "(none)", row["team_default"] or "(same)") in t,
                 "Down: the default and team default", t)
            for word in ("move", "Enter edit", "r reset", "s save", "q quit"):
                need(word in flat(t), "the list footer names " + word, t)
            t = s.send("up")
            need(about[settings_ui.KEYS[0]][:cols - 2] in t, "Up: back to the first key", t)
        finally:
            s.close()

    def edits_and_save():
        d = project(base)
        before = config(d)
        s = Session(d, rows, cols, env)
        try:
            to(s, "delivery.mode")
            t = s.send("enter")
            need("Enter set" in flat(t) and "Esc back" in flat(t), "the pick footer", t)
            t = s.send("down", "enter")
            need("needs a CI workflow"[:cols - 2] in t or "delivery.mode: pr needs"[:cols - 2] in t, "the CI warning", t)
            if big:
                need(any("delivery.mode" in ln and " pr " in ln and "*unsaved" in ln for ln in t.splitlines()),
                     "pr marked unsaved", t)
            s.send(*["up"] * settings_ui.KEYS.index("delivery.mode"))
            to(s, "dispatch.limit")
            t = s.send("enter")
            need("Type a value" in flat(t), "the entry footer", t)
            t = s.send("backspace", "0", "enter")
            need("takes a whole number"[:cols - 20] in t, "the reason for 0", t)
            t = s.send("enter", "backspace", "3", "enter")
            if big:
                need(any("dispatch.limit" in ln and " 3 " in ln and "*unsaved" in ln for ln in t.splitlines()), "3", t)
            s.send(*["up"] * settings_ui.KEYS.index("dispatch.limit"))
            to(s, "agents")
            t = s.send("enter")
            need("Space tick" in flat(t), "the checkbox footer", t)
            t = s.send("down", "space", "enter")
            if big:
                need(any("claude, other" in ln and "*unsaved" in ln for ln in t.splitlines()), "agents", t)
            s.send(*["up"] * settings_ui.KEYS.index("agents"))
            to(s, "process.review-rounds")
            t = s.send("r")
            if big:
                need(any("process.review-rounds" in ln and " 5 " in ln and "[default]" in ln for ln in t.splitlines()),
                     "reset to the default", t)
            t = s.send("s")
            need("Write these 4 keys" in flat(t) and "dispatch.limit: 2 -> 3" in t and "y write" in flat(t),
                 "the confirmation list and its footer", t)
            t = s.send("y")
            need("saved:" in t, "saved", t)
            after = config(d)
            changed = {ln.partition(":")[0].strip() for ln in set(before.splitlines()) ^ set(after.splitlines())}
            need(changed == {"delivery.mode", "dispatch.limit", "agents", "process.review-rounds"},
                 "only the edited lines differ: %s" % sorted(changed))
            listed = sdd(d, "config", "list")[1].splitlines()
            need({"delivery.mode pr file", "dispatch.limit 3 file", "agents claude, other file",
                  "process.review-rounds 5 default"} <= set(listed), "config list: %s" % listed)
            need(s.send("q") is not None and s.wait() == 0, "q leaves with code 0 after save")
        finally:
            s.close()

    def quit_and_ctrl_c():
        d = project(base)
        before = config(d)
        s = Session(d, rows, cols, env)
        try:
            to(s, "dispatch.limit")
            t = s.send("enter", "backspace", "4", "enter", "q")
            need("Unsaved edits" in t and "d discard" in flat(t), "the quit question and its footer", t)
            t = s.send("b")
            need("Enter edit" in flat(t), "back to the list", t)
            s.send("ctrl-c")
            code = s.wait()
            need(code == 130, "Ctrl-C exit code %s" % code)
            fd = os.open(s.name, os.O_RDWR | os.O_NOCTTY)  # the session's descriptors are revoked when it ends
            try:
                lflag = termios.tcgetattr(fd)[3]
            finally:
                os.close(fd)
            need(lflag & termios.ECHO and lflag & termios.ICANON, "the terminal echoes again")
            need(config(d) == before, "Ctrl-C wrote nothing")
        finally:
            s.close()

    def changed_on_disk():
        d = project(base)
        s = Session(d, rows, cols, env)
        try:
            to(s, "dispatch.limit")
            s.send("enter", "backspace", "5", "enter")
            with open(os.path.join(d, settings.SETTINGS_FILE), "a", encoding="utf-8") as f:
                f.write("# another process\n")
            disk = config(d)
            t = s.send("s", "y")
            need("changed on disk"[:cols - 20] in t.replace("\n", " ") or "changed on" in t, "the message", t)
            need(config(d) == disk, "nothing written")
        finally:
            s.close()

    def broken():
        d = project(base)
        with open(os.path.join(d, settings.SETTINGS_FILE), "w", encoding="utf-8") as f:
            f.write("mode: solo\n\n# c\ndelivery.mode pr\n")
        s = Session(d, rows, cols, env)
        try:
            t = s.term.text()
            need("solo-sdd/config:4" in t, "file and line", t)
            s.send("enter", "down", "s")
            need(s.proc.poll() is None and config(d) == "mode: solo\n\n# c\ndelivery.mode pr\n", "nothing edited")
            s.send("q")
            need(s.wait() == 0, "q leaves")
        finally:
            s.close()

    def escaped():
        d = project(base)
        with open(os.path.join(d, "AGENTS.md"), "a", encoding="utf-8") as f:
            f.write("\n## Delivery\n\n- PR title: main\x1bx\n")
        s = Session(d, rows, cols, env)
        try:
            to(s, "delivery.pr-title")
            t = s.term.text()
            need(("main\\x1bx" if big else "main\\x") in t and "\x1b" not in t, "the ESC shown as \\x1b", t)
        finally:
            s.close()

    def overrides():
        d = project(base)
        assert sdd(d, "config", "set", "delivery.mode", "pr")[0] == 0
        with open(os.path.join(d, "AGENTS.md"), "a", encoding="utf-8") as f:
            f.write("\n## Delivery\n\n- Mode: local\n")
        s = Session(d, rows, cols, env)
        try:
            t = to(s, "delivery.mode")
            if big:
                need(any("delivery.mode" in ln and "overrides AGENTS.md: local" in ln for ln in t.splitlines()),
                     "the row mark", t)
            need("overrides the Delivery" in flat(t), "the detail line", t)
        finally:
            s.close()

    for label, fn in (("open, Down, Up", opened), ("AGENTS.md overridden", overrides), ("edit by type, reset, save", edits_and_save),
                      ("quit asks, Ctrl-C", quit_and_ctrl_c), ("changed on disk", changed_on_disk),
                      ("broken file read-only", broken), ("ESC in a value", escaped)):
        row("%dx%d %s: %s" % (cols, rows, tag, label), fn)


def main():
    base = tempfile.mkdtemp(prefix="settings-tui-")
    try:
        for rows, cols in ((80, 120), (12, 40)):  # 80 rows: every key and group on one screen
            for env, tag in (({}, "colour"), ({"NO_COLOR": "1"}, "NO_COLOR")):
                run_size(base, rows, cols, env, tag)

        def small_then_resize():
            s = Session(project(base), 40, 30)
            try:
                need("Terminal too small" in s.term.text(), "the request to enlarge", s.term.text())
                s.resize(24, 80)
                need("mode" in s.term.text() and "Terminal too small" not in s.term.text(), "the list after resize",
                     s.term.text())
            finally:
                s.close()
        row("30 columns, then 80", small_then_resize)

        def refusals():
            d = project(base)
            code, out = sdd(d, "settings")
            need((code, out) == (1, settings_ui.NO_TERMINAL + "\n"), "stdin closed: %s %r" % (code, out))
            s = Session(d, 24, 80, {"TERM": "dumb"})
            need(s.wait() == 1 and settings_ui.NO_TERMINAL in " ".join(s.term.text().split()), "TERM=dumb",
                 s.term.text())
            s.close()
            s = Session(d, 24, 80, {"TERM": "no-such-terminal"})
            need(s.wait() == 1 and settings_ui.NO_TERMINAL in flat(s.term.text()), "an unknown TERM", s.term.text())
            s.close()
            plain = tempfile.mkdtemp(dir=base)
            s = Session(plain, 24, 80, {"HOME": tempfile.mkdtemp(dir=base)})
            need("solo-sdd init" in flat(s.term.text()) and "Machine" in s.term.text(), "no tree: the Machine section",
                 s.term.text())
            s.send("q")
            need(s.wait() == 0, "q leaves the Machine section with 0")
            s.close()
        row("refusals: no terminal, TERM=dumb, an unknown TERM, no tree", refusals)

        def xterm():
            d = project(base)
            s = Session(d, 40, 120, {"TERM": "xterm-256color"})
            try:
                to(s, "dispatch.limit")
                s.send("enter", "backspace", "3", "enter", "s", "y", "q")
                need(s.wait() == 0 and "dispatch.limit: 3" in config(d), "saved under xterm-256color")
            finally:
                s.close()
        row("xterm-256color: edit and save", xterm)

        def delivery_items():
            d = project(base)
            s = Session(d, 40, 120)
            try:
                t = s.term.text()
                need(all(k in t for k in ("delivery.pr-title", "delivery.deploy", "delivery.owner-only")),
                     "the three Delivery keys listed", t)
                to(s, "delivery.pr-title")
                t = s.send("enter")
                need("Type a value" in flat(t), "a text key is a one-line entry", t)
                s.send(*["backspace"] * len("the change name"), *"<id>:", "space", *"<summary>", "enter")
                s.send("down", "enter", "x", "esc", "down", "enter", *"deploy/**", "enter", "s", "y", "q")
                need(s.wait() == 0, "saved and quit")
                text = config(d)
                need("delivery.pr-title: <id>: <summary>" in text and "delivery.owner-only: deploy/**" in text
                     and "delivery.deploy" not in text, "the title and the paths saved, Esc kept the deploy:\n" + text)
                listed = sdd(d, "config", "list")[1].splitlines()
                need({"delivery.pr-title <id>: <summary> file", "delivery.deploy no default",
                      "delivery.owner-only deploy/** file"} <= set(listed), "config list: %s" % listed)
            finally:
                s.close()
        row("Delivery items: the three keys, a text entry, Esc, save", delivery_items)

        def long_entry():
            d = project(base)
            s = Session(d, 24, 80)
            typed = "".join(chr(97 + i % 26) for i in range(150))
            try:
                to(s, "delivery.deploy")
                s.send("enter", *["backspace"] * len("no"))
                t = s.send(*typed)
                entry = [ln.rstrip() for ln in t.splitlines() if ln.startswith("> ")]
                need(entry and entry[0].endswith(typed[-20:] + "_") and len(entry[0]) == 79,
                     "the entry line ends with the last typed characters and _: %r" % entry, t)
                s.send("enter", "s", "y", "q")
                need(s.wait() == 0, "saved and quit")
                code, out = sdd(d, "config", "get", "delivery.deploy")
                need(code == 0 and typed in out.splitlines(), "config get prints all 150 characters: %r" % out)
            finally:
                s.close()
        row("Long text entry: 150 characters on 80 columns show the tail and _, save keeps all", long_entry)

        def ci_wait_keys():
            d = project(base)
            s = Session(d, 80, 120)  # 80 rows: the four process keys before them push draft off a 40-row screen
            keys = ("delivery.ci-timeout", "delivery.ci-stuck", "delivery.ci-no-checks", "delivery.require-ci",
                    "delivery.code-scanning", "delivery.delete-branch", "delivery.draft")
            try:
                t = s.term.text()
                need(all(k in t for k in keys), "the seven CI wait, merge gate and PR shape keys listed", t)
                to(s, "delivery.ci-timeout")
                t = s.send("enter")
                need("Type a value" in flat(t), "a number key is an entry", t)
                s.send(*["backspace"] * len("1200"), *"3600", "enter")
                s.send(*["down"] * (settings_ui.KEYS.index("delivery.require-ci") - settings_ui.KEYS.index("delivery.ci-timeout")))
                t = s.send("enter")
                need("Enter set" in flat(t), "a choice key is a pick", t)
                s.send("down", "enter", "s", "y", "q")
                need(s.wait() == 0, "saved and quit")
                listed = sdd(d, "config", "list")[1].splitlines()
                need({"delivery.ci-timeout 3600 file", "delivery.require-ci off file", "delivery.ci-stuck 300 default",
                      "delivery.code-scanning gate default", "delivery.draft off default"} <= set(listed),
                     "config list: %s" % listed)
            finally:
                s.close()
        row("CI wait settings: the seven keys, a number entry, a pick, save", ci_wait_keys)

        def local_merge_key():
            d = project(base)
            s = Session(d, 40, 120)
            try:
                need("delivery.local-merge" in s.term.text(), "the local merge key listed", s.term.text())
                to(s, "delivery.local-merge")
                t = s.send("enter")
                need("Enter set" in flat(t), "a choice key is a pick", t)
                s.send("down", "enter", "s", "y", "q")
                need(s.wait() == 0, "saved and quit")
                listed = sdd(d, "config", "list")[1].splitlines()
                need({"delivery.local-merge squash file", "delivery.merge squash default"} <= set(listed),
                     "config list: %s" % listed)
            finally:
                s.close()
        row("Local merge method: the key, a pick, save", local_merge_key)

        def branch_prefix_keys():
            d = project(base)
            os.makedirs(os.path.join(d, "solo-sdd", "changes", "a"), exist_ok=True)
            for args in (("commit", "-q", "--allow-empty", "-m", "x"), ("branch", "change/a")):
                subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",
                                "-C", d] + list(args), check=True, capture_output=True, stdin=subprocess.DEVNULL)
            s = Session(d, 80, 120)
            try:
                t = s.term.text()
                need(all(k in t for k in ("delivery.branch-prefix", "delivery.plan-prefix", "commit.light-prefix")),
                     "the three prefix keys listed", t)
                to(s, "delivery.branch-prefix")
                s.send("enter", *["backspace"] * len("change/"), *"feat/")
                t = s.send("enter")
                need("change/a" in flat(t) and "unsaved" not in t, "the leftover branch named, nothing edited", t)
                subprocess.run(["git", "-C", d, "branch", "-D", "change/a"], check=True, capture_output=True,
                               stdin=subprocess.DEVNULL)
                s.send("enter", *["backspace"] * len("change/"), *"feat/", "enter")
                s.send(*["up"] * settings_ui.KEYS.index("delivery.branch-prefix"))
                to(s, "commit.light-prefix")
                s.send("enter", *["backspace"] * len("light:"), *"[quick]", "enter", "s", "y", "q")
                need(s.wait() == 0, "saved and quit")
                listed = sdd(d, "config", "list")[1].splitlines()
                need({"delivery.branch-prefix feat/ file", "commit.light-prefix [quick] file",
                      "delivery.plan-prefix plan/ default"} <= set(listed), "config list: %s" % listed)
            finally:
                s.close()
        row("Branch and commit prefixes: the guard names the branch, then an entry and save", branch_prefix_keys)

        def agent_model_keys():
            d = project(base)
            s = Session(d, 80, 120)
            keys = ("agents.orchestrator-model", "agents.review-model", "agents.lookup-model", "agents.test-model",
                    "agents.dispatcher-effort", "agents.executor")
            try:
                t = s.term.text()
                need(all(k in t for k in keys), "the six agents keys listed", t)
                to(s, "agents.orchestrator-model")
                t = s.send("enter")
                need("Type a value" in flat(t), "a model key is an entry", t)
                s.send(*["backspace"] * len("opus"), *"fable", "enter")
                s.send(*["down"] * (settings_ui.KEYS.index("agents.dispatcher-effort") - settings_ui.KEYS.index("agents.orchestrator-model")))
                t = s.send("enter")
                need("Enter set" in flat(t), "the effort key is a pick", t)
                s.send("down", "enter", "s", "y", "q")
                need(s.wait() == 0, "saved and quit")
                listed = sdd(d, "config", "list")[1].splitlines()
                need({"agents.orchestrator-model fable file", "agents.dispatcher-effort medium file",
                      "agents.lookup-model haiku default", "agents.executor self default"} <= set(listed),
                     "config list: %s" % listed)
            finally:
                s.close()
        row("Subagent model settings: the six keys, a model entry, an effort pick, save", agent_model_keys)

        def change_limit_keys():
            d = project(base)
            s = Session(d, 80, 120)
            keys = ("process.max-tasks", "process.bugfix-max-tasks", "process.requirement-max-chars",
                    "process.audit-every", "process.analyze")
            try:
                t = s.term.text()
                need(all(k in t for k in keys), "the five change limit keys listed", t)
                to(s, "process.max-tasks")
                t = s.send("enter")
                need("Type a value" in flat(t), "a limit key is an entry", t)
                t = s.send(*["backspace"] * len("10"), "2", "enter")
                need("a whole number from 3" in flat(t) and "unsaved" not in t, "a task limit of 2 refused, nothing edited", t)
                s.send("enter", *["backspace"] * len("10"), *"14", "enter")
                s.send(*["down"] * (settings_ui.KEYS.index("process.analyze") - settings_ui.KEYS.index("process.max-tasks")))
                t = s.send("enter")
                need("Enter set" in flat(t), "the analyze key is a pick", t)
                s.send("down", "enter", "s", "y", "q")
                need(s.wait() == 0, "saved and quit")
                listed = sdd(d, "config", "list")[1].splitlines()
                need({"process.max-tasks 14 file", "process.analyze off file", "process.audit-every 5 default",
                      "process.requirement-max-chars 500 default"} <= set(listed), "config list: %s" % listed)
            finally:
                s.close()
        row("Change size limits: the five keys, a refused limit, an entry, a pick, save", change_limit_keys)

        def project_rule_keys():
            d = project(base)  # init --yes writes solo-sdd/project.md with `Mode: prod` and `Language: en`
            assert sdd(d, "config", "set", "project.stage", "demo")[0] == 0
            s = Session(d, 80, 120)
            keys = ("project.stage", "artifacts.language", "lessons.write", "lessons.max-lines")
            try:
                t = s.term.text()
                need(all(k in t for k in keys), "the four project rule keys listed", t)
                need(any("project.stage" in ln and "overrides project.md: prod" in ln for ln in t.splitlines()),
                     "the file value marked over the project.md line", t)
                t = to(s, "project.stage")
                need("overrides the line of solo-sdd/project.md: prod" in flat(t), "the detail names project.md", t)
                s.send("down")  # artifacts.language
                t = s.send("enter")
                need("Type a value" in flat(t), "the language is an entry", t)
                t = s.send(*["backspace"] * len("en"), *"Russian", "enter")
                need("2 or 3 lowercase letters" in flat(t) and "unsaved" not in t, "a language name refused, nothing edited", t)
                s.send("enter", *["backspace"] * len("en"), *"ru", "enter")
                s.send(*["down"] * (settings_ui.KEYS.index("lessons.write") - settings_ui.KEYS.index("artifacts.language")))
                t = s.send("enter")
                need("Enter set" in flat(t), "lessons.write is a pick", t)
                s.send("down", "enter", "s", "y", "q")
                need(s.wait() == 0, "saved and quit")
                listed = sdd(d, "config", "list")[1].splitlines()
                need({"project.stage demo file", "artifacts.language ru file", "lessons.write off file",
                      "lessons.max-lines 20 default"} <= set(listed), "config list: %s" % listed)
            finally:
                s.close()
        row("Project rules: the four keys, the project.md mark, a refused language, an entry, a pick, save", project_rule_keys)

        def ignore_list_key():
            d = project(base)
            s = Session(d, 80, 120)
            old = settings.REGISTRY["git.ignore"][2]
            try:
                t = s.term.text()
                need("git.ignore" in t, "the ignore list key listed", t)
                to(s, "git.ignore")
                t = s.send("enter")
                need("Type a value" in flat(t), "the ignore list is an entry", t)
                t = s.send(*["backspace"] * len(old), *"*.md", "enter")
                need("git.ignore item *.md hides AGENTS.md" in flat(t) and "unsaved" not in t,
                     "a list that hides AGENTS.md refused, nothing edited", t)
                s.send("enter", *["backspace"] * len(old), *".claude/worktrees/, docs/waiting.md", "enter")
                t = s.send("s", "y")
                need("saved: git.ignore; run: solo-sdd ignore --write" in flat(t), "the save names the command", t)
                s.send("q")
                need(s.wait() == 0, "saved and quit")
                listed = sdd(d, "config", "list")[1].splitlines()
                need("git.ignore .claude/worktrees/, docs/waiting.md file" in listed, "config list: %s" % listed)
            finally:
                s.close()
        row("Ignore list setting: a refused item, an entry, save with the hint", ignore_list_key)

        def working_copy_keys():
            d = project(base)
            with open(os.path.join(d, "AGENTS.md"), "a", encoding="utf-8") as f:
                f.write("\n## Working copy\n\n- Shared: `CHANGELOG.md`\n")
            assert sdd(d, "config", "set", "dispatch.shared", "docs/")[0] == 0
            s = Session(d, 80, 120)
            keys = ("dispatch.shared", "dispatch.loopback", "dispatch.check-timeout", "worktree.paths",
                    "worktree.prepare", "worktree.after-refresh", "worktree.links")
            try:
                t = s.term.text()
                need(all(k in t for k in keys), "the seven keys listed", t)
                t = to(s, "dispatch.shared")
                need("overrides the Working copy item of AGENTS.md: CHANGELOG.md" in flat(t), "the detail names the item", t)
                t = s.send("down", "enter")
                need("Enter set" in flat(t), "dispatch.loopback is a pick", t)
                s.send("up", "enter")
                s.send(*["down"] * (settings_ui.KEYS.index("worktree.prepare") - settings_ui.KEYS.index("dispatch.loopback")))
                t = s.send("enter")
                need("Type a value" in flat(t), "the prepare command is an entry", t)
                s.send(*"npm", "space", *"ci", "enter", "s", "y", "q")
                need(s.wait() == 0, "saved and quit")
                listed = sdd(d, "config", "list")[1].splitlines()
                need({"dispatch.loopback on file", "worktree.prepare npm ci file", "dispatch.shared docs/ file",
                      "worktree.links node_modules, .venv default"} <= set(listed), "config list: %s" % listed)
            finally:
                s.close()
        row("Working copy settings: the seven keys, the item mark, a pick, an entry, save", working_copy_keys)

        def stop_hook_keys():
            d = project(base)
            s = Session(d, 80, 120)
            keys = ("hooks.stop.uncommitted", "hooks.stop.unarchived", "hooks.stop.open-pr", "hooks.stop.ui-check",
                    "hooks.auto-claim", "ui.extensions", "ui.widths")
            try:
                t = s.term.text()
                need(all(k in t for k in keys), "the seven keys listed", t)
                to(s, "hooks.stop.ui-check")
                t = s.send("enter")
                need("Enter set" in flat(t), "a gate switch is a pick", t)
                s.send("down", "enter")
                s.send(*["down"] * (settings_ui.KEYS.index("ui.widths") - settings_ui.KEYS.index("hooks.stop.ui-check")))
                t = s.send("enter")
                need("Type a value" in flat(t), "the widths are an entry", t)
                t = s.send(*["backspace"] * len("1280, 390"), *"1280, wide", "enter")
                need("whole numbers from 1" in flat(t), "a width that is not a number refused", t)
                s.send("enter", *["backspace"] * len("1280, 390"), *"1440, 360", "enter", "s", "y", "q")
                need(s.wait() == 0, "saved and quit")
                listed = sdd(d, "config", "list")[1].splitlines()
                need({"hooks.stop.ui-check off file", "ui.widths 1440, 360 file", "hooks.auto-claim on default",
                      "ui.extensions %s default" % settings.REGISTRY["ui.extensions"][2]} <= set(listed),
                     "config list: %s" % listed)
            finally:
                s.close()
        row("Stop gate switches and Interface settings: the seven keys, a pick, a refused width, an entry, save", stop_hook_keys)
    finally:
        shutil.rmtree(base, True)
    print("SUMMARY: all rows passed" if all(results) else "SUMMARY: %d of %d rows failed" % (
        results.count(False), len(results)))
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
