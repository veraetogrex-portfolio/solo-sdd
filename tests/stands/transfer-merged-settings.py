#!/usr/bin/env python3
"""Live scenario of fix-transfer-merged-settings: the real `land-local` (global/sdd_dispatch.py with sdd_pr.py and
sdd_worktree.py) on real git, with an AGENTS.md git ignores. The merge of its two copies, not either copy, gives the setting.
Requirement: Settings of a merged carried AGENTS.md, the scenarios A setting neither copy has, The ignored target of a link,
A merge that keeps the settings, The text cannot be computed and A text conflict, each by `land-local`; `land`, and so
the scenario A PR already merged, is proven by tests/test_sdd_pr.py on a fake gh.
Rows marked `38d53aac` run the scripts of that commit (git show), the ones before the fix: they show the fault.

Usage: python3 tests/stands/transfer-merged-settings.py (from the repository root)
Code 0: every check passed. The stand creates and removes its temporary folder itself."""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = "38d53aac"
SCRIPTS = ("sdd_dispatch.py", "sdd_pr.py", "sdd_worktree.py")
ITEM = "- Prepare: `sh x.sh`\n"
NOTES = "# p\n\n## Working copy\n\ntext\n\n## Notes\n\n" + "".join(f"line {n}\n" for n in range(9))
DROPPED = NOTES.replace("## Notes\n", "")
# git whose merge-file fails, else the real one
NO_MERGE = """#!/bin/sh
case " $* " in *" merge-file "*) echo "fatal: no merge" >&2; exit 128;; esac
exec "%s" "$@"
"""
results = []


def check(name, rows, ok_text):
    """rows: (label, got, want)."""
    bad = [f"{label}: {got!r}, want {want!r}" for label, got, want in rows if got != want]
    results.append(not bad)
    print(f"FAILED {name}: " + "; ".join(bad) if bad else f"ok {name}: {ok_text}")


class Case:
    """The main folder and the worktree of change/c; rel is ignored and holds NOTES at setup, then main and wt."""

    def __init__(self, tmp, name, main, wt, rel="AGENTS.md"):
        self.d = tmp / name.replace(" ", "-")
        self.main, self.wt, self.rel = self.d / "main", self.d / "wt", rel
        (self.d / "bin").mkdir(parents=True)
        self.tool("solo-sdd", "#!/bin/sh\nexit 0\n")  # the validation after the merge
        self.env = dict(os.environ, GIT_AUTHOR_NAME="stand", GIT_AUTHOR_EMAIL="s@s", GIT_COMMITTER_NAME="stand",
                        GIT_COMMITTER_EMAIL="s@s", GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1",
                        PATH=f"{self.d / 'bin'}:{os.environ['PATH']}")
        subprocess.run(["git", "init", "-q", "-b", "main", str(self.main)], check=True, env=self.env)
        self.put(self.main, ".gitignore", f"/{rel}\nsolo-sdd/\n")
        self.put(self.main, "solo-sdd/config", f"worktree.paths: {rel}\ndelivery.merge-by: agent\n")
        self.put(self.main, "solo-sdd/project.md", "# p\n")  # the mark of the solo-sdd/ tree
        self.put(self.main, rel, NOTES)
        if rel != "AGENTS.md":
            (self.main / "AGENTS.md").symlink_to(rel)
        self.g(self.main, "add", "-A")
        self.g(self.main, "commit", "-qm", "init")
        self.g(self.main, "worktree", "add", "-q", "-b", "change/c", str(self.wt))
        subprocess.run([sys.executable, str(ROOT / "global/sdd_worktree.py"), "setup", str(self.main), str(self.wt)],
                       check=True, capture_output=True, env=self.env, stdin=subprocess.DEVNULL)
        self.put(self.wt, "feature.txt", "f\n")
        self.g(self.wt, "add", "-A")
        self.g(self.wt, "commit", "-qm", "change")
        self.put(self.main, rel, main)
        self.put(self.wt, rel, wt)
        self.before = self.state()

    def tool(self, name, text):
        (self.d / "bin" / name).write_text(text)
        (self.d / "bin" / name).chmod(0o755)

    @staticmethod
    def put(base, rel, text):
        (base / rel).parent.mkdir(parents=True, exist_ok=True)
        (base / rel).write_text(text)

    def g(self, cwd, *a):
        return subprocess.run(["git", "-C", str(cwd), *a], check=True, capture_output=True, text=True, env=self.env,
                              stdin=subprocess.DEVNULL).stdout.strip()

    def text(self):
        return (self.main / self.rel).read_text()

    def state(self):
        return self.text(), self.g(self.main, "rev-parse", "main"), self.g(self.main, "status", "--porcelain"), self.wt.exists()

    def land(self, scripts):
        return subprocess.run([sys.executable, str(scripts / "sdd_dispatch.py"), "land-local", str(self.main), str(self.wt), "c"],
                              capture_output=True, text=True, env=self.env, stdin=subprocess.DEVNULL, timeout=120)

    def refused(self, r, code, line):
        """Rows of a refusal: the line, and the main folder and the worktree as they were."""
        said = [x for x in r.stdout.splitlines() if x.startswith("not merged: ")]
        return [("code", r.returncode, code), ("line", [x[:len(line)] for x in said], [line]), ("state", self.state(), self.before)]

    def landed(self, r, text):
        return [("code", r.returncode, 0), ("text", self.text(), text), ("merged", (self.main / "feature.txt").exists(), True)]


def run(tmp):
    new, old, mixed = ROOT / "global", tmp / "base", tmp / "mixed"
    for d in (old, mixed):
        d.mkdir()
    for name in SCRIPTS:
        (old / name).write_bytes(subprocess.run(["git", "-C", str(ROOT), "show", f"{BASE}:global/{name}"], check=True,
                                                capture_output=True).stdout)
        shutil.copy(old / name if name == "sdd_worktree.py" else new / name, mixed / name)

    for name, rel in (("A setting neither copy has", "AGENTS.md"), ("The ignored target of a link", "docs/rules.md")):
        c = Case(tmp, name, NOTES + ITEM, DROPPED, rel)
        r = c.land(new)
        check(name, c.refused(r, 8, f"not merged: waits for the owner: {rel} (worktree.prepare)")
              + [("whole line", r.stdout.strip().endswith(f"{rel} (worktree.prepare)"), True)],
              f"code 8 names {rel} (worktree.prepare), nothing merged, its bytes kept")
        check(f"{name}, {BASE}", c.landed(c.land(old), DROPPED + ITEM), "code 0, the setting carried, the fault")

    c = Case(tmp, "keeps", NOTES + "- more\n", NOTES.replace("text\n", "text\nmore\n"))
    check("A merge that keeps the settings", c.landed(c.land(new), NOTES.replace("text\n", "text\nmore\n") + "- more\n"),
          "code 0, the main copy holds the lines of both")

    c = Case(tmp, "older", NOTES + ITEM, DROPPED)
    check("The text cannot be computed, an older sdd-worktree.py",
          c.refused(c.land(mixed), 1, "not merged: transport texts: usage: "), "code 1, nothing merged")
    c.tool("git", NO_MERGE % shutil.which("git"))
    r = c.land(new)
    (c.d / "bin/git").unlink()
    check("The text cannot be computed, git fails",
          c.refused(r, 1, "not merged: transport plan: error: git merge-file: "), "code 1, nothing merged")

    c = Case(tmp, "conflict", NOTES.replace("line 4", "main"), NOTES.replace("line 4", "wt"))
    check("A text conflict", c.refused(c.land(new), 6, "not merged: transport conflict: AGENTS.md"),
          "code 6, nothing carried")


def main():
    tmp = Path(tempfile.mkdtemp(prefix="transfer-merged-settings-")).resolve()
    try:
        run(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"checks passed: {sum(results)} of {len(results)}")
    return 0 if results and all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
