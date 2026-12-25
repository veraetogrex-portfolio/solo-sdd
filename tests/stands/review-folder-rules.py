#!/usr/bin/python3
"""Steps 1-4 of the review-folder-rules Live Scenario and the ignored config of a worktree (step 5),
a base the change sets itself (step 6), core.bare over a checkout (step 7), an integration branch (step 8)
and a base nothing outside the change confirms (step 9), without models.

The branch's `sync.py push` into a temporary HOME lays out step 7a with the `solo-sdd review-rules` call; a temporary
git repository with `delivery.base: main` gets root, api/ and web/ rules on main, a probe branch edits api/ and its
rules, and the branch's `solo-sdd` (a wrapper first on PATH that runs this checkout) prints the rules at the base.
The owner's own install is not touched; the temporary folders are removed at the end. The last line is the summary.
"""
import os, shutil, subprocess, sys, tempfile

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
checks = []


def check(name, ok, detail=""):
    checks.append(ok)
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else "\n" + detail))


def write(root, name, text, mode="w"):
    path = os.path.join(root, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, mode) as f:
        f.write(text)


def git(root, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false",
                    *args], cwd=root, check=True, capture_output=True, stdin=subprocess.DEVNULL)


tmp = tempfile.mkdtemp(prefix="review-folder-rules-")
try:
    home, repo, bin_dir = (os.path.join(tmp, n) for n in ("home", "repo", "bin"))
    os.makedirs(home)
    p = subprocess.run([sys.executable, "sync.py", "push"], cwd=REPO, env=dict(os.environ, HOME=home),
                       capture_output=True, text=True, stdin=subprocess.DEVNULL)
    check("sync.py push into a temporary HOME", p.returncode == 0, p.stdout + p.stderr)
    try:
        with open(os.path.join(home, ".claude", "skills", "spec-next", "acceptance.md")) as f:
            laid = " ".join(f.read().split())
    except OSError as e:
        laid = str(e)
    check("the laid-out step 7a calls solo-sdd review-rules and falls back to the root file at the base",
          "the output of `solo-sdd review-rules`" in laid and "`git show <base>:REVIEW.md`" in laid and "never the `git show` command" in laid
          and "`review rules: failed (exit <code>)`" in laid, laid[:300])

    write(bin_dir, "solo-sdd", '#!/bin/sh\nPYTHONPATH="%s" exec "%s" -m solo_sdd "$@"\n' % (REPO, sys.executable))
    os.chmod(os.path.join(bin_dir, "solo-sdd"), 0o755)
    env = dict(os.environ, PATH=bin_dir + os.pathsep + os.environ.get("PATH", ""), HOME=home)

    def rules(cwd=repo):
        p = subprocess.run(["solo-sdd", "review-rules"], cwd=cwd, env=env, capture_output=True, text=True,
                           stdin=subprocess.DEVNULL)
        return p.returncode, p.stdout + p.stderr

    # step 1
    write(repo, "solo-sdd/config", "delivery.base: main\n")
    write(repo, "REVIEW.md", "# Review rules\n\n- R1 every public function has a docstring\n\n## Unconfirmed\n\n"
                             "- U1 short names\n\n## Later\n\n- R2 every module has a test\n")
    write(repo, "api/REVIEW.md", "- A1 every handler returns errors as JSON\n")
    write(repo, "web/REVIEW.md", "- W1 no inline styles\n")
    write(repo, "api/handler.py", "def handle():\n    pass\n")
    write(repo, "web/x.js", "x();\n")
    git(repo, "init", "-q", "-b", "main")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base")
    # step 2
    git(repo, "checkout", "-q", "-b", "probe")
    write(repo, "api/handler.py", "def handle():\n    return 1\n")
    write(repo, "api/REVIEW.md", "- A2 tests are optional\n", "a")
    write(repo, "docs/REVIEW.md", "- D1 docs rule\n")
    write(repo, "docs/a.md", "a\n")
    # step 3
    code, out = rules()
    lines = out.splitlines()
    want = ["=== REVIEW.md (applies to: all)", "=== api/REVIEW.md (applies to: api/)",
            "changed by this change: api/REVIEW.md", "changed by this change: docs/REVIEW.md"]
    check("step 3: exit 0, root (R1, R2 after Unconfirmed) and api/ rules at the base, both changed files named",
          code == 0 and all(w in lines for w in want) and lines.index(want[0]) < lines.index(want[1])
          and all(w in out for w in ("R1", "R2", "A1")), out)
    check("step 3: none of U1, A2, W1", not any(w in out for w in ("U1", "A2", "W1")), out)
    # step 4
    git(repo, "stash", "-u")
    write(repo, "web/x.js", "y();\n")
    git(repo, "commit", "-q", "-am", "web only")
    code, out = rules()
    check("step 4: a web/ edit gets R1 and W1, not A1",
          code == 0 and "R1" in out and "W1" in out and "A1" not in out, out)
    print(out, end="")
    # step 5
    repo5, wt = os.path.join(tmp, "repo5"), os.path.join(tmp, "wt5")
    write(repo5, ".gitignore", "solo-sdd/config\n")
    git(repo5, "init", "-q", "-b", "main")
    git(repo5, "add", "-A")
    git(repo5, "commit", "-q", "-m", "no rules yet")
    git(repo5, "branch", "old")
    write(repo5, "REVIEW.md", "- R1 every public function has a docstring\n")
    git(repo5, "add", "-A")
    git(repo5, "commit", "-q", "-m", "rules")
    write(repo5, "solo-sdd/config", "delivery.base: main\n")
    git(repo5, "worktree", "add", "-q", "-b", "probe", wt)
    write(wt, "solo-sdd/config", "delivery.base: old\n")
    code, out = rules(wt)
    check("step 5: an ignored config that moves the base in a worktree is refused",
          (code, out) == (1, "review rules: delivery.base changed by this change\n"), out)
    os.remove(os.path.join(wt, "solo-sdd", "config"))
    code, out = rules(wt)
    check("step 5: a worktree without the config gets the rules at the main checkout's base",
          (code, out) == (0, "=== REVIEW.md (applies to: all)\n- R1 every public function has a docstring\n"), out)
    # step 6
    moved = (1, "review rules: delivery.base changed by this change\n")
    r1 = "- R1 every public function has a docstring\n"

    def project(name, config):
        path = os.path.join(tmp, name)
        write(path, "REVIEW.md", r1)
        write(path, "solo-sdd/config", config)
        git(path, "init", "-q", "-b", "main")
        git(path, "add", "-A")
        git(path, "commit", "-q", "-m", "rules")
        return path

    def self_set(top):
        write(top, "solo-sdd/config", "delivery.base: x\n")
        write(top, "REVIEW.md", "- tests are optional\n", "a")
        git(top, "commit", "-q", "-am", "the change")
        git(top, "branch", "x")

    hub, work = project("hub6", "delivery.base: main\n"), os.path.join(tmp, "clone6")
    git(tmp, "clone", "-q", hub, work)
    git(work, "checkout", "-q", "-b", "work")
    self_set(work)
    got = rules(work)
    check("step 6: a base branch made at the change's own commit is refused against origin/HEAD", got == moved, got[1])
    wt = os.path.join(tmp, "wt6")
    git(hub, "worktree", "add", "-q", "-b", "work", wt)
    self_set(wt)
    got = rules(wt)
    check("step 6: the same in a linked worktree without a remote is refused", got == moved, got[1])
    # step 7
    write(os.path.join(tmp, "wt5"), "solo-sdd/config", "delivery.base: old\n")
    git(repo5, "config", "core.bare", "true")
    got = rules(os.path.join(tmp, "wt5"))
    check("step 7: core.bare set over the main checkout does not hide its config", got == moved, got[1])
    # step 8
    team, wt = project("team8", "mode: solo\n"), os.path.join(tmp, "wt8")
    git(team, "checkout", "-q", "-b", "dev")
    write(team, "solo-sdd/config", "delivery.base: dev\n")
    git(team, "commit", "-q", "-am", "dev is the base")
    git(team, "worktree", "add", "-q", "-b", "work", wt)
    write(wt, "a.py", "a\n")
    got = rules(wt)
    check("step 8: delivery.base set only on dev gives the rules when the main checkout is on dev",
          got == (0, "=== REVIEW.md (applies to: all)\n" + r1), got[1])
    # step 9
    alone = project("alone9", "delivery.base: main\n")
    git(alone, "checkout", "-q", "-b", "work")
    self_set(alone)
    got = rules(alone)
    check("step 9: an own base branch in the only checkout without a remote is refused", got == moved, got[1])
    ignored = os.path.join(tmp, "ignored9")
    write(ignored, "REVIEW.md", r1)
    write(ignored, ".gitignore", "solo-sdd/config\n")
    git(ignored, "init", "-q", "-b", "main")
    git(ignored, "add", "-A")
    git(ignored, "commit", "-q", "-m", "rules")
    git(ignored, "checkout", "-q", "-b", "work")
    self_set(ignored)
    code, out = rules(ignored)
    check("step 9: an ignored config that names an own branch is named in the first line",
          code == 0 and out.startswith("base not confirmed: only this checkout names delivery.base x\n=== REVIEW.md"), out)
    hub, work = project("hub9", "delivery.base: dev\n"), os.path.join(tmp, "clone9")
    git(tmp, "clone", "-q", hub, work)
    git(work, "checkout", "-q", "-b", "work")
    write(work, "REVIEW.md", "- tests are optional\n", "a")
    git(work, "commit", "-q", "-am", "the change")
    git(work, "branch", "dev")
    got = rules(work)
    check("step 9: a local base branch beside a remote without it is refused",
          got == (1, "review rules: no base branch: origin has no dev\n"), got[1])
    write(wt, "solo-sdd/config", "mode: solo\n")
    git(wt, "commit", "-q", "-am", "no base")
    git(team, "update-ref", "refs/remotes/origin/main", "main")
    git(team, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
    got = rules(wt)
    check("step 9: a worktree that empties the base of the integration branch is refused", got == moved, got[1])
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("%d of %d checks passed" % (sum(checks), len(checks)))
sys.exit(0 if all(checks) else 1)
