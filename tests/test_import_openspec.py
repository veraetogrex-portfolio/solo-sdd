#!/usr/bin/env python3
"""solo-sdd import openspec on toy openspec/ trees in temporary folders."""
import contextlib, io, os, pathlib, re, shutil, subprocess, sys, tempfile, time, unittest
import marks
from unittest import mock

from hypothesis import HealthCheck, assume, given, settings, strategies as st

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from solo_sdd import import_openspec as io_  # noqa: E402

CONFIG = """schema: solo

context: |
  Language: en.
  Mode: prod
  Intent: a toy project
  for tests.

operations:
  apply:
    guidance:
      - one
"""
PROPOSAL = "# Proposal\n\n## Why\n\nA reason.\n\n## Capabilities\n\n### New Capabilities\n\n## Impact\n\n`x.py`.\n"


def snapshot(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(pathlib.Path(root).rglob("*")) if p.is_file()}


def toy(root, specs=3, open_=2, archived=5):
    """An openspec/ tree with the given counts; returns the root."""
    o = pathlib.Path(root) / "openspec"
    files = {"config.yaml": CONFIG}
    for i in range(specs):
        files["specs/cap%d/spec.md" % i] = "# cap%d Specification\n\nbody \xe9 %d\n" % (i, i)
    for i in range(open_):
        files["changes/c%d/proposal.md" % i] = PROPOSAL
        files["changes/c%d/tasks.md" % i] = "## 1. Acceptance\n\n- [ ] 1.1 x\n"
        files["changes/c%d/.openspec.yaml" % i] = "schema: solo\ncreated: 2026-11-09\n"
    for i in range(archived):
        files["changes/archive/2026-01-0%d-a%d/proposal.md" % (i % 9 + 1, i)] = PROPOSAL
        files["changes/archive/2026-01-0%d-a%d/.openspec.yaml" % (i % 9 + 1, i)] = "schema: solo\n"
    for rel, text in files.items():
        (o / rel).parent.mkdir(parents=True, exist_ok=True)
        (o / rel).write_text(text, encoding="utf-8")
    return pathlib.Path(root)


def run(root, *args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = io_.main(["openspec", str(root), *args])
    return code, out.getvalue()


class Tmp(unittest.TestCase):
    def setUp(self):
        self.umask = os.umask(0)
        os.umask(self.umask)
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()


class ImportPlanAndWrite(Tmp):
    def test_plan_only(self):
        toy(self.root)
        before = snapshot(self.root)
        code, out = run(self.root)
        self.assertEqual(code, 0)
        self.assertIn("3 specs, 2 open changes, 5 archived changes", out)
        self.assertIn("create solo-sdd/specs/cap0/spec.md", out)
        self.assertEqual(snapshot(self.root), before)

    def test_write(self):
        toy(self.root)
        before = snapshot(self.root / "openspec")
        code, out = run(self.root, "--write")
        self.assertEqual(code, 0, out)
        self.assertEqual(snapshot(self.root / "openspec"), before)
        got = snapshot(self.root / "solo-sdd")
        for rel, data in before.items():
            if rel.startswith(("specs/", "changes/")) and not rel.endswith(".openspec.yaml"):
                self.assertEqual(got[rel], data, rel)
        self.assertFalse([r for r in got if r.endswith(".openspec.yaml")])
        self.assertEqual(len([r for r in got if r.startswith("specs/")]), 3)
        self.assertEqual(len({r.split("/")[2] for r in got if r.startswith("changes/archive/")}), 5)
        self.assertIn("created solo-sdd/changes/c1/tasks.md", out)
        self.assertIn("delete openspec/", out.strip().splitlines()[-1])
        self.assertFalse([p for p in self.root.iterdir() if p.name.startswith(".solo-sdd.import")])
        self.assertEqual((self.root / "solo-sdd").stat().st_mode & 0o777, 0o777 & ~self.umask)

    def test_a_folder_without_markdown_is_left_out(self):
        """The scenarios Only the marker file and An archived folder without text."""
        for marks_ in ((".openspec.yaml",), (".openspec.yaml", "CLAIM"), (".openspec.yaml", "WAITING")):
            with self.subTest(marks_), tempfile.TemporaryDirectory() as t:
                root = toy(t, 0, 0, 0)
                for folder in ("foo", "archive/2026-01-01-foo\x1b\n"):
                    for name in marks_:
                        p = root / "openspec/changes" / folder / name
                        p.parent.mkdir(parents=True, exist_ok=True)
                        p.write_text("x\n")
                before = snapshot(root / "openspec")
                for args in ((), ("--write",)):
                    code, out = run(root, *args)
                    self.assertEqual(code, 0, out)
                    self.assertIn("0 open changes, 0 archived changes, 1 files", out)
                    self.assertIn("left out openspec/changes/foo: ", out)
                    self.assertIn("left out openspec/changes/archive/2026-01-01-foo\\x1b\\x0a: ", out)
                    self.assertNotIn("solo-sdd/changes", out)
                self.assertEqual(list(snapshot(root / "solo-sdd")), ["project.md"])
                self.assertEqual(snapshot(root / "openspec"), before)

    def test_a_folder_with_a_nested_markdown_file_is_counted(self):
        toy(self.root, 0, 0, 0)
        for name in ("foo/specs/a/spec.md", "foo/CLAIM", "foobar/x.txt"):
            (self.root / "openspec/changes" / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / "openspec/changes" / name).write_text("x\n")
        code, out = run(self.root)
        self.assertIn("1 open changes", out)
        self.assertIn("create solo-sdd/changes/foo/CLAIM", out)
        self.assertNotIn("create solo-sdd/changes/foobar", out)

    def test_unrelated_hidden_folder_kept(self):
        toy(self.root)
        (self.root / ".solo-sdd.import").mkdir()
        (self.root / ".solo-sdd.import/keep.txt").write_text("mine\n")
        self.assertEqual(run(self.root, "--write")[0], 0)
        self.assertEqual((self.root / ".solo-sdd.import/keep.txt").read_text(), "mine\n")

    def test_linked_folder_refused(self):
        toy(self.root)
        (self.root / "elsewhere").mkdir()
        (self.root / "elsewhere/spec.md").write_text("x\n")
        (self.root / "openspec/specs/linked").symlink_to(self.root / "elsewhere")
        for args in ((), ("--write",)):
            code, out = run(self.root, *args)
            self.assertEqual(code, 1)
            self.assertIn("linked folder not supported", out)
            self.assertIn("openspec/specs/linked", out)
            self.assertFalse((self.root / "solo-sdd").exists())

    @unittest.skipIf(os.geteuid() == 0, "root reads any folder")
    def test_unreadable_folder_refused(self):
        toy(self.root)
        locked = self.root / "openspec/changes/c1"
        locked.chmod(0)
        try:
            code, out = run(self.root, "--write")
        finally:
            locked.chmod(0o755)
        self.assertEqual(code, 1)
        self.assertIn("cannot read", out)
        self.assertFalse((self.root / "solo-sdd").exists())

    def test_interrupt_leaves_no_temporary_folder(self):
        toy(self.root)
        with mock.patch.object(io_.os, "rename", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                run(self.root, "--write")
        self.assertEqual([p.name for p in self.root.iterdir()], ["openspec"])

    def test_not_utf8_config(self):
        toy(self.root)
        (self.root / "openspec/config.yaml").write_bytes(b"context: \xff\n")
        code, out = run(self.root, "--write")
        self.assertEqual(code, 1)
        self.assertIn("cannot read", out)
        self.assertFalse((self.root / "solo-sdd").exists())

    def test_empty_solo_sdd_folder_is_absent(self):
        toy(self.root)
        (self.root / "solo-sdd").mkdir()
        self.assertEqual(run(self.root, "--write")[0], 0)
        self.assertTrue((self.root / "solo-sdd/project.md").is_file())

    def test_cli(self):
        toy(self.root)
        r = subprocess.run([sys.executable, "-m", "solo_sdd", "import", "openspec", str(self.root)], cwd=REPO,
                           capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("plan only", r.stdout)
        help_ = subprocess.run([sys.executable, "-m", "solo_sdd"], cwd=REPO, capture_output=True, text=True,
                               stdin=subprocess.DEVNULL, timeout=60).stdout
        self.assertIn("import openspec [folder] [--write]", help_)
        self.assertEqual(io_.main(["spec-kit"]), None)
        self.assertEqual(io_.main(["openspec", "--force"]), None)


# From the YAML 1.2 specification (examples 7.4-7.12, 8.1-8.22) and the forms of the requirement.
FORMS = [
    ("context:\n  one\n  two\n\n  three # note\nschema: solo\n", "one two\nthree"),
    ("context: 1st non-empty\n\n   2nd non-empty \n  \t3rd non-empty\n", "1st non-empty\n2nd non-empty 3rd non-empty"),
    ("context: ' 1st non-empty\n\n   2nd non-empty \n  \t3rd non-empty '\n", " 1st non-empty\n2nd non-empty 3rd non-empty "),
    ('context: " 1st non-empty\n\n   2nd non-empty \n  \t3rd non-empty "\n', " 1st non-empty\n2nd non-empty 3rd non-empty "),
    ('context: "folded \n  to a space,\t\n   \n  to a line feed, or \t\\\n   \\ \tnon-content"',
     "folded to a space,\nto a line feed, or \t \tnon-content"),
    ("context: 'here''s to \"quotes\"'  # note\n", "here's to \"quotes\""),
    ('context: "\\x41 \\u00e9 \\U0001F600 \\ud83d\\ude00 \\/ \\" \\n b\\ \n  c"', "A \xe9 \U0001f600 \U0001f600 / \" \n b  c"),
    ('"context": "a: b # c"\n', "a: b # c"), ("'context' : a#b:c\n", "a#b:c"),
    ("context: |\n  # Head\n\n    code\n  \ttext\n# note\nschema: solo\n", "# Head\n\n  code\n\ttext"),
    ("context: |2-  # note\n   one\n  two\n", " one\ntwo"), ("context:\n  |\n   one\n", "one"),
    ("context: >\n\n  folded\n  line\n\n  next\n  line\n    * bullet\n\n    * list\n    * lines\n\n  last\n  line\n",
     "\nfolded line\nnext line\n  * bullet\n\n  * list\n  * lines\n\nlast line"),
    ("%YAML 1.2\n---\n  schema: x\n  context: one\n   two\n  z: 1\n---\ncontext: other\n", "one two"),
    ("--- # note\ncontext: |\n  a\n", "a"), ("context: a\n? rules\n: x\n", "a"),
    ("context: one\r  two\r", "one two"), ("context: 5\n", "5")]
UNREAD = [
    "context:\n  - a\n", "context:\n- a\n", "context:\n- a: b\n", "context: [a, b]\n", "context: {a: b}\n", "context:\n  a: b\n",
    "context: a: b\n", "context: &x text\n", "context: *x\n", "context: !!str text\n", 'context: "a\n', "context: 'a\n  b\nz: 1\n",
    'context: "a" b\n', 'context: "\\q"\n', 'context: "\\ud800"\n', 'context: "\\U00110000"\n', "context: a\0b\n",
    "context: a\x1b[2J\n", "context: a\x7f\n", "context: a\ncontext: b\n", "{context: a}\n", '{\n "context": "a"}\n',
    "--- {context: a}\n", "? context\n: a\n", "&x context: a\n", "context: |\n\ta\n", "context: |\n   a\n  b\n", "context: |x\n  a\n",
    "context: a\nb\n", "context: a # c\n  b\n", "context: `a`\n"]


class ImportProjectFiles(Tmp):
    def test_context_and_language(self):
        toy(self.root)
        run(self.root, "--write")
        text = (self.root / "solo-sdd/project.md").read_text()
        self.assertEqual(text, "# Project\n\nLanguage: en\nMode: prod\n\nIntent: a toy project\nfor tests.\n")

    def test_no_config(self):
        toy(self.root)
        (self.root / "openspec/config.yaml").unlink()
        run(self.root, "--write")
        self.assertEqual((self.root / "solo-sdd/project.md").read_text(), "# Project\n\n")

    def test_one_line_context(self):
        self.assertEqual(io_.project_text('context: "Mode: demo"\n'), "# Project\n\nMode: demo\n")

    def test_forms_of_the_context(self):
        for config, want in FORMS:
            with self.subTest(config=config):
                self.assertEqual(io_.context(config), want)

    def test_byte_order_mark(self):
        toy(self.root)
        (self.root / "openspec/config.yaml").write_bytes(b'\xef\xbb\xbf"context":\r\n  one\r\n  two\r\n\r\n  three\r\n')
        self.assertEqual(run(self.root, "--write")[0], 0)
        self.assertEqual((self.root / "solo-sdd/project.md").read_bytes(), b"# Project\n\none two\nthree\n")

    def test_keys_in_a_folded_text(self):
        for config in ("context: >\n  Language: en\n  Mode: prod\n  one\n  two\n",
                       'context: "Language: en\n  Mode: prod\n  one\n  two"\n',
                       "context: '\n  Language: en.\n\n  Mode: prod\n  one\n  two'\n"):
            with self.subTest(config=config):
                self.assertEqual(io_.project_text(config), "# Project\n\nLanguage: en\nMode: prod\n\none two\n")

    def test_a_context_the_import_cannot_read(self):
        for config in UNREAD:
            with self.subTest(config=config), tempfile.TemporaryDirectory() as d:
                root = toy(d, 1, 0, 0)
                (root / "openspec/config.yaml").write_text(config, encoding="utf-8")
                for args in ((), ("--write",)):
                    code, out = run(root, *args)
                    self.assertEqual(code, 1, out)
                    self.assertIn("openspec/config.yaml: context: ", out)
                    self.assertEqual(len(out.splitlines()), 1)
                    self.assertFalse((root / "solo-sdd").exists())

    def test_no_context(self):
        for config in ("", "# context: x\n", "schema: solo\n", "context:\n", "context: # later\nschema: solo\n", "context: null\n",
                       "context: Null", "context: NULL\n", "context:\n  ~\n", "rules:\n- context\n", "{schema: x, rules: [context]}\n",
                       "? rules # context\n: x\n", "a:\n  context: x\n"):
            with self.subTest(config=config):
                self.assertEqual(io_.project_text(config), "# Project\n\n")

    def test_long_values_are_read_in_linear_time(self):
        n = 1_000_000
        start = time.process_time()
        for config, want in (("context: " + "x" * n, "x" * n), ('context: "' + "x" * n + '"', "x" * n),
                             ("context: 'a" + " " * n + "b'", "a" + " " * n + "b"), ("context: a" + " " * n, "a"),
                             ('context: "' + "\\\\" * n + '"', "\\" * n), ("context:\n" + "\n" * n + "  a", "a"),
                             ("context: >\n" + "  a\n" * (n // 4), "a " * (n // 4 - 1) + "a")):
            self.assertTrue(io_.context(config) == want, config[:20])
        for config in ('context: "' + "x" * n, "context: '" + "''" * n, 'context: "' + "\\" * (n + 1)):
            with self.assertRaises(ValueError):
                io_.context(config)
        self.assertTrue(io_.project_text("context: 'Mode: a" + " " * n + "b'").endswith("b\n"))
        self.assertLess(time.process_time() - start, 30)

    def test_analyze(self):
        toy(self.root)
        (self.root / "openspec/analyze.md").write_bytes(b"# checks\r\n- one\n")
        run(self.root, "--write")
        self.assertEqual((self.root / "solo-sdd/analyze.md").read_bytes(), b"# checks\r\n- one\n")

    def test_change_without_specs(self):
        toy(self.root)
        (self.root / "openspec/changes/c0/.openspec.yaml").write_text("schema: solo\nskip_specs: true\n")
        code, out = run(self.root, "--write")
        text = (self.root / "solo-sdd/changes/c0/proposal.md").read_text()
        self.assertIn("## Capabilities\n\nSpecs: none\n\n### New Capabilities", text)
        self.assertEqual((self.root / "solo-sdd/changes/c1/proposal.md").read_text(), PROPOSAL)
        self.assertIn("Specs: none added to solo-sdd/changes/c0/proposal.md", out)

    def test_specs_none_section_added_or_kept(self):
        self.assertEqual(io_.mark_specs_none("# P\n\n## Why\n\nx\n"), "# P\n\n## Why\n\nx\n\n## Capabilities\n\nSpecs: none\n")
        done = "## Capabilities\n\nSpecs: none\n"
        self.assertEqual(io_.mark_specs_none(done), done)
        self.assertEqual(io_.mark_specs_none("## Capabilities\r\n\r\n## Impact\r\n"),
                         "## Capabilities\r\n\r\nSpecs: none\r\n\r\n## Impact\r\n")
        self.assertEqual(io_.mark_specs_none("## Why\r\nx\n## Capabilities\n\n## Impact\r\n"),
                         "## Why\r\nx\n## Capabilities\n\nSpecs: none\n\n## Impact\r\n")

    def test_skip_specs_forms(self):
        for text in ("skip_specs: true\n", "skip_specs: 'true'  # no deltas\n", "meta:\n  skip_specs: True\n"):
            self.assertTrue(io_.SKIP_SPECS.search(text), text)
        for text in ("skip_specs: false\n", "skip_specs: trueish\n"):
            self.assertFalse(io_.SKIP_SPECS.search(text), text)

    def test_claim_and_waiting_kept(self):
        toy(self.root)
        (self.root / "openspec/changes/c0/CLAIM").write_text("claude 2026-11-09 session=x\n")
        (self.root / "openspec/changes/c1/WAITING").write_text("keys\n")
        run(self.root, "--write")
        self.assertEqual((self.root / "solo-sdd/changes/c0/CLAIM").read_text(), "claude 2026-11-09 session=x\n")
        self.assertEqual((self.root / "solo-sdd/changes/c1/WAITING").read_text(), "keys\n")


LINES = st.lists(st.text(st.sampled_from("ab \t'\"\\\\#:-|>&{%.\xe9\U0001f600"), max_size=8), min_size=1, max_size=5)


def written(form, lines):
    """(config.yaml value, the text it stands for) of the drawn lines, or None where the form cannot hold them."""
    if form in ("|", ">"):
        lines = [l.rstrip() for l in lines]
        while lines and not lines[-1]:
            lines.pop()
        if not lines or not lines[0] or form == ">" and any(l[:1] in (" ", "\t") for l in lines):
            return None
        body = ("\n\n" if form == ">" else "\n").join(lines)  # a break of a folded block is written as two
        if form == ">":
            body = re.sub("\n+", lambda m: "\n" * (len(m.group()) // 2 + 1), body)
        return "%s2\n%s" % (form, "\n".join("  " + l if l else "" for l in body.split("\n"))), "\n".join(lines)
    text = "\n".join(lines)
    if form == '"':  # each break is an escape, then an escaped break and a \\-guarded first character of the next line
        guarded = text.replace("\\", "\\\\").replace('"', '\\"').replace("\n ", "\n\\ ").replace("\n\t", "\n\\t")
        return '"%s"' % guarded.replace("\n", "\\n\\\n  "), text
    lines = [l.strip(" \t") for l in lines]
    if not all(lines) or form == "" and (re.match(r"['\"&{%|>#]|[-:]( |\t|$)", lines[0]) or any(
            re.search(r"(^|[ \t])#|:([ \t]|$)", l) for l in lines)):
        return None
    body = "\n\n  ".join(lines)
    return (body if form == "" else "'%s'" % body.replace("'", "''")), "\n".join(lines)


def read_back(form, lines, key, end):
    """The property: the text a form stands for is the text the import reads."""
    got = written(form, lines)
    if got is None:
        return False
    config = ("schema: solo\n%s: %s\nrules: x\n" % (key, got[0])).replace("\n", end)
    assert io_.context(config) == got[1], (config, got[1])
    return True


class ImportProjectFilesProperty(unittest.TestCase):
    @settings(max_examples=400, deadline=None, suppress_health_check=[HealthCheck.filter_too_much])
    @given(st.sampled_from(["|", ">", '"', "'", ""]), LINES, st.sampled_from(["context", '"context"', "'context'"]),
           st.sampled_from(["\n", "\r\n"]))
    def test_import_project_files(self, form, lines, key, end):
        assume(read_back(form, lines, key, end))

    def test_mutation_dropping_a_form_fails(self):
        for form, name in (("|", "block"), (">", "fold"), ('"', "quoted"), ("'", "quoted"), ("", "fold")):
            with self.subTest(form=form), mock.patch.object(io_, name, lambda *a: ""):
                with self.assertRaises(AssertionError):
                    read_back(form, ["ab", "b"], "context", "\n")


class LinksInTheImportedTreeRefused(Tmp):
    def refused(self, *names, writes=((), ("--write",))):
        """Every run exits 1 with one line that names one of names, prints no outside text and changes nothing."""
        before = tree(self.root)
        for args in writes:
            code, out = run(self.root, *args)
            self.assertEqual((code, len(out.splitlines())), (1, 1), out)
            self.assertTrue(any("%s is a symlink to " % n in out for n in names), out)
            self.assertNotIn("SECRET", out)
            self.assertEqual(tree(self.root), before)
        return out

    def replace(self, rel, target):
        p = self.root / rel
        if p.is_dir():
            shutil.rmtree(p)
        else:
            p.unlink(missing_ok=True)
        p.symlink_to(target)

    def test_places_and_targets(self):
        with tempfile.TemporaryDirectory() as away:
            pathlib.Path(away, "f").write_text("SECRET\n")
            for rel in ("openspec", "openspec/changes", "openspec/specs", "openspec/config.yaml", "openspec/analyze.md",
                        "openspec/specs/cap0/spec.md", "openspec/changes/c0/tasks.md", "openspec/changes/c0/.openspec.yaml", "solo-sdd"):
                for target in (away, away + "/f", "/nowhere/x", pathlib.Path(rel).name):
                    with self.subTest(rel=rel, target=target), tempfile.TemporaryDirectory() as d:
                        self.root = toy(d)
                        self.replace(rel, target)
                        self.refused(rel)

    def test_link_to_an_ignored_file_of_the_project(self):
        toy(self.root)
        (self.root / ".env").write_text("KEY=SECRET\n")
        self.replace("openspec/changes/c0/tasks.md", "../../../.env")
        self.refused("openspec/changes/c0/tasks.md")

    def test_target_with_control_characters(self):
        toy(self.root)
        self.replace("openspec/analyze.md", "a\x1b[2J\nb")
        self.assertIn("a\\x1b[2J\\x0ab", self.refused("openspec/analyze.md"))

    def test_target_that_cannot_be_read(self):
        toy(self.root)
        self.replace("openspec/analyze.md", "x" * 300)
        self.assertIn("x" * 300, self.refused("openspec/analyze.md"))

    def test_link_the_import_does_not_read(self):
        toy(self.root)
        (self.root / "openspec/AGENTS.md").symlink_to("../AGENTS.md")
        self.assertEqual(run(self.root, "--write")[0], 0)

    def test_project_under_a_linked_folder(self):
        toy(self.root / "real")
        (self.root / "way").symlink_to("real")
        self.assertEqual(run(self.root / "way", "--write")[0], 0)
        self.assertTrue((self.root / "real/solo-sdd/project.md").is_file())

    def test_link_before_the_difference(self):
        toy(self.root)
        run(self.root, "--write")
        (self.root / "solo-sdd/specs/cap0/spec.md").write_text("mine\n")
        self.replace("solo-sdd/specs/cap1/spec.md", "/nowhere")
        self.refused("solo-sdd/specs/cap1/spec.md")
        self.replace("openspec/specs/cap1/spec.md", "/nowhere")
        self.refused("openspec/specs/cap1/spec.md")


def tree(root):
    """{path: link target, bytes or None for a folder} under root, no link followed."""
    out = {}
    for d, dirs, names in os.walk(root):
        for p in (pathlib.Path(d, n) for n in dirs + names):
            out[p.relative_to(root).as_posix()] = os.readlink(p) if p.is_symlink() else p.read_bytes() if p.is_file() else None
    return out


def link_refused(d, place, target):
    """The property: a link at any place of either tree, wherever it leads, is refused and nothing changes."""
    root = toy(pathlib.Path(d) / "p", 1, 1, 1)
    (root / "openspec/analyze.md").write_text("x\n")
    assert run(root, "--write")[0] == 0
    (root.parent / "out").mkdir()
    for p in (root.parent / "out/f", root / ".env"):
        p.write_text("SECRET\n")
    places = [r for r in tree(root) if r.startswith(("openspec", "solo-sdd"))]
    rel = places[place % len(places)]
    p = root / rel
    shutil.rmtree(p) if p.is_dir() else p.unlink()
    p.symlink_to({"in": root / ".env", "out": root.parent / "out/f", "folder": root.parent / "out", "missing": "no", "loop": p.name}[target])
    before = tree(root)
    code, out = run(root, "--write")
    assert code == 1 and "%s is a symlink to " % rel in out and "SECRET" not in out, (rel, target, out)
    assert tree(root) == before


class LinksInTheImportedTreeRefusedProperty(unittest.TestCase):
    @marks.slow
    @settings(max_examples=100, deadline=None)
    @given(st.integers(0, 99), st.sampled_from(["in", "out", "folder", "missing", "loop"]))
    def test_links_in_the_imported_tree_refused(self, place, target):
        with tempfile.TemporaryDirectory() as d:
            link_refused(d, place, target)

    def test_mutation_unchecked_read_fails(self):
        real = io_.settings.link_refusal
        for skipped in ("openspec/analyze.md", "openspec/config.yaml", "openspec/specs/cap0/spec.md"):
            with mock.patch.object(io_.settings, "link_refusal", lambda r, rel, what: None if rel == skipped else real(r, rel, what)):
                with self.subTest(skipped=skipped), self.assertRaises(AssertionError):
                    for place in range(30):
                        with tempfile.TemporaryDirectory() as d:
                            link_refused(d, place, "in")


class ImportIsIdempotentAndSafe(Tmp):
    def test_repeat(self):
        toy(self.root)
        run(self.root, "--write")
        before = snapshot(self.root)
        code, out = run(self.root, "--write")
        self.assertEqual((code, snapshot(self.root)), (0, before))
        self.assertIn("nothing to import", out)

    def test_foreign_content(self):
        toy(self.root)
        p = self.root / "solo-sdd/specs/cap0/spec.md"
        p.parent.mkdir(parents=True)
        p.write_text("mine\n")
        before = snapshot(self.root)
        for args in ((), ("--write",)):
            code, out = run(self.root, *args)
            self.assertEqual(code, 1)
            self.assertIn("at solo-sdd/specs/cap0/spec.md;", out)
            self.assertEqual(snapshot(self.root), before)

    def test_changed_file_named(self):
        toy(self.root)
        run(self.root, "--write")
        (self.root / "solo-sdd/specs/cap0/spec.md").write_text("mine\n")
        before = snapshot(self.root)
        code, out = run(self.root, "--write")
        self.assertEqual(code, 1)
        self.assertIn("solo-sdd/specs/cap0/spec.md", out)
        self.assertEqual(snapshot(self.root), before)

    def test_extra_file_refused(self):
        toy(self.root)
        run(self.root, "--write")
        (self.root / "solo-sdd/changes/new/proposal.md").parent.mkdir()
        (self.root / "solo-sdd/changes/new/proposal.md").write_text("x\n")
        before = snapshot(self.root)
        code, out = run(self.root, "--write")
        self.assertEqual(code, 1)
        self.assertIn("solo-sdd/changes/new/proposal.md", out)
        self.assertEqual(snapshot(self.root), before)

    def test_no_tree(self):
        before = snapshot(self.root)
        code, out = run(self.root, "--write")
        self.assertEqual((code, out.strip()), (1, "no openspec/ tree"))
        self.assertEqual(snapshot(self.root), before)


def idempotent(root):
    """The property: after one --write, a second --write exits 0, says so and changes no byte."""
    first = run(root, "--write")[0]
    assert first == 0
    before = snapshot(root)
    code, out = run(root, "--write")
    assert code == 0 and "nothing to import" in out, out
    assert snapshot(root) == before


TREES = st.fixed_dictionaries({
    "specs": st.integers(0, 3), "open": st.integers(0, 3), "archived": st.integers(0, 3),
    "skip": st.booleans(), "claim": st.booleans(), "analyze": st.booleans(), "config": st.booleans(),
    "empty_dest": st.booleans()})


def build(root, t):
    toy(root, t["specs"], t["open"], t["archived"])
    o = pathlib.Path(root) / "openspec"
    if t["open"] and t["skip"]:
        (o / "changes/c0/.openspec.yaml").write_text("skip_specs: true\n")
    if t["open"] and t["claim"]:
        (o / "changes/c0/CLAIM").write_text("claude\n")
    if t["analyze"]:
        (o / "analyze.md").write_text("# a\n")
    if not t["config"]:
        (o / "config.yaml").unlink()
    if t["empty_dest"]:
        (pathlib.Path(root) / "solo-sdd").mkdir()


class ImportIsIdempotentAndSafeProperty(unittest.TestCase):
    @marks.slow
    @settings(max_examples=60, deadline=None)
    @given(TREES)
    def test_import_is_idempotent_and_safe(self, t):
        with tempfile.TemporaryDirectory() as d:
            build(d, t)
            idempotent(pathlib.Path(d))

    def test_mutation_rewriting_project_md_fails(self):
        calls = iter(range(1000))
        real = io_.project_text
        with mock.patch.object(io_, "project_text", lambda c: real(c) + "run %d\n" % next(calls)):
            with tempfile.TemporaryDirectory() as d:
                toy(d)
                with self.assertRaises(AssertionError):
                    idempotent(pathlib.Path(d))


if __name__ == "__main__":
    unittest.main()
