#!/usr/bin/env python3
"""Live scenario of change fix-delta-open-fence: `solo-sdd` as a command on temporary projects.

1. An unclosed code fence in a delta, another artifact or a main spec is refused by `validate` with its file and line,
   and by `archive`, no file changes; `validate --all` names a main spec once; a closed fence passes and archives.
2. `import openspec` neither copies nor counts a change folder without a Markdown file and names it as left out.
Run from the repository root: python3 tests/stands/open-fence.py. The folders are removed; the last line is the summary."""
import pathlib, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
BARE = {"PATH": "/usr/bin:/bin", "PYTHONPATH": str(ROOT), "PYTHONDONTWRITEBYTECODE": "1"}
REQ = "### Requirement: %s\nThe system SHALL work.\n\n#### Scenario: S\n- **WHEN** a\n- **THEN** b\n"
MAIN = "# foo\n\n## Purpose\n\nFoo.\n\n## Requirements\n\n" + REQ % "Y"
ADD = "## ADDED Requirements\n\n" + REQ % "X"
MODIFY = "## MODIFIED Requirements\n\n" + REQ % "Y"
CHANGE = {
    "proposal.md": "## Why\n\nA reason.\n\n## What Changes\n\n- A change.\n\n## Impact\n\n`foo.py`.\n\n## Out of Scope\n\n- `x`.\n\n"
                   "## Depends On\n\nnone\n\n## Source\n\n\"Do it\" (the owner).\n",
    "verification.md": "## Live Scenario\n\nRun it.\n\n## Needs\n\nnone\n\n## Fallback\n\nnone\n\n## Result\n\nRan.\n",
    "tasks.md": "## 1. Code\n\n- [x] 1.1 Code\n\n## 2. Acceptance\n\n- [ ] 2.1 Live\n- [ ] 2.2 Archive\n",
    "specs/foo/spec.md": ADD}
results = []


def check(name, good, detail):
    results.append(good)
    print("%s %s: %s" % ("ok" if good else "FAILED", name, detail))


def put(root, rel, text):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def cli(root, *args):
    p = subprocess.run([sys.executable, "-m", "solo_sdd", *args], cwd=root, env=BARE, capture_output=True, text=True,
                       stdin=subprocess.DEVNULL, timeout=60)
    return p.returncode, p.stdout


def files(root):
    return {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}


def project(root, main=MAIN, **over):
    put(root, "solo-sdd/project.md", "Intent: a toy.\n")
    put(root, "solo-sdd/specs/foo/spec.md", main)
    for name, text in dict(CHANGE, **over).items():
        put(root, "solo-sdd/changes/c1/" + name, text)


def refused(name, rel, text, commands, **over):
    """Every command exits 1 with one line of the file, the fence's line and `code fence`; no file changes."""
    with tempfile.TemporaryDirectory() as t:
        root = pathlib.Path(t)
        project(root, **over)
        put(root, rel, text + "\n```\n\n## MODIFIED Requirements\n\n" + REQ % "Y")
        line = "%s: unclosed code fence: line %d" % (rel, text.count("\n") + 2)
        before = files(root)
        for args in commands:
            code, out = cli(root, *args)
            check("%s, %s" % (name, " ".join(args)),
                  code == 1 and out.splitlines().count(line) == 1 and files(root) == before, "exit %d, %s" % (code, line))


ONE, ARCHIVE, ALL = ("validate", "c1"), ("archive", "c1", "--yes"), ("validate", "--all")
for file in CHANGE:
    refused(file, "solo-sdd/changes/c1/" + file, CHANGE[file], (ONE, ARCHIVE, ALL))
refused("a main spec the delta updates", "solo-sdd/specs/foo/spec.md", MAIN, (ONE, ARCHIVE, ALL), **{"specs/foo/spec.md": MODIFY})

for sign, close in (("```", "```"), ("```", "`````"), ("~~~", "~~~~")):
    with tempfile.TemporaryDirectory() as t:
        project(pathlib.Path(t), **{"specs/foo/spec.md": "%s\n%s\n## Code\n%s\n" % (ADD, sign, close)})
        codes = [cli(pathlib.Path(t), *args)[0] for args in (ONE, ARCHIVE, ALL)]
        check("closed %s by %s" % (sign, close), codes == [0, 0, 0], "exits %s" % codes)

with tempfile.TemporaryDirectory() as t:
    root = pathlib.Path(t)
    for rel in ("foo/.openspec.yaml", "foo/CLAIM", "archive/2026-01-01-old/.openspec.yaml"):
        put(root, "openspec/changes/" + rel, "schema: x\n")
    for args in ((), ("--write",)):
        code, out = cli(root, "import", "openspec", *args)
        named = all("left out openspec/changes/%s: " % n in out for n in ("foo", "archive/2026-01-01-old"))
        check(" ".join(("import openspec",) + args), code == 0 and "0 open changes, 0 archived changes" in out and named,
              out.splitlines()[0])
    check("no such folder written", not (root / "solo-sdd/changes").exists() and (root / "openspec/changes/foo/CLAIM").exists(),
          "openspec/ kept")

print("%d of %d checks passed" % (sum(results), len(results)))
sys.exit(not all(results))
