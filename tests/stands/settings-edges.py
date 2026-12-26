#!/usr/bin/env python3
"""Live scenario of change fix-settings-command-edges: the four reproductions of the audit on the real command.

In a temporary git repository, each step a separate `python3 -m solo_sdd` process:
1. `config set delivery.base` with a vertical tab in the value: exit 1 naming the key, no traceback, no file.
2. The solo-sdd/ tree in app/ with its own git.ignore: `ignore --write` in app/ writes app/.gitignore, not the root one.
3. solo-sdd/config a dangling symlink: `config set` exits 1 naming the link, its target is not created.
4. An ESC character in a value (a `PR title:` item of AGENTS.md, read as written): `config list`, `get`, `describe` and `list --json` print it escaped.
Run from the repository root: python3 tests/stands/settings-edges.py. The program runs with a temporary HOME, an empty
global git config and no system config; the temporary folder is removed. Last line: the summary.
"""
import os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

with tempfile.TemporaryDirectory() as t:
    t = os.path.realpath(t)
    home, repo = os.path.join(t, "home"), os.path.join(t, "repo")
    app, plain = os.path.join(repo, "app"), os.path.join(t, "plain")
    for folder in (home, repo, os.path.join(app, "solo-sdd", "specs"), os.path.join(plain, "solo-sdd", "specs")):
        os.makedirs(folder)
    globalconfig = os.path.join(t, "gitconfig")
    open(globalconfig, "w").close()
    env = dict(os.environ, HOME=home, GIT_CONFIG_GLOBAL=globalconfig, GIT_CONFIG_NOSYSTEM="1", LC_ALL="C",
               PYTHONPATH=ROOT, PYTHONIOENCODING="utf-8")
    subprocess.run(["git", "-c", "init.defaultBranch=main", "init", "-q", repo], env=env, check=True,
                   stdin=subprocess.DEVNULL)

    def sdd(cwd, *args):
        p = subprocess.run([sys.executable, "-m", "solo_sdd", *args], cwd=cwd, env=env, capture_output=True,
                           encoding="utf-8", stdin=subprocess.DEVNULL, timeout=120)
        return p.returncode, p.stdout + p.stderr

    def write(path, text):
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)

    config, checks = os.path.join(plain, "solo-sdd", "config"), []

    code, out = sdd(plain, "config", "set", "delivery.base", "main\x0bx")
    checks.append(("1 a vertical tab refused, no traceback, no file written", code == 1 and "delivery.base" in out
                   and "line separator" in out and "Traceback" not in out and not os.path.lexists(config), out))

    write(os.path.join(app, "solo-sdd", "config"), "git.ignore: notes/\n")
    code, out = sdd(app, "ignore", "--write")
    made = os.path.join(app, ".gitignore")
    text = open(made, encoding="utf-8").read() if os.path.exists(made) else ""
    checks.append(("2 the tree in app/: its setting read, app/.gitignore written, the root one not", code == 0
                   and text == "# solo-sdd:begin\nnotes/\n# solo-sdd:end\n"
                   and not os.path.lexists(os.path.join(repo, ".gitignore")), out))

    target = os.path.join(t, "outside")
    os.symlink(target, config)
    code, out = sdd(plain, "config", "set", "dispatch.limit", "3")
    checks.append(("3 a dangling symlink refused, its target not created", code == 1
                   and "solo-sdd/config is a symlink" in out and os.path.islink(config) and not os.path.exists(target), out))
    os.unlink(config)

    write(os.path.join(plain, "AGENTS.md"), "## Delivery\n\n- PR title: main\x1bx\n")
    runs = [(sdd(plain, "config", *args), form) for args, form in (
        (["list"], "main\\x1bx"), (["get", "delivery.pr-title"], "main\\x1bx"),
        (["describe", "delivery.pr-title"], "main\\x1bx"), (["list", "--json"], "main\\u001bx"))]
    checks.append(("4 an ESC character printed escaped by list, get, describe and list --json",
                   all(code == 0 and form in out and "\x1b" not in out for (code, out), form in runs),
                   repr([out[-200:] for (_, out), _ in runs])))

    for step, good, why in checks:
        print("%s %s%s" % ("ok    " if good else "FAILED", step, "" if good else ": " + why.strip()[-600:]))
    passed = sum(good for _, good, _ in checks)
    print("settings-edges: %d of %d checks passed" % (passed, len(checks)))
sys.exit(0 if passed == len(checks) else 1)
