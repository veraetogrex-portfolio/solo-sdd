"""solo_sdd/settings.py and `solo-sdd config`: the settings file, defaults by mode, the command, the copies in the scripts."""
import contextlib
import io
import json
import os
import re
import resource
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from hypothesis import Phase, given, settings as hsettings, strategies as st

REPO = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, REPO)
from solo_sdd import cli, integrations, keywords, settings  # noqa: E402
import marks

# a test registry entry: no registered key takes a list yet
LISTS = dict(settings.REGISTRY, **{"delivery.branches": ("list", None, "main", None)})


class SettingsFile(unittest.TestCase):
    """Requirements: Settings file; Defaults by mode."""

    def test_list_value(self):
        found = settings.parse_settings("delivery.branches: staging,  main\n", LISTS)
        self.assertEqual(settings.effective(found, LISTS)["delivery.branches"], ("staging, main", "file"))

    def test_comments_and_blank_lines(self):
        text = "# a comment\n\n   # indented comment\ndispatch.limit: 3\n"
        self.assertEqual(settings.parse_settings(text), {"dispatch.limit": "3"})

    def test_broken_line(self):
        text = "# c\n\nmode: solo\ndelivery.mode pr\n"
        with self.assertRaisesRegex(settings.SettingsError, r"^solo-sdd/config:4: not \"key: value\""):
            settings.parse_settings(text)

    def test_unknown_key_and_value(self):
        with self.assertRaisesRegex(settings.SettingsError, r"^solo-sdd/config:1: unknown key colour; known: mode, "):
            settings.parse_settings("colour: red\n")
        with self.assertRaisesRegex(settings.SettingsError, r"^solo-sdd/config:2: delivery.mode takes local, pr"):
            settings.parse_settings("mode: team\ndelivery.mode: cloud\n")
        for bad in ("0", "-1", "two", "", "\u00b2", "\u0663"):
            with self.assertRaises(settings.SettingsError, msg=bad):
                settings.parse_settings("dispatch.limit: %s\n" % bad)
        with self.assertRaisesRegex(settings.SettingsError, "set twice"):
            settings.parse_settings("mode: solo\nmode: team\n")

    def test_mode_defaults(self):
        values = settings.effective({})
        self.assertEqual({k: v for k, (v, src) in values.items() if src != "default"}, {})
        self.assertEqual(values["delivery.mode"], ("local", "default"))
        team = settings.effective(settings.parse_settings("mode: team\n"))
        self.assertEqual(team["delivery.mode"], ("pr", "mode"))
        self.assertEqual(team["delivery.merge"], ("squash", "default"))

    def test_file_wins(self):
        values = settings.effective(settings.parse_settings("mode: team\ndelivery.mode: local\n"))
        self.assertEqual(values["delivery.mode"], ("local", "file"))

    def test_registry_shape(self):
        for key, (kind, allowed, default, team) in settings.REGISTRY.items():
            self.assertIn(kind, ("choice", "exts", "int", "ints", "lang", "list", "model", "names", "paths", "text"), key)
            self.assertEqual(settings.check_value(key, default), default, key)
            if team is not None:
                self.assertEqual(settings.check_value(key, team), team, key)

    def test_integrations_names(self):
        """Requirement: Explicit enablement: the integrations key takes integration names."""
        self.assertEqual(settings.effective({})["integrations"], ("", "default"))
        self.assertEqual(settings.parse_settings("integrations: dup-scan,marker-check \n"),
                         {"integrations": "dup-scan, marker-check"})
        self.assertEqual(settings.parse_settings("integrations:\n"), {"integrations": ""})
        for bad in ("Marker", "-x", "a_b", "a b", "../x", "x, x"):
            with self.assertRaisesRegex(settings.SettingsError, "integrations takes", msg=bad):
                settings.check_value("integrations", bad)

    def test_delivery_branches(self):
        """Requirement: Base branch from settings: delivery.base and delivery.promote."""
        self.assertEqual(settings.effective({})["delivery.base"], ("", "default"))
        self.assertEqual(settings.effective({})["delivery.promote"], ("", "default"))
        found = settings.parse_settings("delivery.base: dev\ndelivery.promote: staging,release/* , main\n")
        self.assertEqual(found, {"delivery.base": "dev", "delivery.promote": "staging, release/*, main"})
        self.assertEqual(settings.parse_settings("delivery.base:\n"), {"delivery.base": ""})
        self.assertEqual(settings.check_value("delivery.base", "feature/x-1.2_y"), "feature/x-1.2_y")
        for key, bad in (("delivery.base", "-c x"), ("delivery.base", "--upload-pack=x"), ("delivery.base", "a b"),
                         ("delivery.base", "+dev"), ("delivery.base", "a:b"), ("delivery.base", "dev..x"),
                         ("delivery.base", "dev~1"), ("delivery.base", "d\\x"),
                         ("delivery.promote", "staging, -main"), ("delivery.promote", "a b, main")):
            with self.assertRaisesRegex(settings.SettingsError, r"branch names \(no spaces", msg=bad):
                settings.check_value(key, bad)
        with self.assertRaisesRegex(settings.SettingsError, r"^mode takes solo, team, not ''"):
            settings.check_value("mode", "")

    def test_merge_by(self):
        """Requirement: Human merge mode: delivery.merge-by is agent alone, human in a team, the file wins."""
        self.assertEqual(settings.effective({})["delivery.merge-by"], ("agent", "default"))
        self.assertEqual(settings.effective(settings.parse_settings("mode: team\n"))["delivery.merge-by"], ("human", "mode"))
        found = settings.parse_settings("mode: team\ndelivery.merge-by: agent\n")
        self.assertEqual(settings.effective(found)["delivery.merge-by"], ("agent", "file"))
        with self.assertRaisesRegex(settings.SettingsError, r"delivery.merge-by takes agent, human, not 'bot'"):
            settings.check_value("delivery.merge-by", "bot")

    def test_ci_wait_merge_gate_pr_shape_keys(self):
        """Requirement: CI wait settings, Merge gate settings, PR shape settings: the seven delivery keys."""
        want = {"delivery.ci-timeout": ("int", None, "1200"), "delivery.ci-stuck": ("int", None, "300"),
                "delivery.ci-no-checks": ("int", None, "180"), "delivery.require-ci": ("choice", ("on", "off"), "on"),
                "delivery.code-scanning": ("choice", ("gate", "warn", "off"), "gate"),
                "delivery.delete-branch": ("choice", ("on", "off"), "on"), "delivery.draft": ("choice", ("on", "off"), "off")}
        for key, (kind, allowed, default) in want.items():
            self.assertEqual(settings.REGISTRY.get(key), (kind, allowed, default, None), key)
            self.assertEqual(settings.describe(key, {})["group"], "delivery", key)
            self.assertEqual(settings.effective({})[key], (default, "default"), key)
        found = settings.parse_settings("delivery.ci-timeout: 3600\ndelivery.code-scanning: warn\n")
        self.assertEqual(settings.effective(found)["delivery.ci-timeout"], ("3600", "file"))
        with self.assertRaisesRegex(settings.SettingsError, r"delivery.code-scanning takes gate, warn, off, not 'on'"):
            settings.check_value("delivery.code-scanning", "on")
        with self.assertRaisesRegex(settings.SettingsError, r"delivery.ci-stuck takes a whole number from 1"):
            settings.check_value("delivery.ci-stuck", "0")

    def test_light_path(self):
        """Requirement: Light path bounds: on and 3 files by default, off and the file limit from the file."""
        values = settings.effective({})
        self.assertEqual(values["process.light-path"], ("on", "default"))
        self.assertEqual(values["process.light-path.max-files"], ("3", "default"))
        found = settings.parse_settings("process.light-path: off\nprocess.light-path.max-files: 5\n")
        self.assertEqual(found, {"process.light-path": "off", "process.light-path.max-files": "5"})
        with self.assertRaisesRegex(settings.SettingsError, r"process.light-path takes on, off, not 'maybe'"):
            settings.check_value("process.light-path", "maybe")
        with self.assertRaises(settings.SettingsError):
            settings.check_value("process.light-path.max-files", "0")
        text = settings.set_text("process.light-path.max-files: 2\n", "process.light-path", "off")
        self.assertEqual(settings.parse_settings(text), {"process.light-path.max-files": "2", "process.light-path": "off"})

    def test_checklist_pattern_keys(self):
        """Requirement: Path checklists: checklist.<name>.paths (globs) and checklist.<name>.file as pattern keys."""
        found = settings.parse_settings("checklist.money-safety.paths: billing/**, src/pay/*.py\n"
                                        "checklist.money-safety.file: docs/checklists/money-safety.md\n")
        self.assertEqual(found, {"checklist.money-safety.paths": "billing/**, src/pay/*.py",
                                 "checklist.money-safety.file": "docs/checklists/money-safety.md"})
        values = settings.effective(found)
        self.assertEqual(values["checklist.money-safety.paths"], ("billing/**, src/pay/*.py", "file"))
        self.assertNotIn("checklist.money-safety.paths", settings.effective({}), "an unset pattern key is not listed")
        # a missing file key is not a parse error: config set writes one key at a time (sdd-pr.py refuses the half)
        self.assertEqual(settings.parse_settings("checklist.a.paths: x/**\n"), {"checklist.a.paths": "x/**"})
        for bad in ("/etc/**", "../x", "a/../b", "a b", "a\\b", "-x"):
            with self.assertRaisesRegex(settings.SettingsError, r"relative paths \(no spaces", msg=bad):
                settings.check_value("checklist.a.paths", "billing/**, " + bad)
        with self.assertRaisesRegex(settings.SettingsError, r"checklist.a.file takes relative paths"):
            settings.check_value("checklist.a.file", "/abs.md")
        for key in ("checklist.Money.paths", "checklist.a_b.paths", "checklist.-a.paths", "checklist..paths",
                    "checklist.a.b.paths", "checklist.paths", "checklist.a.items", "checklists.a.paths"):
            with self.assertRaisesRegex(settings.SettingsError, r"unknown key .*checklist.<name>.paths", msg=key):
                settings.parse_settings(key + ": x\n")

    def test_copies_match(self):
        # Requirement: Tests use the block check (shared-blocks)
        r = subprocess.run([sys.executable, os.path.join(REPO, "scripts", "sync_blocks.py"), "--check"],
                           capture_output=True, text=True, stdin=subprocess.DEVNULL)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


class KeyDescriptions(unittest.TestCase):
    """Requirement: Key descriptions."""

    def test_every_key_described(self):
        keys = list(settings.REGISTRY) + list(settings.PATTERNS)
        self.assertEqual([k for k in keys if k not in settings.ABOUT], [], "a key without a group and description")
        self.assertEqual([k for k in settings.ABOUT if k not in keys], [], "a description of no key")
        for key, (group, about) in settings.ABOUT.items():
            self.assertIn(group, settings.GROUPS, key)
            self.assertTrue(about[:1].isupper() and about.endswith(".") and about.count(". ") == 0
                            and "\n" not in about, key)


class Readme(unittest.TestCase):
    """docs/settings.md: one table row per registered key, with its values and defaults."""

    def test_rows_match_the_registry(self):
        with open(os.path.join(REPO, "docs", "settings.md"), encoding="utf-8") as f:
            body = f.read().split("\n## Checklists\n", 1)[0]
        rows = {}
        for line in body.splitlines():
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if line.startswith("| `") and len(cells) >= 4:
                rows[cells[0].strip("`")] = tuple(re.findall(r"`([^`]+)`", c) for c in cells[1:4])
        want = {key: (list(allowed or ()), [default] if default else [], [team] if team else [])
                for key, (_, allowed, default, team) in settings.REGISTRY.items()}
        want["agents"] = (want["agents"][0], [], [])  # the default is the detected agents, not a fixed value
        self.assertEqual(rows, want)
        self.assertIn("| `agents` | `claude`, `codex`, `cursor`, `other` | the detected agents |", body)

    def test_checklist_example_parses(self):
        """Requirement: Path checklists: the docs/settings.md example config is valid settings."""
        with open(os.path.join(REPO, "docs", "settings.md"), encoding="utf-8") as f:
            body = f.read().split("\n## Checklists\n", 1)[1]
        example = body.split("```\n")[1]
        found = settings.parse_settings(example)
        self.assertEqual(sorted(found), ["checklist.money-safety.file", "checklist.money-safety.paths"])


class SubagentModelSettings(unittest.TestCase):
    """Requirements: Subagent model settings and Executor setting from the owner, Attack model setting: the seven keys of group agents."""
    KEYS = {"agents.orchestrator-model": ("model", None, "opus"), "agents.review-model": ("model", None, ""),
            "agents.lookup-model": ("model", None, "haiku"), "agents.attack-model": ("model", None, "haiku"),
            "agents.test-model": ("model", None, "haiku"),
            "agents.dispatcher-effort": ("choice", ("low", "medium", "high"), "low"),
            "agents.executor": ("choice", ("self", "codex"), "self")}

    def test_the_seven_keys(self):
        for key, (kind, allowed, default) in self.KEYS.items():
            self.assertEqual(settings.REGISTRY.get(key), (kind, allowed, default, None), key)
            self.assertEqual(settings.describe(key, {})["group"], "agents", key)
            self.assertEqual(settings.effective({})[key], (default, "default"), key)
        with self.assertRaisesRegex(settings.SettingsError, r"agents.executor takes self, codex, not 'claude'"):
            settings.check_value("agents.executor", "claude")

    def test_model_names(self):
        for name in ("fable", "claude-opus-4.5", "opus[1m]", "gpt_5.1-mini"):
            self.assertEqual(settings.check_value("agents.lookup-model", " %s " % name), name)
        for bad in ("haiku 4", "a:b", "opus,haiku", "x/y", "caf\u00e9", ""):
            with self.assertRaisesRegex(settings.SettingsError, r"^agents.lookup-model takes one model name of ASCII "
                                        r"letters, digits, \., -, _, \[ and \], not ", msg=bad):
                settings.check_value("agents.lookup-model", bad)
        self.assertEqual(settings.check_value("agents.review-model", ""), "", "empty: the session's main model")


class ChangeLimitSettings(unittest.TestCase):
    """Requirements: Change size limits and Process cadence settings: the five keys of group process."""
    KEYS = {"process.max-tasks": ("int", None, "10"), "process.bugfix-max-tasks": ("int", None, "5"),
            "process.requirement-max-chars": ("int", None, "500"), "process.audit-every": ("int", None, "5"),
            "process.analyze": ("choice", ("on", "off"), "on")}

    def test_the_five_keys(self):
        for key, (kind, allowed, default) in self.KEYS.items():
            self.assertEqual(settings.REGISTRY.get(key), (kind, allowed, default, None), key)
            self.assertEqual(settings.describe(key, {})["group"], "process", key)
            self.assertEqual(settings.effective({})[key], (default, "default"), key)

    def test_lower_bounds(self):
        # the command refuses process.max-tasks 2 and process.requirement-max-chars 99 (ChangeLimitCommand)
        for key, low in (("process.bugfix-max-tasks", 3), ("process.audit-every", 1), ("process.analyze-attackers", 0)):
            self.assertEqual(settings.check_value(key, str(low)), str(low), key)
            with self.assertRaisesRegex(settings.SettingsError, r"^%s takes a whole number from %d, not '%d'"
                                        % (re.escape(key), low, low - 1), msg=key):
                settings.check_value(key, str(low - 1))
        for key, low in (("process.max-tasks", 3), ("process.bugfix-max-tasks", 3),
                         ("process.requirement-max-chars", 100), ("process.audit-every", 1),
                         ("process.analyze-attackers", 0)):
            self.assertIn("a whole number from %d" % low, settings.describe(key, {})["type"], key)


class StopGateSwitchesAndInterfaceSettings(unittest.TestCase):
    """Requirements: Stop gate switches and Interface settings: the seven keys of groups hooks and ui."""
    UI_DEFAULT = ".html, .htm, .css, .scss, .sass, .less, .tsx, .jsx, .vue, .svelte"
    KEYS = dict({k: ("choice", ("on", "off"), "on", "hooks") for k in (
        "hooks.stop.uncommitted", "hooks.stop.unarchived", "hooks.stop.open-pr", "hooks.stop.ui-check",
        "hooks.auto-claim")}, **{"ui.extensions": ("exts", None, UI_DEFAULT, "ui"), "ui.widths": ("ints", None, "1280, 390", "ui")})

    def test_the_seven_keys(self):
        for key, (kind, allowed, default, group) in self.KEYS.items():
            self.assertEqual(settings.REGISTRY.get(key), (kind, allowed, default, None), key)
            self.assertEqual(settings.describe(key, {})["group"], group, key)
            self.assertEqual(settings.effective({})[key], (default, "default"), key)
        self.assertIn("extensions", settings.describe("ui.extensions", {})["type"])
        self.assertIn("whole numbers from 1", settings.describe("ui.widths", {})["type"])

    def test_values(self):
        self.assertEqual(settings.check_value("ui.extensions", " .html,.Jinja2 "), ".html, .Jinja2")
        self.assertEqual(settings.check_value("ui.widths", "1440, 0390"), "1440, 390")
        # html, .a b and 1280, wide: InterfaceSettingsCommand
        for key, bad, why in (("ui.extensions", ".a.b", "extensions"), ("ui.extensions", ".", "extensions"),
                              ("ui.extensions", "", "extensions"),
                              ("ui.widths", "0", "whole numbers"), ("ui.widths", "²", "whole numbers"),
                              ("ui.widths", "", "whole numbers"), ("hooks.auto-claim", "no", "on, off")):
            with self.assertRaisesRegex(settings.SettingsError, "^%s takes .*%s" % (re.escape(key), why), msg=bad):
                settings.check_value(key, bad)


class Command(unittest.TestCase):
    """Requirement: Config command."""

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, True)
        os.makedirs(os.path.join(self.dir, "solo-sdd", "changes"))
        self.cfg = os.path.join(self.dir, "solo-sdd", "config")

    def cli(self, *args):
        r = subprocess.run([sys.executable, "-m", "solo_sdd", "config", *args], cwd=self.dir, capture_output=True,
                           text=True, env=dict(os.environ, PYTHONPATH=REPO), stdin=subprocess.DEVNULL, timeout=60)
        return r.returncode, r.stdout

    def write(self, text):
        with open(self.cfg, "w", encoding="utf-8", newline="") as f:
            f.write(text)

    def read(self):
        with open(self.cfg, encoding="utf-8", newline="") as f:
            return f.read()

    def test_list_sources(self):
        code, out = self.cli("list")
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines(), ["%s %s default" % (k, v[2]) for k, v in settings.REGISTRY.items()])
        self.assertFalse(os.path.exists(self.cfg), "list writes nothing")
        self.write("mode: team\ndispatch.limit: 4\n")
        lines = self.cli("list")[1].splitlines()
        self.assertIn("mode team file", lines)
        self.assertIn("delivery.mode pr mode", lines)
        self.assertIn("dispatch.limit 4 file", lines)
        self.assertIn("delivery.merge squash default", lines)
        self.assertEqual(self.cli("get", "delivery.mode"), (0, "pr\n"))
        self.assertIn("process.review-rounds 5 default", lines, "Requirement: Review rounds: default 5")

    @marks.slow
    def test_delivery_section_kept(self):
        """Requirement: Defaults by mode, scenario Delivery section kept; Config command, scenario Get names the source."""
        with open(os.path.join(self.dir, "AGENTS.md"), "w", encoding="utf-8") as f:
            f.write("# p\n\n- Mode: local\n\n## Delivery\n\n- Mode: `PR`.\n- Mode: local\n- Merge: cloud\n\n## Next\n\n- Merge: rebase\n")
        lines = self.cli("list")[1].splitlines()
        self.assertIn("delivery.mode pr AGENTS.md", lines)
        self.assertIn("delivery.merge squash default", lines, "a value outside the allowed ones and other sections are skipped")
        r = subprocess.run([sys.executable, "-m", "solo_sdd", "config", "get", "delivery.mode"], cwd=self.dir,
                           capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=REPO),
                           stdin=subprocess.DEVNULL, timeout=60)
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "pr\n", "source: AGENTS.md\n"))
        self.write("mode: team\ndelivery.mode: local\n")
        self.assertIn("delivery.mode local file", self.cli("list")[1].splitlines(), "the file wins")
        self.write("mode: team\n")
        with open(os.path.join(self.dir, "AGENTS.md"), "w", encoding="utf-8") as f:
            f.write("## Delivery\n\n- Mode: local\n")
        self.assertIn("delivery.mode local AGENTS.md", self.cli("list")[1].splitlines(), "before the team default")
        self.assertEqual(self.cli("unset", "mode"), (0, "mode: removed, in effect solo\n"))
        self.write("delivery.mode: pr\n")
        self.assertEqual(self.cli("unset", "delivery.mode"), (0, "delivery.mode: removed, in effect local\n"))
        with open(os.path.join(self.dir, "AGENTS.md"), "wb") as f:
            f.write(b"\xff\xfe\n## Delivery\n\n- Mode: pr \x80\n")
        self.assertIn("delivery.mode pr AGENTS.md", self.cli("list")[1].splitlines(), "bytes that are not UTF-8")

    def test_set_keeps_other_bytes(self):
        self.write("# my settings\r\nmode: solo   \r\ndispatch.limit: 2\r\n")
        self.assertEqual(self.cli("set", "dispatch.limit", "3")[0], 0)
        self.assertEqual(self.read(), "# my settings\r\nmode: solo   \r\ndispatch.limit: 3\r\n")
        self.assertEqual(self.cli("set", "delivery.merge", "rebase")[0], 0)
        self.assertEqual(self.read(), "# my settings\r\nmode: solo   \r\ndispatch.limit: 3\r\ndelivery.merge: rebase\r\n")
        self.assertEqual(self.cli("unset", "dispatch.limit"), (0, "dispatch.limit: removed, in effect 2\n"))
        self.assertEqual(self.read(), "# my settings\r\nmode: solo   \r\ndelivery.merge: rebase\r\n")

    def test_set_creates_the_file(self):
        self.assertEqual(self.cli("set", "mode", "team"), (0, "mode: team\n"))
        self.assertEqual(self.read(), "mode: team\n")

    def test_wrong_key_or_value_refused(self):
        self.write("# keep\nmode: solo\n")
        code, out = self.cli("set", "delivery.mode", "cloud")
        self.assertEqual(code, 1)
        self.assertIn("local, pr", out)
        code, out = self.cli("set", "colour", "red")
        self.assertEqual(code, 1)
        self.assertIn("known: mode, delivery.mode", out)
        self.assertEqual(self.cli("get", "colour")[0], 1)
        self.assertEqual(self.cli("unset", "colour")[0], 1)
        self.assertEqual(self.read(), "# keep\nmode: solo\n")

    def test_model_name_refused(self):
        """Requirements: Subagent model settings and Attack model setting: a model name with a space, and the defaults in config list."""
        self.write("# keep\nagents.orchestrator-model: fable\n")
        code, out = self.cli("set", "agents.lookup-model", "haiku 4")
        self.assertEqual(code, 1)
        self.assertIn("one model name of ASCII letters, digits, ., -, _, [ and ]", out)
        self.assertEqual(self.read(), "# keep\nagents.orchestrator-model: fable\n")
        os.remove(self.cfg)
        lines = self.cli("list")[1].splitlines()
        self.assertIn("agents.orchestrator-model opus default", lines)
        self.assertIn("agents.dispatcher-effort low default", lines)
        self.assertIn("agents.attack-model haiku default", lines, msg="Requirement: Attack model setting")

    def test_broken_file_named(self):
        self.write("# c\n\nmode: solo\ndelivery.mode pr\n")
        for args in (("list",), ("get", "mode"), ("set", "mode", "team")):
            code, out = self.cli(*args)
            self.assertEqual(code, 1, args)
            self.assertIn("solo-sdd/config:4", out, args)
        self.assertEqual(self.read(), "# c\n\nmode: solo\ndelivery.mode pr\n")

    def test_list_value_through_the_command(self):
        self.write("delivery.branches: staging,main\n")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = settings.run(["get", "delivery.branches"], self.dir, LISTS)
        self.assertEqual((code, buf.getvalue()), (0, "staging, main\n"))

    @marks.slow
    def test_checklist_keys_through_the_command(self):
        """Requirement: Path checklists: set, get, list and unset of a pattern key."""
        self.assertEqual(self.cli("get", "checklist.money.paths"), (0, "\n"))
        self.assertEqual(self.cli("set", "checklist.money.paths", "billing/**"), (0, "checklist.money.paths: billing/**\n"))
        self.assertEqual(self.cli("set", "checklist.money.file", "docs/money.md")[0], 0)
        lines = self.cli("list")[1].splitlines()
        self.assertEqual(lines[-2:], ["checklist.money.paths billing/** file", "checklist.money.file docs/money.md file"])
        self.assertEqual(self.cli("get", "checklist.money.paths"), (0, "billing/**\n"))
        self.assertEqual(self.cli("unset", "checklist.money.paths"), (0, "checklist.money.paths: removed, in effect \n"))
        code, out = self.cli("set", "checklist.Money.paths", "x")
        self.assertEqual(code, 1)
        self.assertIn("unknown key checklist.Money.paths", out)

    def test_non_ascii_digits_refused(self):
        code, out = self.cli("set", "dispatch.limit", "\u00b2")
        self.assertEqual((code, out), (1, "dispatch.limit takes a whole number from 1, not '\u00b2'\n"))
        self.write("dispatch.limit: \u00b2\n")
        code, out = self.cli("list")
        self.assertEqual(code, 1)
        self.assertIn("solo-sdd/config:1: dispatch.limit takes a whole number", out)

    def test_outside_a_tree(self):
        shutil.rmtree(os.path.join(self.dir, "solo-sdd"))
        self.assertEqual(self.cli("list"), (1, "no solo-sdd/ tree\n"))

    def describe(self, *args):
        """The blocks of `config describe` as {key: {field: value}}; a block is the key line, then `  field: value`."""
        code, out = self.cli("describe", *args)
        blocks, key = {}, None
        for ln in out.splitlines():
            if ln and not ln.startswith(" "):
                key = ln
                blocks[key] = {}
            elif ln.strip():
                field, _, value = ln.strip().partition(": ")
                blocks[key][field] = value
        return code, blocks

    def test_describe_one_key(self):
        """Requirement: Describe a setting, scenario One key."""
        code, blocks = self.describe("delivery.mode")
        self.assertEqual(code, 0)
        self.assertEqual(blocks, {"delivery.mode": {
            "group": "delivery", "about": settings.ABOUT["delivery.mode"][1], "type": "choice: local, pr",
            "default": "local", "team default": "pr", "value": "local (default)"}})
        self.assertEqual(self.describe("delivery.base")[1]["delivery.base"]["value"], "(none) (default)")

    def test_local_merge_method(self):
        """Requirement: Local merge method, scenario The default keeps today."""
        r = subprocess.run([sys.executable, "-m", "solo_sdd", "config", "get", "delivery.local-merge"], cwd=self.dir,
                           capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=REPO),
                           stdin=subprocess.DEVNULL, timeout=60)
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "merge\n", "source: default\n"))
        self.assertEqual(self.describe("delivery.local-merge")[1]["delivery.local-merge"]["type"], "choice: merge, squash, rebase")
        about = self.describe("delivery.merge")[1]["delivery.merge"]["about"]
        self.assertIn("delivery.local-merge", about)
        self.assertNotIn("local change", about)

    def test_describe_all_keys_then_patterns(self):
        """Requirement: Describe a setting, scenario Pattern keys."""
        self.write("checklist.money.paths: billing/**\n")
        code, blocks = self.describe()
        self.assertEqual(code, 0)
        want = list(settings.REGISTRY) + list(settings.PATTERNS) + ["checklist.money.paths"]
        self.assertEqual(list(blocks), want)
        self.assertEqual(blocks["checklist.<name>.paths"]["about"], settings.ABOUT["checklist.<name>.paths"][1])
        self.assertNotIn("value", blocks["checklist.<name>.paths"], "a pattern has no value of its own")
        self.assertEqual(blocks["checklist.money.paths"]["value"], "billing/** (file)")
        self.assertEqual(self.describe("checklist.money.file")[1]["checklist.money.file"]["value"], "(none) (default)")
        code, blocks = self.describe("checklist.<name>.paths")
        self.assertEqual((code, list(blocks)), (0, ["checklist.<name>.paths"]))
        self.assertNotIn("value", blocks["checklist.<name>.paths"])

    def test_list_json(self):
        """Requirement: Describe a setting, scenario JSON list; plain `config list` keeps its output."""
        import json
        plain = self.cli("list")
        code, out = self.cli("list", "--json")
        self.assertEqual(code, 0)
        rows = json.loads(out)
        self.assertEqual([r["key"] for r in rows], list(settings.REGISTRY))
        fields = ["key", "group", "about", "type", "allowed", "default", "team_default", "value", "source"]
        self.assertTrue(all(set(r) == set(fields) for r in rows))
        mode = rows[list(settings.REGISTRY).index("delivery.mode")]
        self.assertEqual((mode["allowed"], mode["default"], mode["team_default"], mode["value"], mode["source"]),
                         (["local", "pr"], "local", "pr", "local", "default"))
        self.assertIsNone(rows[list(settings.REGISTRY).index("dispatch.limit")]["allowed"])
        self.assertEqual(self.cli("list"), plain)
        for args in (["list", "--json"], ["describe"], ["describe", "delivery.branches"]):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(settings.run(args, self.dir, LISTS), 0, args)
            self.assertIn("delivery.branches", out.getvalue(), "a registry passed to run: %s" % args)

    def test_describe_refusals(self):
        """Requirement: Describe a setting, scenarios Unknown key and A broken file."""
        code, out = self.cli("describe", "delivery.color")
        self.assertEqual(code, 1)
        self.assertIn("unknown key delivery.color; known: mode, ", out)
        self.write("mode: solo\n\n# c\ndelivery.mode pr\n")
        for args in (("describe",), ("describe", "mode"), ("list", "--json")):
            code, out = self.cli(*args)
            self.assertEqual(code, 1, args)
            self.assertIn("solo-sdd/config:4", out, args)

    def test_bad_arguments_print_usage(self):
        r = subprocess.run([sys.executable, "-m", "solo_sdd", "config", "get"], cwd=self.dir, capture_output=True,
                           text=True, env=dict(os.environ, PYTHONPATH=REPO), stdin=subprocess.DEVNULL, timeout=60)
        self.assertEqual(r.returncode, 2)
        self.assertIn("config list|get", r.stdout)


class ConfigDir(unittest.TestCase):
    """A project folder and the command helpers of Command, without its tests."""
    setUp, cli, write, read, describe = Command.setUp, Command.cli, Command.write, Command.read, Command.describe

    def get(self, key):
        """(code, stdout, stderr) of `config get <key>` run in this process."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = settings.run(["get", key], self.dir)
        return code, out.getvalue(), err.getvalue()


class TextSettings(ConfigDir):
    """Requirement: Text settings."""

    def test_ends_trimmed(self):
        # the stand proves A title rule with spaces and the describe line; here only the trimmed ends
        self.assertEqual(self.cli("set", "delivery.pr-title", "  <id>: <summary>  "),
                         (0, "delivery.pr-title: <id>: <summary>\n"))
        self.assertEqual(self.read(), "delivery.pr-title: <id>: <summary>\n")

    @marks.slow
    def test_refusals_keep_the_file(self):
        self.write("# keep\ndelivery.deploy: no\n")
        for bad, why in (("x" * 201, "at most 200 characters"), ("a\nb", "one line"), ("a\x07b", "one line"),
                         ("a\tb", "one line"), ("", "one line")):
            code, out = self.cli("set", "delivery.deploy", bad)
            self.assertEqual(code, 1, repr(bad))
            self.assertIn(why, out, repr(bad))
        self.assertEqual(self.read(), "# keep\ndelivery.deploy: no\n")
        self.assertEqual(self.cli("set", "delivery.deploy", "y" * 200)[0], 0, "200 characters fit")
        self.write("delivery.deploy: %s\n" % ("z" * 201))
        code, out = self.cli("list")
        self.assertEqual(code, 1)
        self.assertIn("solo-sdd/config:1: delivery.deploy takes", out)


class ChangeLimitCommand(ConfigDir):
    """Requirement: Change size limits, scenario A limit no change can meet."""

    def test_a_limit_no_change_can_meet(self):
        self.write("# keep\nprocess.max-tasks: 12\n")
        for key, value, low in (("process.max-tasks", "2", "3"), ("process.requirement-max-chars", "99", "100")):
            code, out = self.cli("set", key, value)
            self.assertEqual(code, 1, key)
            self.assertIn("from %s" % low, out, key)
        self.assertEqual(self.read(), "# keep\nprocess.max-tasks: 12\n")


class InterfaceSettingsCommand(ConfigDir):
    """Requirement: Interface settings, scenario A width that is not a number; the describe lines of both keys."""

    @marks.slow
    def test_refused_values_keep_the_file(self):
        self.write("# keep\nui.widths: 1440\n")
        for key, bad, why in (("ui.widths", "1280, wide", "whole numbers"), ("ui.extensions", "html", "extensions"),
                              ("ui.extensions", ".a b", "extensions")):
            code, out = self.cli("set", key, bad)
            self.assertEqual(code, 1, bad)
            self.assertIn(why, out, bad)
            self.assertIn(repr(bad), out, bad)
        self.assertEqual(self.read(), "# keep\nui.widths: 1440\n")
        code, blocks = self.describe("ui.extensions")
        self.assertEqual((code, blocks["ui.extensions"]["group"]), (0, "ui"))
        self.assertIn("extensions", blocks["ui.extensions"]["type"])
        self.assertIn("whole numbers", self.describe("ui.widths")[1]["ui.widths"]["type"])
        self.assertEqual(self.cli("set", "ui.extensions", ".html, .jinja"), (0, "ui.extensions: .html, .jinja\n"))


class DeliveryItemsInConfig(ConfigDir):
    """Requirements: Delivery items in config; Defaults by mode (the key's old source)."""

    def agents(self, *items):
        with open(os.path.join(self.dir, "AGENTS.md"), "w", encoding="utf-8") as f:
            f.write("# p\n\n- Deploy: outside\n\n## Delivery\n\n" + "".join("- %s\n" % x for x in items)
                    + "\n## Other\n\n- Owner only: `x/**`\n- PR title: other\n")

    def test_the_old_items(self):
        self.agents("Mode: pr", "PR title:   <id>: <what>  ", "Deploy: no", "Owner only: `global/work_hooks.py`, `docs/**`",
                    "Owner only: `deploy/`")
        self.assertEqual(self.get("delivery.owner-only"),
                         (0, "global/work_hooks.py, docs/**, deploy/\n", "source: AGENTS.md\n"))
        self.assertEqual(self.get("delivery.pr-title"), (0, "<id>: <what>\n", "source: AGENTS.md\n"))
        self.assertEqual(self.get("delivery.deploy"), (0, "no\n", "source: AGENTS.md\n"))
        self.assertIn("delivery.mode pr AGENTS.md", self.cli("list")[1].splitlines())

    def test_defaults_without_items(self):
        self.agents("Mode: pr", "Owner only: no paths here")
        lines = self.cli("list")[1].splitlines()
        for want in ("delivery.pr-title the change name default", "delivery.deploy no default",
                     "delivery.owner-only  default"):
            self.assertIn(want, lines)

    def test_the_file_wins(self):
        self.agents("Deploy: no", "Owner only: `docs/**`")
        self.write("delivery.deploy: on merge into main, Cloudflare Pages\ndelivery.owner-only: deploy/**\n")
        self.assertEqual(self.get("delivery.deploy"), (0, "on merge into main, Cloudflare Pages\n", "source: file\n"))
        self.assertEqual(self.get("delivery.owner-only"), (0, "deploy/**\n", "source: file\n"))

    def test_a_long_old_item(self):
        item = "on merge `main` -> Pages " + "x" * 215
        self.assertEqual(len(item), 240)
        self.agents("Deploy: " + item)
        self.assertEqual(self.get("delivery.deploy"), (0, item + "\n", "source: AGENTS.md\n"))


class WorkingCopySettings(ConfigDir):
    """Requirements: Working copy settings; Working copy items as the old source."""
    KEYS = {"worktree.paths": ("paths", None, ""), "worktree.prepare": ("text", None, ""),
            "worktree.after-refresh": ("text", None, ""), "worktree.links": ("paths", None, "node_modules, .venv"),
            "dispatch.shared": ("paths", None, ""), "dispatch.loopback": ("choice", ("on", "off"), "off"),
            "dispatch.check-timeout": ("int", None, "600")}

    def agents(self, text):
        with open(os.path.join(self.dir, "AGENTS.md"), "w", encoding="utf-8") as f:
            f.write("# p\n\n" + text)

    def test_the_seven_keys(self):
        for key, (kind, allowed, default) in self.KEYS.items():
            self.assertEqual(settings.REGISTRY.get(key), (kind, allowed, default, None), key)
            self.assertEqual(settings.describe(key, {})["group"], "dispatch", key)
            self.assertEqual(settings.effective({})[key], (default, "default"), key)
        self.assertEqual(self.cli("set", "worktree.prepare", "npm ci"), (0, "worktree.prepare: npm ci\n"))
        self.assertEqual(self.cli("set", "worktree.prepare", ""), (0, "worktree.prepare: \n"), "an empty command reads as not set")
        self.assertEqual(self.cli("set", "dispatch.check-timeout", "0")[0], 1)

    def test_the_old_items(self):
        self.agents("## Working copy\n\n- Paths: `docs/a.md`, `tmp/`\n- Prepare: `npm ci`\n- After refresh: `make x`\n"
                    "- Shared: `CHANGELOG.md`, `/docs/`\n- Shared: `tests/stand.sh`\n- Orchestrators: 4 (eight cores)\n"
                    "- Prepare: `other`\n\n## Other\n\n- Orchestrators: 9\n- Paths: `x.md`\n")
        for key, want in (("worktree.paths", "docs/a.md, tmp/"), ("worktree.prepare", "npm ci"),
                          ("worktree.after-refresh", "make x"), ("dispatch.shared", "CHANGELOG.md, docs/, tests/stand.sh"),
                          ("dispatch.limit", "4"), ("dispatch.loopback", "off"), ("worktree.links", "node_modules, .venv"),
                          ("dispatch.check-timeout", "600")):
            source = "default" if key in ("dispatch.loopback", "worktree.links", "dispatch.check-timeout") else "AGENTS.md"
            self.assertEqual(self.get(key), (0, want + "\n", "source: %s\n" % source), key)

    def test_loopback_needed_from_either_section(self):
        for text in ("## Commands\n\n- Loopback: needed\n", "## Working copy\n\n* loopback: Needed.\n"):
            self.agents(text)
            self.assertEqual(self.get("dispatch.loopback"), (0, "on\n", "source: AGENTS.md\n"), text)
        self.agents("## Security\n\n- Loopback: needed\n")
        self.assertEqual(self.get("dispatch.loopback"), (0, "off\n", "source: default\n"))

    def test_a_refused_old_value(self):
        self.agents("## Working copy\n\n- Paths: `/etc/hosts`, `docs/a.md`\n- Orchestrators: 0\n")
        code, out, err = self.get("worktree.paths")
        self.assertEqual((code, out), (0, "docs/a.md\n"))
        self.assertIn("AGENTS.md:5: /etc/hosts is left out: worktree.paths takes relative paths", err)
        self.assertIn("AGENTS.md:6: 0 is left out: dispatch.limit takes a whole number from 1", err)
        self.assertTrue(err.endswith("source: AGENTS.md\n"), err)
        self.assertEqual(self.get("dispatch.limit")[1:], ("2\n", err.replace("AGENTS.md\n", "default\n")))

    def test_the_file_wins(self):
        self.agents("## Working copy\n\n- Shared: `CHANGELOG.md`\n- Orchestrators: 4\n- Loopback: needed\n")
        self.write("dispatch.shared: docs/\ndispatch.limit: 3\ndispatch.loopback: off\n")
        for key, want in (("dispatch.shared", "docs/"), ("dispatch.limit", "3"), ("dispatch.loopback", "off")):
            self.assertEqual(self.get(key), (0, want + "\n", "source: file\n"), key)


class ProjectRulesInConfig(ConfigDir):
    """Requirements: Project rules in config; Project lines as the old source; Config command (source project.md)."""
    KEYS = {"project.stage": ("choice", ("demo", "prod"), ""), "artifacts.language": ("lang", None, "en"),
            "lessons.write": ("choice", ("on", "off"), "on"), "lessons.max-lines": ("int", None, "20")}

    def project(self, *lines):
        with open(os.path.join(self.dir, "solo-sdd", "project.md"), "w", encoding="utf-8") as f:
            f.write("# Project\n\n" + "".join(ln + "\n" for ln in lines) + "\nIntent: a tool. Mode: prose, no line.\n")

    def run_err(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = settings.run(list(args), self.dir)
        return code, err.getvalue()

    def test_the_four_keys(self):
        for key, (kind, allowed, default) in self.KEYS.items():
            self.assertEqual(settings.REGISTRY.get(key), (kind, allowed, default, None), key)
            self.assertEqual(settings.describe(key, {})["group"], "process", key)
            self.assertEqual(settings.effective({})[key], (default, "default"), key)
        for good in ("en", "ru", "deu", " ru "):
            self.assertEqual(settings.check_value("artifacts.language", good), good.strip())
        for bad in ("Russian language", "EN", "e", "engl", "pt-br", "\u0440\u0443", ""):
            with self.assertRaisesRegex(settings.SettingsError, "2 or 3 lowercase letters", msg=bad):
                settings.check_value("artifacts.language", bad)
        self.cli("set", "artifacts.language", "Russian language")  # the stand checks the code and the message
        self.assertFalse(os.path.exists(self.cfg), "a refused value writes nothing")

    def test_the_project_lines(self):
        # the stand proves the old line, list and the file winning; here the final dot and the first line of two
        self.project("Language: ru.", "Mode: demo", "Mode: prod")
        self.assertEqual(self.get("project.stage"), (0, "demo\n", "source: project.md\n"))
        self.assertEqual(self.get("artifacts.language"), (0, "ru\n", "source: project.md\n"))

    def test_a_line_value_outside_the_list(self):
        self.project("Mode: staging", "Language: Russian")
        code, out, err = self.get("project.stage")
        self.assertEqual((code, out), (0, "\n"))
        self.assertIn("Mode: staging", err)
        self.assertTrue(err.endswith("source: default\n"), err)
        code, out, err = self.get("artifacts.language")
        self.assertEqual(out, "en\n")
        self.assertIn("Language: Russian", err)
        for args in (["list"], ["list", "--json"], ["describe"], ["describe", "project.stage"]):
            code, err = self.run_err(*args)
            self.assertEqual(code, 0, args)
            self.assertIn("Mode: staging", err, args)


class OldKeywordsInConfig(ConfigDir):
    """Requirement: Old keywords are named, not ignored silently (the config command)."""

    def test_the_config_command(self):
        section, item = [next(o for o, n in pairs if n == name) for pairs, name in (
            (keywords.OLD_SECTIONS.items(), "Delivery"), (keywords.OLD_ITEMS["Delivery"], "Mode:"))]
        path = os.path.join(self.dir, "AGENTS.md")
        commands = (["get", "delivery.mode"], ["list"], ["list", "--json"], ["describe", "delivery.mode"],
                    ["set", "dispatch.limit", "3"], ["unset", "dispatch.limit"])

        def runs():
            out = []
            for args in commands:
                r = subprocess.run([sys.executable, "-m", "solo_sdd", "config", *args], cwd=self.dir, capture_output=True,
                                   text=True, env=dict(os.environ, PYTHONPATH=REPO), stdin=subprocess.DEVNULL, timeout=60)
                out.append((r.returncode, r.stdout, r.stderr))
            return out
        plain = runs()
        with open(path, "w", encoding="utf-8") as f:
            f.write("## %s\n\n- %s pr\n" % (section, item))
        for args, (_, was, err), (code, out, old_err) in zip(commands, plain, runs()):
            self.assertEqual((code, out), (0, was), args)
            self.assertNotIn("migrate-agents", err)
            lines = [ln for ln in old_err.splitlines() if ln not in err.splitlines()]
            self.assertEqual(len(lines), 1, old_err)
            self.assertIn("AGENTS.md: pre-English keywords (Delivery, Mode:) are ignored; run: solo-sdd migrate-agents ", lines[0])


class IgnoreListSetting(ConfigDir):
    """Requirements: Ignore list setting; Process paths stay tracked; Named classes in the ignore list."""
    HINT = "run: solo-sdd ignore --write\n"

    def test_default_group_and_hint(self):
        self.assertEqual(settings.effective({})["git.ignore"], (".claude/worktrees/, .env, .env.*, !.env.example", "default"))
        self.assertEqual(self.describe("git.ignore")[1]["git.ignore"]["group"], "git")
        value = ".claude/worktrees/, .env, solo-sdd/changes/archive/"
        self.assertEqual(self.cli("set", "git.ignore", value), (0, "git.ignore: %s\n%s" % (value, self.HINT)))
        code, out = self.cli("unset", "git.ignore")
        self.assertEqual((code, out.endswith(self.HINT)), (0, True), out)
        self.assertEqual(self.cli("set", "dispatch.limit", "3"), (0, "dispatch.limit: 3\n"), "only git.ignore hints")

    @marks.slow
    def test_process_paths_refused(self):
        self.write("# keep\n")
        for value, item, path in (("solo-sdd/", "solo-sdd/", "solo-sdd/"), ("*.md", "*.md", "AGENTS.md"),
                                  (".env, CLAUDE.md", "CLAUDE.md", "CLAUDE.md"), ("project.md", "project.md", "solo-sdd/project.md"),
                                  ("solo-sdd/changes/", "solo-sdd/changes/", "solo-sdd/changes/"),
                                  ("solo-sdd/changes/*/", "solo-sdd/changes/*/", "solo-sdd/changes/<change>/"),
                                  ("solo-sdd/specs/settings/", "solo-sdd/specs/settings/", "solo-sdd/specs/<capability>/"),
                                  ("*/**/spec.md", "*/**/spec.md", "solo-sdd/specs/<capability>/"), ("s*", "s*", "solo-sdd/"),
                                  ("solo-sdd/ch[a]nges/", "solo-sdd/ch[a]nges/", "solo-sdd/changes/"),
                                  ("agents.md", "agents.md", "AGENTS.md"), ("SOLO-SDD/", "SOLO-SDD/", "solo-sdd/"),
                                  ("solo-sdd/README.md", "solo-sdd/README.md", "solo-sdd/<top>/"),
                                  ("solo-sdd/changes/*/notes.md", "solo-sdd/changes/*/notes.md", "solo-sdd/changes/<change>/<...>/"),
                                  ("[[:upper:]]GENTS.md", "[[:upper:]]GENTS.md", "AGENTS.md"),
                                  ("[![:digit:]]GENTS.md", "[![:digit:]]GENTS.md", "AGENTS.md"),
                                  ("[a-c[:upper:]]GENTS.md", "[a-c[:upper:]]GENTS.md", "AGENTS.md"),
                                  ("[A-[:x:]GENTS.md", "[A-[:x:]GENTS.md", "AGENTS.md"),
                                  ("solo[[:punct:]]sdd", "solo[[:punct:]]sdd", "solo-sdd/"),
                                  ("solo[/-]sdd", "solo[/-]sdd", "solo-sdd/"),
                                  ("[[:upper:]/]GENTS.md", "[[:upper:]/]GENTS.md", "AGENTS.md"),
                                  ("#x", "#x", "starts with #")):
            code, out = self.cli("set", "git.ignore", value)
            self.assertEqual(code, 1, value)
            self.assertIn("git.ignore item %s" % item, out, value)
            self.assertIn(path, out, value)
        code, out = self.cli("set", "git.ignore", "[\\]A]GENTS.md")
        self.assertEqual((code, "[\\]A]GENTS.md" in out, "\\ or .." in out), (1, True, True), out)
        self.assertEqual(self.read(), "# keep\n")
        for value in ("solo-sdd/changes/archive/", "solo-sdd/changes/archive/**", "**/archive/", "node_modules",
                      "solo-sdd/changes/Archive/", "docs/waiting.md", "!AGENTS.md", "settings", "foo",
                      "build[[:digit:]]", "[[:upper:GENTS.md", "*[", "[" * 40 + "x"):
            self.assertEqual(self.cli("set", "git.ignore", value)[0], 0, value)

    def test_the_names_of_the_tree_refused(self):
        for rel in ("solo-sdd/specs/settings", "solo-sdd/changes/foo", "solo-sdd/integrations/x"):
            os.makedirs(os.path.join(self.dir, rel))
        self.write("# keep\n")
        for value, path in (("settings", "solo-sdd/specs/settings/"), ("foo", "solo-sdd/changes/foo/"),
                            ("**/foo/", "solo-sdd/changes/foo/"), ("x", "solo-sdd/integrations/x/")):
            code, out = self.cli("set", "git.ignore", value)
            self.assertEqual(code, 1, value)
            self.assertIn("git.ignore item %s hides %s" % (value, path), out, value)
        self.assertEqual(self.read(), "# keep\n")
        locked = os.path.join(self.dir, "solo-sdd", "specs")
        os.chmod(locked, 0)
        self.addCleanup(os.chmod, locked, 0o755)
        code, out = self.cli("set", "git.ignore", "node_modules")
        self.assertEqual((code, "cannot list" in out), (1, True), out)
        self.assertEqual(self.read(), "# keep\n")

    def test_a_broken_file_line(self):
        self.write("# c\ngit.ignore: .env, *.md\n")
        code, out = self.cli("list")
        self.assertEqual(code, 1)
        self.assertIn("solo-sdd/config:2: git.ignore item *.md hides AGENTS.md", out)


GIT = ("git", "-c", "init.defaultBranch=main", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false")


class BranchAndCommitPrefixes(ConfigDir):
    """Requirements: Branch and commit prefixes; Prefix change guard."""

    def repo(self, *branches, archived=(), opened=()):
        """self.dir as a git repository with one commit, the branches, archived and open change folders."""
        for cid in opened:
            os.makedirs(os.path.join(self.dir, "solo-sdd", "changes", cid))
        for cid in archived:
            os.makedirs(os.path.join(self.dir, "solo-sdd", "changes", "archive", "2026-01-01-" + cid))
        for args in (("init", "-q"), ("commit", "-q", "--allow-empty", "-m", "x")) + tuple(("branch", b) for b in branches):
            subprocess.run(GIT + ("-C", self.dir) + args, check=True, capture_output=True, stdin=subprocess.DEVNULL)

    def test_defaults_and_describe(self):
        values = settings.effective({})
        self.assertEqual([values[k] for k in ("delivery.branch-prefix", "delivery.plan-prefix", "commit.light-prefix")],
                         [("change/", "default"), ("plan/", "default"), ("light:", "default")])
        code, blocks = self.describe("delivery.branch-prefix")
        self.assertEqual((code, blocks["delivery.branch-prefix"]["group"], blocks["delivery.branch-prefix"]["default"]),
                         (0, "delivery", "change/"))
        self.assertEqual(self.describe("commit.light-prefix")[1]["commit.light-prefix"]["group"], "process")
        self.assertEqual(self.cli("set", "commit.light-prefix", "[quick]"), (0, "commit.light-prefix: [quick]\n"))

    def test_a_leftover_change_branch(self):
        self.repo("change/a", opened=["a"])
        self.write("# keep\n")
        code, out = self.cli("set", "delivery.branch-prefix", "feat/")
        self.assertEqual(code, 1)
        self.assertIn("change/a", out)
        self.assertEqual((self.read(), self.get("delivery.branch-prefix")[1]), ("# keep\n", "change/\n"))

    def test_unset_guarded_too(self):
        self.repo("feat/a", opened=["a"])
        self.write("delivery.branch-prefix: feat/\n")
        code, out = self.cli("unset", "delivery.branch-prefix")
        self.assertEqual(code, 1)
        self.assertIn("feat/a", out)
        self.assertEqual(self.read(), "delivery.branch-prefix: feat/\n")

    def test_a_branch_of_an_archived_change(self):
        self.repo("change/old", "change/b", archived=["old"])  # b: a branch of no change at all
        self.assertEqual(self.cli("set", "delivery.branch-prefix", "feat/")[0], 0)
        self.assertEqual(self.get("delivery.branch-prefix")[1], "feat/\n")

    def test_equal_prefixes_and_a_prefix_git_refuses(self):
        for key, value, why in (("delivery.plan-prefix", "change/", "delivery.branch-prefix"),
                                ("delivery.branch-prefix", "plan/", "delivery.plan-prefix"),
                                ("delivery.branch-prefix", "feat/*", "valid branch name"),
                                ("delivery.plan-prefix", "p.lock/", "valid branch name")):
            code, out = self.cli("set", key, value)
            self.assertEqual(code, 1, value)
            self.assertIn(why, out, value)
            self.assertFalse(os.path.exists(self.cfg), value)

    def test_outside_git_passes_a_failed_listing_refuses(self):
        self.assertEqual(self.cli("set", "delivery.branch-prefix", "feat/")[0], 0, "no repository: no branches to keep")
        fake = os.path.join(self.dir, "bin")  # a git whose branch listing fails: the external program's double
        os.makedirs(fake)
        with open(os.path.join(fake, "git"), "w") as f:
            f.write('#!/bin/sh\ncase "$*" in *for-each-ref*) echo "fatal: bad object HEAD" >&2; exit 128;; esac\n'
                    'exec %s "$@"\n' % shutil.which("git"))
        os.chmod(os.path.join(fake, "git"), 0o755)
        from unittest import mock
        out = io.StringIO()
        with mock.patch.dict(os.environ, {"PATH": fake + os.pathsep + os.environ["PATH"]}), \
                contextlib.redirect_stdout(out):
            code = settings.run(["set", "delivery.branch-prefix", "team/"], self.dir)
        self.assertEqual(code, 1)
        self.assertIn("cannot list the branches: fatal: bad object HEAD", out.getvalue())
        self.assertEqual(self.read(), "delivery.branch-prefix: feat/\n")


PREFIXES = st.text(st.sampled_from("ab/.-*~@{}:?[\\ ^_"), min_size=1, max_size=8) | st.sampled_from(
    ["feat/", "x/", "a//", "a/.b/", "a.lock/", "@{", "a/", "feat/*", "/a", "a.", "-a/", "plan/", "change/"])


def no_ref_check(root, old, new):
    """A mutant of prefix_refusal without the ref check. The property must reject it."""
    now = [new.get(k, ("",))[0] for k in settings.BRANCH_KEYS]
    return "equal" if now[0] == now[1] else None


def check_prefix_guard(d, prefix):
    """config set of the branch prefix exits 1 with the file unchanged, or git takes <prefix>a as a branch name."""
    with open(os.path.join(d, settings.SETTINGS_FILE), "w", encoding="utf-8") as f:
        f.write("# keep\n")
    with contextlib.redirect_stdout(io.StringIO()):
        code = settings.run(["set", "delivery.branch-prefix", prefix], d)
    with open(os.path.join(d, settings.SETTINGS_FILE), encoding="utf-8") as f:
        text = f.read()
    if code:
        assert text == "# keep\n", (prefix, text)
    else:
        r = subprocess.run(["git", "check-ref-format", "--branch", settings.check_value("delivery.branch-prefix", prefix)
                            + "a"], capture_output=True, stdin=subprocess.DEVNULL)
        assert r.returncode == 0, prefix


class PrefixChangeGuardProperty(ConfigDir):
    """Requirement: Prefix change guard (property)."""

    @marks.slow
    @hsettings(max_examples=marks.examples(150), deadline=None)
    @given(PREFIXES)
    def test_prefix_change_guard_property(self, prefix):
        check_prefix_guard(self.dir, prefix)

    def test_no_ref_check_fails_the_property(self):
        from unittest import mock

        @hsettings(max_examples=marks.examples(150), deadline=None, database=None)
        @given(PREFIXES)
        def mutant(prefix):
            check_prefix_guard(self.dir, prefix)
        with mock.patch.object(settings, "prefix_refusal", no_ref_check), self.assertRaises(AssertionError):
            mutant()


MODELS = st.sampled_from(["claude-opus-4.5", "opus[1m]", "gpt_5.1-mini"]) | st.text(st.sampled_from(settings.MODEL_CHARS),
                                                                                    min_size=1, max_size=12)
VALUES = {k: st.sampled_from(v[1]) if v[1] else MODELS if v[0] == "model" else
          st.integers(settings.INT_MIN.get(k, 1), settings.INT_MIN.get(k, 1) + 98).map(str)
          for k, v in settings.REGISTRY.items()}
VALUES.update({"delivery.branch-prefix": st.sampled_from(["change/", "feat/", "team-1/"]),
               "delivery.plan-prefix": st.sampled_from(["plan/", "plans/"]),
               "commit.light-prefix": st.sampled_from(["light:", "[quick]", "q: x"]),
               "artifacts.language": st.sampled_from(["en", "ru", "deu"]),
               "ui.extensions": st.sampled_from([".html", ".html, .jinja", ".vue, .tsx, .J2"]),
               "ui.widths": st.sampled_from(["1280, 390", "1440", "1920, 768, 360"])})
COMMENT = st.text(st.characters(blacklist_categories=("Cs", "Cc", "Zl", "Zp")), max_size=12).map(lambda s: "# " + s)


@st.composite
def files(draw):
    """A file of comments, blank lines and some registered keys in any order; each line ends with \\n or \\r\\n."""
    keys = draw(st.lists(st.sampled_from(sorted(settings.REGISTRY)), unique=True))
    lines = ["%s: %s" % (k, draw(VALUES[k])) for k in keys]
    lines += draw(st.lists(COMMENT | st.just(""), max_size=4))
    lines = draw(st.permutations(lines))
    return "".join(ln + draw(st.sampled_from(["\n", "\r\n"])) for ln in lines)


def sorted_rewrite(text, key, value):
    """A mutant of set_text: rewrites the whole file sorted. The property must reject it."""
    lines = [ln for ln in text.splitlines() if not (ln.strip() and ln.partition(":")[0].strip() == key)]
    return "".join(ln + "\n" for ln in sorted(lines + ([] if value is None else ["%s: %s" % (key, value)])))


def check_config_command(set_text, text, key, value):
    """set then get returns the value; every other line keeps its bytes and order; unset of a new key restores the file."""
    new = set_text(text, key, value)
    assert settings.effective(settings.parse_settings(new))[key] == (value, "file"), new
    others = [ln for ln in text.splitlines(True) if ln.partition(":")[0].strip() != key]
    assert [ln for ln in new.splitlines(True) if ln.partition(":")[0].strip() != key] == others, (text, new)
    if key not in settings.parse_settings(text):
        assert set_text(new, key, None) == text, (text, new)


class ConfigCommandProperty(unittest.TestCase):
    """Requirement: Config command (property)."""

    @hsettings(max_examples=300, deadline=None)
    @given(files(), st.sampled_from(sorted(settings.REGISTRY)), st.data())
    def test_config_command_property(self, text, key, data):
        check_config_command(settings.set_text, text, key, data.draw(VALUES[key]))

    def test_sorted_rewrite_fails_the_property(self):
        @hsettings(max_examples=300, deadline=None, database=None)
        @given(files(), st.sampled_from(sorted(settings.REGISTRY)), st.data())
        def mutant(text, key, data):
            check_config_command(sorted_rewrite, text, key, data.draw(VALUES[key]))
        with self.assertRaises(AssertionError):
            mutant()


class ValueTheFileCannotHold(ConfigDir):
    """Requirement: Config command, scenario A value the file cannot hold."""

    def test_line_separators_and_not_utf8(self):
        self.write("# c\ndispatch.limit: 3\n")
        before = self.read()
        breaks = [c for c in map(chr, range(0x3000)) if len(("a" + c + "b").splitlines()) > 1]
        self.assertGreater(len(breaks), 8)
        rows = [("delivery.base", "main%sx" % c, "line separator") for c in breaks]
        rows += [("delivery.owner-only", "a\x0bdelivery.mode:pr", "line separator"), ("delivery.base", "main\udcff", "not UTF-8")]
        for key, value, reason in rows:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = settings.run(["set", key, value], self.dir)
            self.assertEqual((code, self.read()), (1, before), repr(value))
            self.assertIn(key, out.getvalue(), repr(value))
            self.assertIn(reason, out.getvalue(), repr(value))


class SettingsFileWrites(ConfigDir):
    """Requirement: Settings file writes; tests/test_settings_ui.py and tests/test_init.py hold the other commands."""

    def link(self, target_text):
        """solo-sdd/config as a link to a file outside the tree: with that text, None: dangling. The target's path."""
        outside = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, outside, True)
        target = os.path.join(outside, "config")
        if target_text is not None:
            with open(target, "w", encoding="utf-8") as f:
                f.write(target_text)
        os.symlink(target, self.cfg)
        self.addCleanup(lambda: os.path.lexists(self.cfg) and os.unlink(self.cfg))
        return target

    def target_text(self, target):
        try:
            with open(target, encoding="utf-8") as f:
                return f.read()
        except FileNotFoundError:
            return None

    def test_a_symlink_refused(self):
        agents = os.path.join(self.dir, "AGENTS.md")
        for text in (None, "dispatch.limit: 2\n"):
            target = self.link(text)
            with open(agents, "w", encoding="utf-8") as f:
                f.write("own\n\n# solo-sdd:begin 0\nrules\n# solo-sdd:end\n")
            with open(agents, encoding="utf-8") as f:
                rules = f.read()
            for call in (lambda: settings.run(["set", "dispatch.limit", "3"], self.dir),
                         lambda: integrations.toggle(self.dir, "disable", "antislop", self.dir)):
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    code = call()
                self.assertEqual(code, 1, out.getvalue())
                self.assertIn("solo-sdd/config is a symlink", out.getvalue())
                self.assertEqual((os.readlink(self.cfg), self.target_text(target)), (target, text))
                with open(agents, encoding="utf-8") as f:
                    self.assertEqual(f.read(), rules)
            os.unlink(self.cfg)

    def test_a_symlink_and_nothing_to_change(self):
        target = self.link("dispatch.limit: 2\n")
        self.assertEqual(self.cli("set", "dispatch.limit", "2")[0], 0)
        self.assertEqual((os.readlink(self.cfg), self.target_text(target)), (target, "dispatch.limit: 2\n"))

    def test_a_failed_write(self):
        self.write("dispatch.limit: 2\n")
        names = sorted(os.listdir(os.path.dirname(self.cfg)))
        out = io.StringIO()
        with contextlib.redirect_stdout(out), mock.patch("os.replace", side_effect=OSError(28, "No space left on device")):
            code = settings.run(["set", "dispatch.limit", "3"], self.dir)
        self.assertEqual((code, self.read()), (1, "dispatch.limit: 2\n"))
        self.assertEqual(out.getvalue(), "cannot write solo-sdd/config: No space left on device\n")
        self.assertEqual(sorted(os.listdir(os.path.dirname(self.cfg))), names)


FOUND = (Phase.generate,)  # a mutant needs one failing example, not its shortest form
ODD = st.characters(blacklist_categories=("Cs",)) | st.sampled_from("\n\r\x00\x07\x0b\x1b\x7f\x85\x9b\u200b\u2028\u202e\U000e0001\\")


def check_escaped_output(value, line):
    """No `config` call prints a character that is not printable, the line ends aside; list --json gives the value back.
    The value is a `PR title:` item, read as written, and a file value, refused when it is not printable."""
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "solo-sdd", "changes"))

        def run(*args):
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = settings.run(list(args), d)
            for text in (out.getvalue(), err.getvalue()):
                assert all(c.isprintable() or c == "\n" for c in text), (args, text)
            return code, out.getvalue()

        def write(text, rel=settings.SETTINGS_FILE):
            with open(os.path.join(d, rel), "w", encoding="utf-8", newline="") as f:
                f.write(text)

        for key, text, rel in (("delivery.pr-title", "## Delivery\n\n- PR title: %s\n" % value, "AGENTS.md"),
                               ("delivery.base", "delivery.base: %s\n" % value, settings.SETTINGS_FILE)):
            write(text, rel)
            for args in (("list",), ("get", key), ("describe", key), ("describe",)) if rel == "AGENTS.md" else (("list",),):
                run(*args)
            code, out = run("list", "--json")
            assert code == 0 or key == "delivery.base", out
            if code == 0:
                held = settings.read_settings(d)[key][0]
                assert [r["value"] for r in json.loads(out) if r["key"] == key] == [held], out
        assert run("get", line)[1].count("\n") == 1, line  # a line break in an argument is data, not a line end
        write("")
        for key in ("delivery.base", "delivery.mode"):
            assert run("set", key, value)[1].count("\n") == 1, value
        run("unset", "delivery.base")
        write(line + "\n")
        run("list")


class EscapedSettingOutputProperty(unittest.TestCase):
    """Requirement: Escaped setting output (property)."""
    ARGS = (st.text(ODD, max_size=6).map(lambda s: "a" + s + "b"), st.text(ODD, min_size=1, max_size=6))

    @hsettings(max_examples=150, deadline=None)
    @given(*ARGS)
    def test_escaped_setting_output_property(self, value, line):
        check_escaped_output(value, line)

    def test_raw_output_fails_the_property(self):
        for name in ("shown", "json_shown"):
            @hsettings(max_examples=150, deadline=None, database=None, report_multiple_bugs=False, phases=FOUND)
            @given(*self.ARGS)
            def mutant(value, line):
                check_escaped_output(value, line)
            with self.subTest(name), mock.patch.object(settings, name, lambda text: text), \
                    self.assertRaises(AssertionError):
                mutant()

    def test_escape_forms(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "solo-sdd", "changes"))
            with open(os.path.join(d, "AGENTS.md"), "w", encoding="utf-8") as f:
                f.write("## Delivery\n\n- PR title: main\x1bx\n")
            for args, form in ((["list"], "delivery.pr-title main\\x1bx AGENTS.md\n"),
                               (["get", "delivery.pr-title"], "main\\x1bx\n"),
                               (["describe", "delivery.pr-title"], "  value: main\\x1bx (AGENTS.md)\n"),
                               (["list", "--json"], '"value": "main\\u001bx"')):
                out = io.StringIO()
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                    self.assertEqual(settings.run(args, d), 0)
                self.assertIn(form, out.getvalue())
        err = io.StringIO()  # a wrong number of arguments: the usage error of cli.main names them
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            self.assertEqual(cli.main(["config", "set", "delivery.deploy", "a", "b\x1b\n"]), 2)
        self.assertEqual(err.getvalue(), "solo-sdd: wrong command or arguments: config set delivery.deploy a b\\x1b\\x0a\n")


class RefusedText(ConfigDir):
    """Requirements: A refused value is shown short and escaped; A long number is refused; A long name with no folder
    in the session context. The stand tests/stands/refused-text.py runs the same through the laid-out scripts."""

    def config(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = settings.run(list(args), self.dir)
        return code, out.getvalue()

    def test_control_character_in_a_message(self):
        with self.assertRaises(settings.SettingsError) as e:
            settings.parse_settings("bad\x1b[31mline\n")
        self.assertEqual(str(e.exception), 'solo-sdd/config:1: not "key: value": bad\\x1b[31mline')

    def test_long_refused_value(self):
        with self.assertRaises(settings.SettingsError) as e:
            settings.parse_settings("integrations: A" + "b" * 40000 + "\n")
        self.assertIn("not 'A" + "b" * 199 + "...'", str(e.exception))

    def test_long_name_with_no_folder(self):
        (_, error), = integrations.integration_errors([], ["n" * 40000], "solo-sdd/config")
        self.assertTrue(error.startswith("n" * 200 + "...: listed in integrations of solo-sdd/config, "), error[:300])

    def test_long_numbers(self):
        self.write("# c\n")
        rows = (("dispatch.limit", "1000000000", "a whole number from 1 of at most 9 digits"),
                ("dispatch.limit", "7" * 5000, "a whole number from 1 of at most 9 digits"),
                ("ui.widths", "390, 1000000000", "whole numbers from 1 of at most 9 digits"),
                ("ui.widths", "390," + "7" * 5000, "whole numbers from 1 of at most 9 digits"))
        for key, value, why in rows:
            code, out = self.config("set", key, value)
            self.assertEqual((code, self.read()), (1, "# c\n"), key + " " + value[:20])
            self.assertTrue(out.startswith("%s takes %s" % (key, why)), out[:300])
        self.assertEqual(self.config("set", "dispatch.limit", "0" * 5000 + "3"), (0, "dispatch.limit: 3\n"))
        self.assertEqual(self.read(), "# c\ndispatch.limit: 3\n")

    def test_unknown_agent_of_init(self):
        for raw in ("\x1b" + "z" * 40000, "\udcff", " "):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = cli.main(["init", self.dir, "--yes", "--set", "agents=" + raw])
            self.assertNotEqual(code, 0)
            self.assertIn("unknown agent ", out.getvalue())
            out.getvalue().encode("utf-8")
            self.assertNotIn("\x1b", out.getvalue())
            self.assertNotIn("z" * 200, out.getvalue())

    def test_two_values_of_one_key_of_init(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cli.main(["init", self.dir, "--yes", "--set", "delivery.base=m" + "z" * 40000, "--set", "delivery.base=b"])
        self.assertNotEqual(code, 0)
        self.assertIn("delivery.base given twice: m" + "z" * 199 + "... and b\n", out.getvalue())
        with contextlib.redirect_stdout(out):  # one that is not printable is refused by itself
            code = cli.main(["init", self.dir, "--yes", "--set", "delivery.base=m\x1b" + "z" * 40000, "--set", "delivery.base=b"])
        self.assertNotEqual(code, 0)
        self.assertIn("not 'm\\x1b" + "z" * 198 + "...'\n", out.getvalue())

    def test_agents_md_not_utf8(self):
        path = os.path.join(self.dir, "AGENTS.md")
        with open(path, "wb") as f:
            f.write(b"# p\n\xff\n")
        for write in (False, True):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(cli.migrate_agents(self.dir, write), 1)
            self.assertEqual(out.getvalue().count("\n"), 1)
            self.assertIn("AGENTS.md: not UTF-8", out.getvalue())
        with open(path, "rb") as f:
            self.assertEqual(f.read(), b"# p\n\xff\n")


NAMES = st.sampled_from(["delivery.base", "delivery.promote", "delivery.branch-prefix", "delivery.owner-only", "git.ignore",
                         "worktree.paths", "checklist.x.file", "checklist.x.paths"])
UNPRINTABLE = st.characters().filter(lambda c: not c.isprintable())


def check_unprintable(key, c):
    try:
        settings.check_value(key, "a%sb" % c)
    except settings.SettingsError as e:
        assert str(e).startswith(key) and str(e).endswith("not 'a%sb'" % settings.shown(c)), str(e)
    else:
        raise AssertionError("%s takes %r" % (key, c))


class UnprintableInNamesAndPaths(ConfigDir):
    """Requirement: Unprintable characters in names and paths."""

    def test_unprintable_characters_in_names_and_paths(self):
        for text, shown in (("delivery.base: ma\0in", "ma\\x00in"), ("checklist.x.file: a\0b.md", "a\\x00b.md"),
                            ("git.ignore: build\x1b[31mx", "build\\x1b[31mx")):
            with self.assertRaises(settings.SettingsError) as e:
                settings.parse_settings(text + "\n")
            self.assertTrue(str(e.exception).startswith("solo-sdd/config:1: %s takes " % text.partition(":")[0]), str(e.exception))
            self.assertTrue(str(e.exception).endswith("not '%s'" % shown), str(e.exception))
        self.write("# c\n")
        code, out = self.cli("set", "delivery.base", "main\x1bx")
        self.assertEqual((code, "not 'main\\x1bx'" in out, self.read()), (1, True, "# c\n"), out)

    @hsettings(max_examples=200, deadline=None)
    @given(NAMES, UNPRINTABLE)
    def test_unprintable_characters_in_names_and_paths_property(self, key, c):
        check_unprintable(key, c)

    def test_two_characters_only_fail_the_property(self):
        def two(v):
            return "\0" in v or "\x1b" in v

        @hsettings(max_examples=200, deadline=None, database=None, report_multiple_bugs=False, phases=FOUND)
        @given(NAMES, UNPRINTABLE)
        def mutant(key, c):
            check_unprintable(key, c)
        with mock.patch.object(settings, "bad_name", two), mock.patch.object(settings, "bad_path", two), \
                self.assertRaises(AssertionError):
            mutant()


# the process paths with a name in place of each placeholder
TREE = tuple(p.replace("<capability>", "cap").replace("<change>", "chg").replace("<top>", "top").replace("<...>", "n/m")
             for p in settings.KEPT)
PART = st.one_of(st.sampled_from(["**", "**", "*", "***", "solo-sdd", "changes", "specs", "chg", "AGENTS.md", "x"]),
                 st.lists(st.one_of(st.sampled_from(["*", "**", "*" * 40, "?", ".", "s", "a", "md"]),
                                    st.text("*?.adegmnopsx", min_size=1, max_size=3)), min_size=1, max_size=6).map("".join))
# at most one run of 40 `**` parts: git itself takes seconds for two of them
LOOSE = st.builds(lambda head, run, tail, end: "/".join(head + run + tail) + end, st.lists(PART, max_size=2),
                 st.sampled_from([[], ["**"] * 40, ["*?" * 20]]), st.lists(PART, min_size=1, max_size=2) | st.just([]),
                 st.sampled_from(["", "/"])).filter(lambda i: i.strip("/") and not settings.bad_path(i))


@st.composite
def near(draw):
    """A process path with some of its first parts as one run of `**` and others with asterisks in them: it hides much."""
    parts = draw(st.sampled_from(TREE)).strip("/").split("/")
    cut = draw(st.integers(0, len(parts) - 1))
    tail = [draw(st.sampled_from([p, p, "*", "*" * 40 + p[-1], p[0] + "*" * 40])) for p in parts[cut:]]
    return "/".join(["**"] * draw(st.sampled_from([1, 2, 40])) + tail) + draw(st.sampled_from(["", "/", "/**"]))


ITEM = near() | LOOSE


@st.composite
def classed(draw):
    """A process path, or its last name, with one or two characters as a class of random pieces that often holds them."""
    text = draw(st.sampled_from([p.rstrip("/") for p in TREE]))
    text = draw(st.sampled_from([text, text.split("/")[-1]]))
    for at in sorted(draw(st.sets(st.integers(0, len(text) - 1), min_size=1, max_size=2)), reverse=True):
        c = text[at]
        pieces = draw(st.lists(st.sampled_from(["[:upper:]", "[:lower:]", "[:punct:]", "[:x:]", "[:", ":", "]", "!", "^", "/", "-",
                                                "a-z", "A-", "[", c, c]), min_size=1, max_size=4))
        text = text[:at] + "[" + "".join(pieces) + draw(st.sampled_from(["]", "]", "]", ""])) + text[at + 1:]
    return text


def collapsed(item):
    """The item with each run of asterisks inside a name as one and consecutive `**` parts as one."""
    folder, out = item.endswith("/"), []
    for part in item[:-1].split("/") if folder else item.split("/"):
        part = "**" if len(part) > 1 and set(part) == {"*"} else re.sub(r"\*+", "*", part)
        if part != "**" or out[-1:] != ["**"]:
            out.append(part)
    return "/".join(out) + ("/" if folder else "")


def check_ignore_item(root, item):
    """The item hides what its collapsed form hides, and no process path git hides by it is missed."""
    short = collapsed(item)
    if ("/" in item[:-1]) == ("/" in short[:-1]):  # `**/**` as `**` has no slash left, so git anchors it no more
        assert settings.ignore_hides(short) == settings.ignore_hides(item), (item, short)
    with open(os.path.join(root, ".gitignore"), "w") as f:
        f.write(item + "\n")
    # a folder without its last slash: `x/**` matches the text `x/`, not the folder x
    r = subprocess.run(["git", "-C", root, "check-ignore", "--no-index", "--stdin"], input="".join(p.rstrip("/") + "\n" for p in TREE),
                       capture_output=True, text=True, timeout=60)
    assert r.returncode in (0, 1), r.stderr
    for path in TREE:
        if path.rstrip("/") not in r.stdout.splitlines():
            continue
        above = [path[:m.end()] for m in re.finditer("/", path)]  # git names a path under a hidden folder too
        assert settings.ignore_hides(item, above + [path]), (item, path)


class LongAsteriskRuns(ConfigDir):
    """Requirements: Long runs of asterisks in the ignore list; Named classes in the ignore list."""

    def tree(self):
        subprocess.run(["git", "init", "-q", self.dir], check=True, stdin=subprocess.DEVNULL)
        for path in TREE:
            full = os.path.join(self.dir, path)
            os.makedirs(full if path.endswith("/") else os.path.dirname(full), exist_ok=True)
            if not path.endswith("/"):
                open(full, "a").close()
        return self.dir

    def test_long_runs_of_asterisks_in_the_ignore_list(self):
        def cpu(item, *args):
            self.write("" if args else "git.ignore: %s\n" % item)
            before = resource.getrusage(resource.RUSAGE_CHILDREN)
            code, out = self.cli(*args or ("get", "git.ignore"))
            self.assertEqual((code, item in out), (0, True), out)
            after = resource.getrusage(resource.RUSAGE_CHILDREN)
            return after.ru_utime + after.ru_stime - before.ru_utime - before.ru_stime
        short = cpu("*x")
        for item in ("*" * 40 + "x", "**/" * 40 + "x"):
            self.assertLess(cpu(item), short + 1, item)
        os.makedirs(os.path.join(self.dir, "solo-sdd", "changes", "n" * 40))
        item = "*?" * 10 + "x"
        self.assertLess(cpu(item, "set", "git.ignore", item), short + 1)

    @marks.slow
    def test_long_runs_of_asterisks_in_the_ignore_list_property(self):
        root = self.tree()

        @hsettings(max_examples=marks.examples(60), deadline=None)
        @given(ITEM)
        def holds(item):
            check_ignore_item(root, item)
        holds()

    @marks.slow
    def test_a_dropped_part_fails_the_property(self):
        root, real = self.tree(), settings.ignore_hits

        @hsettings(max_examples=marks.examples(300, 150), deadline=None, database=None, report_multiple_bugs=False, phases=FOUND)
        @given(ITEM)
        def mutant(item):
            check_ignore_item(root, item)
        with mock.patch.object(settings, "ignore_hits", lambda parts, names, named: real(
                [p for p in parts if p != "**"] or parts, names, named)), self.assertRaises(AssertionError):
            mutant()

    @marks.slow
    def test_named_classes_in_the_ignore_list_property(self):
        root = self.tree()

        @hsettings(max_examples=marks.examples(60), deadline=None)
        @given(classed())
        def holds(item):
            check_ignore_item(root, item)
        holds()

    @marks.slow
    def test_a_reader_without_names_fails_the_property(self):
        root, real = self.tree(), settings.class_end

        @hsettings(max_examples=marks.examples(300, 150), deadline=None, database=None, report_multiple_bugs=False, phases=FOUND)
        @given(classed())
        def mutant(item):
            check_ignore_item(root, item)
        with mock.patch.object(settings, "class_end", lambda text, i: real(text.replace("[:", "[."), i)), \
                self.assertRaises(AssertionError):
            mutant()


class ConfigNotUtf8(ConfigDir):
    """Requirement: A settings file that is not UTF-8. The stand tests/stands/config-broken-values.py runs the scripts."""
    BAD = b"delivery.base: \xff\xfe\n"

    def files(self):
        out = {}
        for d, dirs, names in os.walk(self.dir):
            dirs[:] = [n for n in dirs if n != ".git"]
            for n in dirs + names:
                path = os.path.join(d, n)
                with open(path, "rb") if n in names else io.BytesIO() as f:
                    out[os.path.relpath(path, self.dir)] = f.read()
        return out

    def test_a_settings_file_that_is_not_utf8(self):
        for args in (("init", "-q"), ("commit", "-q", "--allow-empty", "-m", "x")):
            subprocess.run([*GIT, "-C", self.dir, *args], check=True, stdin=subprocess.DEVNULL)
        with open(self.cfg, "wb") as f:
            f.write(self.BAD)
        before = self.files()
        for args in (("config", "list"), ("config", "get", "delivery.base"), ("config", "set", "mode", "team"),
                     ("ignore", "--write"), ("validate", "--all"), ("init", "--yes"), ("review-rules",)):
            r = subprocess.run([sys.executable, "-m", "solo_sdd", *args], cwd=self.dir, capture_output=True, text=True,
                               env=dict(os.environ, PYTHONPATH=REPO), stdin=subprocess.DEVNULL, timeout=60)
            out = r.stdout + r.stderr
            self.assertEqual(r.returncode, 1, (args, out))
            self.assertRegex(out, r"solo-sdd/config\b.*not UTF-8", args)
            self.assertNotIn("codec", out, args)
            self.assertEqual(self.files(), before, args)


def check_refused(key, value):
    """A refusal names at most the first 200 characters of the value, escaped; a number over 9 digits is refused."""
    v = value.strip()
    try:
        settings.check_value(key, value)
    except settings.SettingsError as e:
        cut = "".join(c if c.isprintable() else settings.shown(c) for c in v[:200]) + ("..." if len(v) > 200 else "")
        assert str(e).isprintable(), str(e)
        assert str(e).endswith("not '%s'" % cut), (str(e), cut)
    else:
        assert key not in ("dispatch.limit", "ui.widths") or all(len(i.strip().lstrip("0")) <= 9 for i in v.split(",")), v


def check_refused_line(line):
    try:
        settings.parse_settings(line + "\n")
    except settings.SettingsError as e:
        assert str(e).isprintable(), str(e)
        s = line.strip()
        assert len(s) <= 200 or settings.shown(s[:201]) not in str(e), str(e)


class RefusedTextProperty(unittest.TestCase):
    """Requirements: A refused value is shown short and escaped; A long number is refused (property)."""
    TEXTS = st.builds(lambda head, c, n: (head + c * n)[:n], st.text(ODD, max_size=6), st.sampled_from("zZ \x1b"),
                      st.sampled_from([1, 5, 199, 200, 201, 5000]))
    DIGITS = st.builds(lambda zeros, n, tail: "0" * zeros + "7" * n + tail, st.sampled_from([0, 1, 5000]),
                       st.sampled_from([1, 9, 10, 4301]), st.sampled_from(["", ",390"]))
    KEYS = st.sampled_from(["dispatch.limit", "ui.widths", "integrations", "delivery.base", "delivery.mode", "ui.extensions",
                            "delivery.pr-title", "reply.language", "agents.review-model", "worktree.paths"])

    @hsettings(max_examples=300, deadline=None)
    @given(KEYS, TEXTS | DIGITS)
    def test_a_refused_value_is_shown_short_and_escaped_property(self, key, value):
        check_refused(key, value)

    @hsettings(max_examples=150, deadline=None)
    @given(TEXTS, st.sampled_from(["", ": x", ".paths: /x"]))
    def test_a_refused_line_is_shown_short_and_escaped_property(self, text, tail):
        check_refused_line("checklist." + text + tail)

    def test_mutants_fail_the_property(self):
        def no_limit(text, low=1):
            return 1 if text.isascii() and text.isdigit() else None
        for name, broken in (("shown", lambda text: text), ("REFUSED_MAX", 10 ** 6), ("whole", no_limit)):
            @hsettings(max_examples=300, deadline=None, database=None, report_multiple_bugs=False)
            @given(self.KEYS, self.TEXTS | self.DIGITS)
            def mutant(key, value):
                check_refused(key, value)
            with self.subTest(name), mock.patch.object(settings, name, broken), self.assertRaises(AssertionError):
                mutant()


if __name__ == "__main__":
    unittest.main()
