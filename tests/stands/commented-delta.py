#!/usr/bin/env python3
"""Live scenario of change fix-commented-delta: `solo-sdd` as a command on a temporary project.

1. A change whose only requirement stands in an HTML comment is refused by `validate` and `archive`, no file changes.
2. Without the comment signs both pass and `list --specs` counts one requirement more.
3. A delta that modifies a requirement in a comment of the main spec is refused by both, no file changes.
Run from the repository root: python3 tests/stands/commented-delta.py. The folder is removed; the last line is the summary."""
import pathlib, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
BARE = {"PATH": "/usr/bin:/bin", "PYTHONPATH": str(ROOT)}
REQ = "### Requirement: %s\nThe system SHALL work.\n\n#### Scenario: S\n- **WHEN** a\n- **THEN** b\n"
CHANGE = {
    "proposal.md": "## Why\n\nA reason.\n\n## What Changes\n\n- A change.\n\n## Impact\n\n`foo.py`.\n\n## Out of Scope\n\n- `x`.\n\n"
                   "## Depends On\n\nnone\n\n## Source\n\n\"Do it\" (the owner).\n",
    "verification.md": "## Live Scenario\n\nRun it.\n\n## Needs\n\nnone\n\n## Fallback\n\nnone\n\n## Result\n\nRan.\n",
    "tasks.md": "## 1. Code\n\n- [x] 1.1 Code\n\n## 2. Acceptance\n\n- [ ] 2.1 Live\n- [ ] 2.2 Archive\n"}
failed = 0


def check(name, good, detail):
    global failed
    failed += not good
    print("%s %s: %s" % ("ok" if good else "FAILED", name, detail))


with tempfile.TemporaryDirectory() as tmp:
    root = pathlib.Path(tmp)

    def put(rel, text):
        p = root / "solo-sdd" / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def cli(*args):
        p = subprocess.run([sys.executable, "-m", "solo_sdd", *args], cwd=root, env=BARE, capture_output=True, text=True,
                           stdin=subprocess.DEVNULL, timeout=60)
        return p.returncode, p.stdout.strip()

    def files():
        return {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}

    def refused(name, cid, needle):
        before = files()
        for args in (("validate", cid), ("archive", cid, "--yes")):
            code, out = cli(*args)
            check("%s, %s" % (name, args[0]), code == 1 and needle in out and files() == before, "exit %d" % code)

    put("project.md", "Intent: a toy.\n")
    put("specs/foo/spec.md", "# foo\n\n## Purpose\n\nFoo.\n\n## Requirements\n\n%s\n<!--\n%s-->\n" % (REQ % "Y", REQ % "Old"))
    for cid, delta in (("c1", "## ADDED Requirements\n\n<!--\n%s-->\n" % (REQ % "X")),
                       ("c2", "## MODIFIED Requirements\n\n" + REQ % "Old")):
        for name, text in dict(CHANGE, **{"specs/foo/spec.md": delta}).items():
            put("changes/%s/%s" % (cid, name), text)
    refused("commented delta", "c1", "no deltas")
    count = cli("list", "--specs")[1]
    put("changes/c1/specs/foo/spec.md", "## ADDED Requirements\n\n" + REQ % "X")
    codes = [cli("validate", "c1")[0], cli("archive", "c1", "--yes")[0]]
    after = cli("list", "--specs")[1]
    check("plain delta", (codes, count, after) == ([0, 0], "foo 1", "foo 2"), "%s, %s -> %s" % (codes, count, after))
    refused("modifying a commented requirement", "c2", "MODIFIED Old: not in the main spec")

print("commented-delta: %s" % ("%d FAILED" % failed if failed else "all checks passed"))
sys.exit(bool(failed))
