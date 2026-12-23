"""fix-dispatch-cut-marker stand: `sdd-dispatch.py accept` marks a cut mismatch output and leaves a whole one as is.

Three status blocks in a temporary worktree it creates and removes (no `solo-sdd/` tree, so `accept` runs the stated
`VALIDATE` command): 500 lines, four lines, three lines, each ending with exit 1. One line per case, then `<k> of 3 checks
passed`.
Run from the repository root: python3 tests/stands/dispatch-cut-marker.py [<script>], by default the laid-out
~/.local/bin/sdd-dispatch.py."""
import pathlib
import subprocess
import sys
import tempfile

CUT = "    … earlier lines cut"
ARCH = "changes/archive/2026-12-23-x"
script = sys.argv[1] if len(sys.argv) > 1 else str(pathlib.Path.home() / ".local/bin/sdd-dispatch.py")


def shown(wt, validate):
    """The indented lines after the VALIDATE mismatch line of one accept run."""
    arch = pathlib.Path(wt) / ARCH
    arch.mkdir(parents=True, exist_ok=True)
    (arch / "verification.md").write_text("## Live Scenario\n\n1. Run `echo ok`.\n\n## Needs\n\nnone\n", encoding="utf-8")
    block = pathlib.Path(wt) / "status.txt"
    block.write_text("\n".join(["STATUS: archived", "CHANGE: x", "WORKTREE: " + wt, "VALIDATE: " + validate,
                                "TESTS: true -> exit 0", "LIVE: echo ok -> ok", "ARCHIVE: " + ARCH]) + "\n",
                     encoding="utf-8")
    out = subprocess.run([sys.executable, script, "accept", str(block)], capture_output=True, text=True,
                         stdin=subprocess.DEVNULL, timeout=120).stdout.splitlines()
    at = next((i for i, l in enumerate(out) if l.startswith("VALIDATE:")), None)
    if at is None:
        return []
    lines = []
    for l in out[at + 1:]:
        if not l.startswith("    "):
            break
        lines.append(l)
    return lines


def yes(ok):
    return "yes" if ok else "no"


with tempfile.TemporaryDirectory(prefix="cut-marker-") as wt:
    folder = wt
    long_ = shown(wt, "seq 1 500; exit 1")
    four = shown(wt, "printf 'a\\nb\\nc\\nd\\n'; exit 1")
    short = shown(wt, "printf 'a\\nb\\nc\\n'; exit 1")
results = [
    ("long", [("marker", long_[:1] == [CUT]), ("498-500", long_[1:] == ["    498", "    499", "    500"]),
              ("497", any(l.strip() == "497" for l in long_))], [True, True, False]),
    ("four", [("marker", four[:1] == [CUT]), ("b-d", four[1:] == ["    b", "    c", "    d"]),
              ("a", "    a" in four)], [True, True, False]),
    ("short", [("marker", CUT in short), ("a-c", short == ["    a", "    b", "    c"])], [False, True]),
]
passed = 0
for name, checks, want in results:
    print("%s: %s" % (name, ", ".join("%s %s" % (k, yes(v)) for k, v in checks)))
    passed += [v for _, v in checks] == want
print("folder removed: %s" % yes(not pathlib.Path(folder).exists()))
print("%d of 3 checks passed" % passed)
sys.exit(0 if passed == 3 and not pathlib.Path(folder).exists() else 1)
