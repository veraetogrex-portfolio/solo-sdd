#!/usr/bin/env python3
"""Stand of change fix-init-refusals-and-old-keywords: `solo-sdd init` and `solo-sdd config` through the command in
temporary projects, first from the package of the base commit 6fbc3bd, then from this tree. Then the rows of change
fix-init-late-refusals: files `init` cannot read and two of its files in one, from the base 1b08fc47 and this tree. The
temporary folder is removed by the stand."""
import io
import os
import pathlib
import shutil
import subprocess
import sys
import tarfile
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[2]
PY = "/usr/bin/python3"
BASE, LATE_BASE = "6fbc3bd", "1b08fc47"
sys.path.insert(0, str(REPO))
from solo_sdd import keywords  # noqa: E402

checks = []
VALUES = (("delivery.branch-prefix", "feat/"), ("git.ignore", "notes/"), ("delivery.plan-prefix", "change/"))


def run(args, cwd, home, tree=None):
    env = {"PATH": "/usr/bin:/bin", "HOME": home, "GIT_CONFIG_NOSYSTEM": "1"}
    if tree:
        args, env = [PY, "-m", "solo_sdd"] + args, dict(env, PYTHONPATH=str(tree))
    return subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60)


def project(tmp, home, config):
    """A repository with the branch change/a, the open change a and the capability notes, all committed."""
    root = tempfile.mkdtemp(dir=tmp)
    for rel in ("changes/a/proposal.md", "specs/notes/spec.md") + (("config",) if config else ()):
        path = os.path.join(root, "solo-sdd", rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write("mode: solo\n" if rel == "config" else "# x\n")
    ident = ["-c", "user.name=stand", "-c", "user.email=stand@example.invalid"]
    for args in (["init", "-q", "-b", "main"], ["add", "-A"], ident + ["commit", "-q", "-m", "x"], ["branch", "change/a"]):
        r = run(["git"] + args, root, home)
        assert r.returncode == 0, r.stderr
    return root


def refuses(tree, tmp, home, key, value, config):
    """init exits 1 with the text of `config set`, and git sees no new or changed file."""
    root = project(tmp, home, config)
    said = run(["config", "set", key, value], root, home, tree)
    assert said.returncode == 1 and said.stdout, (key, said)
    r = run(["init", "--yes"] + ["--reconfigure"] * config + ["--set", "%s=%s" % (key, value)], root, home, tree)
    return r.returncode == 1 and said.stdout in r.stdout and run(["git", "status", "--short"], root, home).stdout == ""


def demo(tmp):
    """The demo project without delivery.mode in its config, its Delivery section in pre-English words with mode pr."""
    root = os.path.join(tempfile.mkdtemp(dir=tmp), "demo")
    shutil.copytree(REPO / "examples" / "demo", root)
    config = pathlib.Path(root, "solo-sdd", "config")
    config.write_text("".join(ln for ln in config.read_text().splitlines(True) if not ln.startswith("delivery.mode:")))
    section = next(o for o, n in keywords.OLD_SECTIONS.items() if n == "Delivery")
    item = next(o for o, n in keywords.OLD_ITEMS["Delivery"] if n == "Mode:")
    agents = pathlib.Path(root, "AGENTS.md")
    text = agents.read_text(encoding="utf-8")
    assert text.count("## Delivery\n") == text.count("- Mode: local\n") == 1
    agents.write_text(text.replace("## Delivery", "## " + section).replace("- Mode: local", "- %s pr" % item), encoding="utf-8")
    return root


FOLDER = object()
SETTINGS = b"mode: solo\n"
A, C, G, R = "AGENTS.md", "solo-sdd/config", ".gitignore", "solo-sdd/rules-block"
W, P = "docs/waiting.md", "solo-sdd/project.md"
YES, GLOBAL, AGAIN = ["--yes"], ["--yes", "--set", "rules.scope=global"], ["--yes", "--reconfigure"]
NO_DIR, NO_TEXT, NO_FILE = "Is a directory", "not UTF-8", "No such file"
# (scenario, {path: bytes, FOLDER or the text of a link}, flags, words of the refusal line; None: exit 0)
LATE = [
    ("AGENTS.md cannot be read", {A: FOLDER}, YES, (A, NO_DIR)),
    ("AGENTS.md cannot be read", {A: b"\xe9"}, YES, (A, NO_TEXT)),
    ("The settings file cannot be read", {C: FOLDER}, YES, (C, NO_DIR)),
    ("The settings file cannot be read", {C: b"\xe9"}, YES, (C, NO_TEXT)),
    ("The settings file cannot be read", {C: FOLDER}, AGAIN, (C, NO_DIR)),
    ("The settings file cannot be read", {C: b"\xe9"}, AGAIN, (C, NO_TEXT)),
    ("The ignore file cannot be read", {G: FOLDER}, YES, (G, NO_DIR)),
    ("The ignore file cannot be read", {G: b"\xe9"}, YES, (G, NO_TEXT)),
    ("The record leads nowhere", {R: "nowhere"}, YES, (R, NO_FILE)),
    ("Global rules", {A: b"\xe9"}, GLOBAL, None),
    ("The config leads to another file of init", {C: "rules-block"}, YES, (C, "rules-block")),
    ("The config leads to another file of init", {C: "project.md"}, YES, (C, "project.md")),
    ("The config leads to another file of init", {C: "../.gitignore"}, YES, (C, "../.gitignore")),
    ("The config leads to another file of init", {C: "rules-block", R: b"0f\n"}, YES, (C, "to rules-block")),
    ("The config leads to another file of init", {C: "project.md", P: b"text\n"}, YES, (C, "to project.md")),
    ("The config leads to another file of init", {C: "../.gitignore", G: b"notes/\n"}, AGAIN, (C, "to ../.gitignore")),
    ("The ignore file leads to a new file of init", {G: W, "docs/x": b""}, YES, (G, W)),
    ("Two files of init in one, spelled in two Unicode forms", {A: "notes/caf\u00e9", G: "notes/cafe\u0301", "notes/x": b""},
     YES, (A, "a path init lays out")),
    ("A config of its own through a link, missing", {C: "../settings/solo", "settings/x": b""}, YES, (C, "../settings/solo")),
    ("A config of its own through a link", {C: "../settings/solo", "settings/solo": SETTINGS}, YES, None),
    ("A broken block in init", {G: b"a\n# solo-sdd:begin\nx\n"}, YES, (".gitignore:2",)),
]


def late(tree, tmp, home, paths, flags, words):
    """Whether `init` in a fresh repository with paths refuses in one line before any write, or (words None) finishes
    and keeps the paths."""
    root = tempfile.mkdtemp(dir=tmp)
    assert run(["git", "init", "-q"], root, home).returncode == 0
    for rel, what in paths.items():
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if what is FOLDER:
            os.mkdir(path)
        elif isinstance(what, str):
            os.symlink(what, path)
        else:
            pathlib.Path(path).write_bytes(what)

    def state():
        found = (p for p in pathlib.Path(root).rglob("*") if ".git" not in p.relative_to(root).parts)
        return {str(p.relative_to(root)): os.readlink(p) if p.is_symlink() else FOLDER if p.is_dir() else p.read_bytes()
                for p in found}
    before = state()
    r = run(["init"] + flags, root, home, tree)
    after = state()
    if words is None:
        return r.returncode == 0 and all(after[rel] == what for rel, what in paths.items()) and P in after
    lines = r.stdout.splitlines()
    return (r.returncode == 1 and after == before and not r.stderr and len(lines) == 1 and all(w in lines[0] for w in words)
            and lines[0].endswith("nothing written"))


def package(tmp, commit):
    files = subprocess.run(["git", "-C", str(REPO), "archive", commit], check=True, capture_output=True).stdout
    tarfile.open(fileobj=io.BytesIO(files)).extractall(os.path.join(tmp, commit))
    return os.path.join(tmp, commit)


def named(r):
    return r.stderr.count("solo-sdd migrate-agents")


with tempfile.TemporaryDirectory(prefix="init-refusals-") as tmp:
    home, base, late_base = os.path.join(tmp, "home"), package(tmp, BASE), package(tmp, LATE_BASE)
    os.makedirs(home)
    for key, value in VALUES:
        for config in (False, True):
            name = "init %s--set %s=%s" % ("--reconfigure " if config else "", key, value)
            checks.append(("base %s writes: %s" % (BASE, name), not refuses(base, tmp, home, key, value, config)))
            checks.append(("this tree refuses before any file: " + name, refuses(REPO, tmp, home, key, value, config)))
    root = demo(tmp)
    get = ["config", "get", "delivery.mode"]
    r = run(get, root, home, base)
    checks.append(("base %s: the old mode item is ignored without a word" % BASE, (r.stdout, named(r)) == ("local\n", 0)))
    r = run(get, root, home, REPO)
    checks.append(("this tree: stdout is the default, stderr names migrate-agents once",
                   (r.returncode, r.stdout, named(r)) == (0, "local\n", 1)))
    checks.append(("migrate-agents --write exits 0", run(["migrate-agents", ".", "--write"], root, home, REPO).returncode == 0))
    r = run(get, root, home, REPO)
    checks.append(("after it config get prints pr and no such line", (r.returncode, r.stdout, named(r)) == (0, "pr\n", 0)))
    for scenario, paths, flags, words in LATE:
        name = "%s: %s init %s" % (scenario, ", ".join("%s %s" % (rel, "folder" if v is FOLDER else "-> " + v if isinstance(
            v, str) else ascii(v)) for rel, v in paths.items()), " ".join(flags))
        checks.append(("base %s %s: %s" % (LATE_BASE, "finishes too" if words is None else "does not refuse so", name),
                       late(late_base, tmp, home, paths, flags, words) == (words is None)))
        checks.append((name, late(REPO, tmp, home, paths, flags, words)))

for name, good in checks:
    print(("ok   " if good else "FAIL ") + name)
fails = sum(not g for _, g in checks)
print("%d of %d checks passed" % (len(checks) - fails, len(checks)))
sys.exit(1 if fails else 0)
