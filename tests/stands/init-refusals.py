#!/usr/bin/env python3
"""Stand of change fix-init-refusals-and-old-keywords: `solo-sdd init` and `solo-sdd config` through the command in
temporary projects, first from the package of the base commit 6fbc3bd, then from this tree. The temporary folder is
removed by the stand."""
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
BASE = "6fbc3bd"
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


def named(r):
    return r.stderr.count("solo-sdd migrate-agents")


with tempfile.TemporaryDirectory(prefix="init-refusals-") as tmp:
    home, base = os.path.join(tmp, "home"), os.path.join(tmp, "base")
    os.makedirs(home)
    files = subprocess.run(["git", "-C", str(REPO), "archive", BASE], check=True, capture_output=True).stdout
    tarfile.open(fileobj=io.BytesIO(files)).extractall(base)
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

for name, good in checks:
    print(("ok   " if good else "FAIL ") + name)
fails = sum(not g for _, g in checks)
print("%d of %d checks passed" % (len(checks) - fails, len(checks)))
sys.exit(1 if fails else 0)
