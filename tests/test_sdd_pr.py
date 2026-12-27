"""Checks sdd_pr.py: open, wait (with code scanning alerts), merge, ship, land on fake gh and git (first in PATH); ship and land also on real git."""
import atexit
import functools
import importlib.util
import io
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata
import unittest
import marks
import shared_repo
from cpu_clock import cpu  # the work bounds read CPU time, which load does not grow; the waits read wall time
from unittest import mock

from hypothesis import example, given, settings, strategies as st

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "global/sdd_pr.py"
WT_SCRIPT = SCRIPT.parent / "sdd_worktree.py"
URL = "https://github.com/o/r/pull/7"
NO_SETTINGS = tempfile.mkdtemp()  # the main folder of in-process calls: never the settings of the repository running the tests
atexit.register(shutil.rmtree, NO_SETTINGS, True)
_spec = importlib.util.spec_from_file_location("sdd_pr", SCRIPT)
sp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sp)

STUB = f"""#!{sys.executable}
import json, os, sys
d = os.environ["FAKE_DIR"]
name, a = os.path.basename(sys.argv[0]), sys.argv[1:]
open(d + "/journal", "a").write(json.dumps([name] + a) + "\\n")
def sc(f, default=None):
    try:
        return json.load(open(d + "/" + f))
    except OSError:
        return default
fj = sc("fail.json")
if fj and fj["token"] in " ".join(a):
    sys.stderr.write("boom " + fj["token"] + "\\n")
    sys.exit(fj["code"])
if name == "git":
    if "--git-common-dir" in a:
        print(d + "/main/.git")
    elif "--show-current" in a:
        print("main")
    elif "rev-parse" in a:
        print("change/x")
    elif "log" in a:
        print("own title")
elif a[:2] == ["pr", "list"]:
    print(json.dumps(sc("list.json", [])))
elif a[:2] == ["pr", "create"]:
    print("{URL}")
elif a[:2] == ["pr", "checks"]:
    seq = sc("checks.json", ["none"])
    try:
        n = int(open(d + "/n").read())
    except OSError:
        n = 0
    open(d + "/n", "w").write(str(n + 1))
    r = seq[min(n, len(seq) - 1)]
    if r == "none":
        sys.stderr.write("no checks reported\\n")
        sys.exit(1)
    print(json.dumps(r))
elif a[:2] == ["run", "view"]:
    sys.stdout.write(open(d + "/log.txt").read())
elif a[:2] == ["pr", "view"]:
    if os.path.exists(d + "/viewfail.txt"):
        sys.stderr.write("TLS handshake timeout\\n")
        sys.exit(1)
    seq = sc("view.json", [{{"headRefOid": "abc123", "headRefName": "change/x", "baseRefName": "main",
                            "state": "OPEN", "title": "PR title"}}])
    try:
        n = int(open(d + "/vn").read())
    except OSError:
        n = 0
    open(d + "/vn", "w").write(str(n + 1))
    r = seq[min(n, len(seq) - 1)]
    if os.path.exists(d + "/body.txt"):  # the body a pr edit stored, as GitHub keeps it
        r["body"] = open(d + "/body.txt").read()
    print(json.dumps(r))
elif a[:2] == ["pr", "edit"]:
    open(d + "/body.txt", "w").write(a[a.index("--body") + 1])
elif a[:1] == ["api"]:
    if a[1].endswith("/reviews"):  # PR reviews: one JSON object per line as the --jq filter prints them; reviews.txt is raw
        if os.path.exists(d + "/reviews.txt"):
            sys.stdout.write(open(d + "/reviews.txt").read())
        else:
            for row in sc("reviews.json", []):
                print(json.dumps(row))
        sys.exit(0)
    if a[1] == "--paginate":  # PR files: one JSON object per line; files.txt is the raw output
        if os.path.exists(d + "/files.txt"):
            sys.stdout.write(open(d + "/files.txt").read())
        else:
            for row in sc("files.json", []):
                print(json.dumps(row))
        sys.exit(0)
    if a[1] == "repos/o/r/pulls/7":  # .changed_files; count.txt is the raw output, else the rows of the list
        if os.path.exists(d + "/countfail.txt"):
            sys.stderr.write("gh: Bad Gateway (HTTP 502)\\n")
            sys.exit(1)
        print(open(d + "/count.txt").read() if os.path.exists(d + "/count.txt") else len(sc("files.json", [])))
        sys.exit(0)
    if "/contents/AGENTS.md?ref=" in a[1]:  # the head copy: head.txt (raw bytes), absent with nohead.txt, else as in main
        if os.path.exists(d + "/nohead.txt"):
            sys.stderr.write("gh: Not Found (HTTP 404)\\n")
            sys.exit(1)
        f = d + "/head.txt"
        f = f if os.path.exists(f) else d + "/main/AGENTS.md"
        sys.stdout.buffer.write(open(f, "rb").read() if os.path.exists(f) else b"")
        sys.exit(0)
    if "/contents/" in a[1] or "/git/trees/" in a[1] and "AGENTS.md" not in a[-1]:
        # heads.json: path -> [mode, text] of the other head files; a tree's answer is its entry as "<mode> <sha>"
        import re, urllib.parse
        heads = sc("heads.json", {{}})
        if "/contents/" in a[1]:
            mode, text = heads.get(urllib.parse.unquote(a[1].split("/contents/")[1].split("?ref=")[0]), ["", None])
            if text is None:
                sys.stderr.write("gh: Not Found (HTTP 404)\\n")
                sys.exit(1)
            sys.stdout.write(text)
            sys.exit(0)
        folder = a[1].split("/git/trees/")[1]
        path = (folder[2:] + "/" if folder.startswith("T:") else "") + json.loads(re.search(r'== (".*"[)])', a[-1]).group(1)[:-1])
        if path in heads:
            print(heads[path][0] + " blob")
        elif any(x.startswith(path + "/") for x in heads):
            print("040000 T:" + path)
        sys.exit(0)
    if "/git/trees/" in a[1]:  # the mode of the head AGENTS.md
        print(open(d + "/mode.txt").read() if os.path.exists(d + "/mode.txt") else "100644")
        sys.exit(0)
    if "/code-scanning/" in a[1]:
        cf = sc("alertsfail.json")
        if cf:  # like gh api: the response body in stdout, "gh: <text> (HTTP <code>)" in stderr
            print(json.dumps({{"message": cf["message"], "status": str(cf["status"]),
                              "documentation_url": "https://docs.github.com/rest/code-scanning/code-scanning"}}))
            sys.stderr.write("gh: " + cf["message"] + " (HTTP " + str(cf["status"]) + ")\\n")
            sys.exit(1)
        print(open(d + "/alerts.json").read() if os.path.exists(d + "/alerts.json") else "[]")
        sys.exit(0)
    if "/branches/" in a[1]:
        f = d + ("/rules" if "/rules/" in a[1] else "/branch")
        if os.path.exists(f + "fail.txt"):  # a text starting with "gh: " is the stderr of gh as it is
            t = open(f + "fail.txt").read()
            sys.stderr.write(t if t.startswith("gh: ") else "gh: Forbidden (HTTP 403)\\n")
            sys.exit(1)
        print(open(f + ".json").read() if os.path.exists(f + ".json") else "[]" if "/rules/" in a[1] else "{{}}")
        sys.exit(0)
    if a[1] == "repos/o/r":  # the default branch; default.json: the answer, null: the request fails
        name = sc("default.json", "main")
        if name is None:
            sys.stderr.write("gh: Bad Gateway (HTTP 502)\\n")
            sys.exit(1)
        print(name)
        sys.exit(0)
    if a[1:3] in (["-X", "PUT"], ["-X", "DELETE"]):
        m = sc("merge.json" if a[2] == "PUT" else "delete.json", {{"code": 0, "err": ""}})
        sys.stderr.write(m["err"])
        sys.exit(m["code"])
    print(sc("behind.json", 0))
elif a[:2] == ["pr", "merge"]:
    sys.stderr.write("base branch policy prohibits the merge; use --admin\\n")
    sys.exit(1)
"""


def chk(bucket, link="", name="t", state=None):
    return {"name": name, "state": state or bucket.upper(), "bucket": bucket, "link": link}


LINK = "https://github.com/o/r/actions/runs/555/job/9"


class Env:
    def __init__(self, **files):
        self.d = pathlib.Path(tempfile.mkdtemp())
        bin_ = self.d / "bin"
        bin_.mkdir()
        for n in ("gh", "git"):
            (bin_ / n).write_text(STUB)
            (bin_ / n).chmod(0o755)
        for f, v in files.items():
            (self.d / f.replace("_", ".", 1)).write_text(v if isinstance(v, str) else json.dumps(v))
        self.env = dict(os.environ, PATH=f"{bin_}:{os.environ['PATH']}", FAKE_DIR=str(self.d))

    def run(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True,
                              timeout=30, stdin=subprocess.DEVNULL, env=self.env)

    def journal(self):
        p = self.d / "journal"
        return [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []

    def calls(self, name, *prefix):
        return [c for c in self.journal() if c[0] == name and c[1:1 + len(prefix)] == list(prefix)]

    def close(self):
        shutil.rmtree(self.d, ignore_errors=True)


class Base(unittest.TestCase):
    def env(self, **files):
        e = Env(**files)
        self.addCleanup(e.close)
        return e


class Open(Base):
    def setUp(self):
        self.wt = tempfile.mkdtemp()  # gh runs in the worktree folder, it must exist
        self.addCleanup(shutil.rmtree, self.wt, True)

    def test_new_pr(self):
        e = self.env()
        r = e.run("open", self.wt, "main", "Title")
        self.assertEqual((r.returncode, r.stdout.strip()), (0, f"PR #7 {URL}"), r.stderr)
        c = e.calls("gh", "pr", "create")[0]
        for pair in (["--base", "main"], ["--head", "change/x"], ["--title", "Title"]):
            self.assertIn(pair[1], c[c.index(pair[0]) + 1:c.index(pair[0]) + 2])
        self.assertNotIn("--draft", c, "delivery.draft off by default: a ready PR")
        push = e.calls("git", "-C", self.wt, "push")[0]
        self.assertEqual(push[4:], ["-u", "origin", "HEAD"])
        self.assertNotIn("--force", push)

    def test_existing_pr(self):
        e = self.env(list_json=[{"number": 42, "url": "https://github.com/o/r/pull/42"}])
        r = e.run("open", self.wt, "main", "T")
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "PR #42 https://github.com/o/r/pull/42"))
        self.assertEqual(e.calls("gh", "pr", "create"), [])


class Wait(Base):
    def wait(self, e, timeout="2"):
        return e.run("wait", URL, "--timeout", timeout, "--interval", "0.05")

    def test_green(self):
        e = self.env(checks_json=[[chk("pending")], [chk("pass"), chk("skipping")]])
        r = self.wait(e, timeout="10")  # the summary arrives on the second poll; a margin for a slow fake start
        self.assertEqual((r.returncode, r.stdout.strip()), (0, f"PR #7 {URL} CI: green"))
        self.assertEqual(e.calls("gh", "pr", "checks")[0][3], URL)

    def test_red(self):
        log = "\n".join(f"job\tstep\t2026-01-01T10:00:0{i}.1Z noise {i}" for i in range(30))
        log += "\njob\tstep\t2026-01-01T10:00:09.1Z FAIL: test_lines (x.T)\n"
        e = self.env(checks_json=[[chk("fail", LINK)]], log_txt=log)
        r = self.wait(e)
        self.assertEqual(r.returncode, 3)
        out = r.stdout.splitlines()
        self.assertEqual(out[0], f"PR #7 {URL} CI: red")
        self.assertIn("FAIL: test_lines (x.T)", out)
        self.assertLessEqual(len(out) - 1, 20)
        self.assertFalse(any("2026-01-01" in x or "step" in x for x in out))
        self.assertEqual(e.calls("gh", "run", "view")[0][3:], ["555", "-R", "o/r", "--log-failed"])  # without -R gh looks for the repository in the current folder

    def test_each_red_sign(self):
        for sign in ("ERROR: x", "FAILED (failures=1)", "AssertionError: y"):
            e = self.env(checks_json=[[chk("fail", LINK)]], log_txt=f"job\tstep\t2026-01-01T10:00:00Z {sign}\n")
            r = self.wait(e)
            self.assertEqual(r.returncode, 3, sign)
            self.assertIn(sign, r.stdout)

    def test_infra_no_test_sign(self):
        e = self.env(checks_json=[[chk("cancel", LINK)]],
                     log_txt="job\tstep\t2026-01-01T10:00:00Z Error: The runner has received a shutdown signal\n")
        r = self.wait(e)
        self.assertEqual(r.returncode, 4)
        self.assertEqual(r.stdout.splitlines()[0], f"PR #7 {URL} CI: infra")

    def test_infra_no_checks(self):
        r = self.wait(self.env(), timeout="0.3")
        self.assertEqual((r.returncode, r.stdout.splitlines()[0]), (4, f"PR #7 {URL} CI: infra"))

    def test_red_while_other_pending(self):
        e = self.env(checks_json=[[chk("pending"), chk("fail", LINK)]], log_txt="job\tstep\tFAIL: test_x (x.T)\n")
        r = self.wait(e, timeout="5")
        self.assertEqual(r.returncode, 3, r.stdout)

    def test_red_keeps_last_lines(self):
        log = "".join(f"job\tstep\tFAIL: test_{i} (x.T)\n" for i in range(40)) + "job\tstep\tFAILED (failures=40)\n"
        r = self.wait(self.env(checks_json=[[chk("fail", LINK)]], log_txt=log))
        out = r.stdout.splitlines()
        self.assertEqual(len(out) - 1, 20)
        self.assertEqual(out[-1], "FAILED (failures=40)")

    def test_infra_timeout_pending(self):
        r = self.wait(self.env(checks_json=[[chk("pending")]]), timeout="0.3")
        self.assertEqual(r.returncode, 4)


TITLE = "PR title"
RULES = [{"type": "update", "ruleset_id": 1},
         {"type": "required_status_checks", "ruleset_id": 2,
          "parameters": {"strict_required_status_checks_policy": False,
                         "required_status_checks": [{"context": TITLE, "integration_id": 15368}]}}]
STUCK_LINE = f"required check did not start: {TITLE}"
WARNING = "warning: branch rules not read, required checks not checked"
DONE = chk("pass", name="Checks")


class RequiredChecks(Base):
    def wait(self, e, timeout="5", stuck="0.2"):
        return e.run("wait", URL, "--timeout", timeout, "--interval", "0.05", "--stuck", stuck)

    def assert_stuck(self, r):
        self.assertEqual((r.returncode, r.stdout.splitlines()),
                         (4, [f"PR #7 {URL} CI: infra", STUCK_LINE]), r.stderr)

    def assert_warned_green(self, r, msg=None):
        self.assertEqual((r.returncode, r.stdout.strip()), (0, f"PR #7 {URL} CI: green"), msg)
        self.assertEqual(r.stderr.strip(), WARNING, msg)

    def test_stuck_pending(self):
        self.assert_stuck(self.wait(self.env(rules_json=RULES, checks_json=[[DONE, chk("pending", name=TITLE, state="QUEUED")]])))

    def test_missing(self):  # green on the previous code
        self.assert_stuck(self.wait(self.env(rules_json=RULES, checks_json=[[DONE]])))

    def test_missing_classic(self):
        e = self.env(branch_json={"protected": True, "protection": {"required_status_checks": {"contexts": [TITLE], "checks": []}}},
                     checks_json=[[DONE]])
        self.assert_stuck(self.wait(e))
        self.assertFalse([c for c in e.calls("gh", "api") if "/protection" in c[2]])  # 404 and admin rights

    def test_missing_classic_checks_field(self):
        e = self.env(branch_json={"protection": {"required_status_checks": {"checks": [{"context": TITLE, "app_id": None}]}}},
                     checks_json=[[DONE]])
        self.assert_stuck(self.wait(e))

    def test_arrives_in_time(self):
        e = self.env(rules_json=RULES, checks_json=[[DONE], [DONE, chk("pass", name=TITLE)]])
        r = self.wait(e, stuck="2")
        self.assertEqual((r.returncode, r.stderr), (0, ""), r.stdout)
        self.assertEqual(len([c for c in e.calls("gh", "api") if "/branches/" in c[2]]), 2)  # the rules are read once per wait

    def test_required_skipping_is_green(self):
        r = self.wait(self.env(rules_json=RULES, checks_json=[[DONE, chk("skipping", name=TITLE)]]))
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_running_is_not_stuck(self):
        running = [DONE, chk("pending", name=TITLE, state="IN_PROGRESS")]
        e = self.env(rules_json=RULES, checks_json=[running] * 8 + [[DONE, chk("pass", name=TITLE)]])
        r = self.wait(e, stuck="0.05")
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_running_hits_timeout_only(self):
        e = self.env(rules_json=RULES, checks_json=[[DONE, chk("pending", name=TITLE, state="IN_PROGRESS")]])
        r = self.wait(e, timeout="0.4", stuck="0.05")
        self.assertEqual((r.returncode, r.stdout.splitlines()[1]), (4, "timeout: checks did not finish"))

    @marks.slow
    def test_other_pending_keeps_waiting(self):  # the stuck deadline counts from when the others finished
        e = self.env(rules_json=RULES, checks_json=[[chk("pending", name="Checks")]] * 8 + [[DONE]])
        r = self.wait(e, stuck="0.3")
        self.assert_stuck(r)
        self.assertGreater(len(e.calls("gh", "pr", "checks")), 8)

    def test_general_timeout_names_stuck(self):
        self.assert_stuck(self.wait(self.env(rules_json=RULES, checks_json=[[DONE]]), timeout="0.2", stuck="300"))

    def test_no_checks_at_all_names_required(self):  # there is no failed run: the dispatcher needs a name, not "no checks"
        self.assert_stuck(self.wait(self.env(rules_json=RULES), timeout="0.2", stuck="300"))

    def test_no_checks_waits_stuck_limit(self):  # with required checks an empty list waits the stuck deadline, not 180 s
        with mock.patch.object(sp, "checks", return_value=([], "")), \
                mock.patch.object(sp, "required_checks", return_value={TITLE}), \
                mock.patch("sys.stdout", new_callable=io.StringIO) as out:
            t = time.monotonic()
            code = sp.cmd_wait(URL, 5, 0.02, 0.4, root=NO_SETTINGS, no_checks=0.05)
        self.assertEqual((code, out.getvalue().splitlines()[1]), (4, STUCK_LINE))
        self.assertGreaterEqual(time.monotonic() - t, 0.4)

    def test_default_limits(self):
        with mock.patch.object(sp, "cmd_wait") as w, mock.patch.object(sp, "main_folder", return_value=NO_SETTINGS):
            sp.main(["wait", URL])
        w.assert_called_once_with(URL, 1200.0, 15.0, 300.0)

    def test_no_required_no_warning(self):
        e = self.env(branch_json={"protected": True, "protection": {"enabled": False, "required_status_checks":
                                  {"checks": [], "contexts": [], "enforcement_level": "off"}}},
                     rules_json=RULES[:1], checks_json=[[DONE]])
        r = self.wait(e)
        self.assertEqual((r.returncode, r.stdout.strip(), r.stderr), (0, f"PR #7 {URL} CI: green", ""))

    def test_required_failed_is_red(self):
        e = self.env(rules_json=RULES, checks_json=[[DONE, chk("fail", LINK, name=TITLE)]], log_txt="job\tstep\tFAIL: t\n")
        self.assertEqual(self.wait(e).returncode, 3)

    def test_rules_unreadable(self):
        for fail in ("rulesfail_txt", "branchfail_txt", "viewfail_txt"):
            self.assert_warned_green(self.wait(self.env(checks_json=[[DONE]], **{fail: "1"})), fail)

    @marks.slow
    def test_rules_hostile(self):
        for bad in ('{"type": "required', "", "null", "7", '"text"', {"message": "x"}, [1], [None],
                    [{"no_type": 1}], [{"type": "required_status_checks"}],
                    [{"type": "required_status_checks", "parameters": None}],
                    [{"type": "required_status_checks", "parameters": {"required_status_checks": 3}}],
                    [{"type": "required_status_checks", "parameters": {"required_status_checks": [{}]}}],
                    [{"type": "required_status_checks", "parameters": {"required_status_checks": [{"context": 5}]}}],
                    [{"type": "required_status_checks", "parameters": {"required_status_checks": [{"context": ["x"]}]}}]):
            self.assert_warned_green(self.wait(self.env(rules_json=bad, checks_json=[[DONE]])), bad)

    @marks.slow
    def test_branch_hostile(self):
        for bad in ("{", "[]", '"x"', {"protection": 1}, {"protection": {"required_status_checks": 1}},
                    {"protection": {"required_status_checks": {"contexts": 5}}},
                    {"protection": {"required_status_checks": {"contexts": TITLE}}},
                    {"protection": {"required_status_checks": {"contexts": [{}]}}}):
            self.assert_warned_green(self.wait(self.env(branch_json=bad, checks_json=[[DONE]])), bad)

    def test_branch_name_quoted(self):
        for name, path in (("release/1.0", "release/1.0"), ("a#b?c", "a%23b%3Fc")):
            e = self.env(view_json=[{"baseRefName": name}], checks_json=[[DONE]])
            self.assertEqual(self.wait(e).returncode, 0)
            self.assertEqual([c[2] for c in e.calls("gh", "api") if "/branches/" in c[2]],
                             [f"repos/o/r/rules/branches/{path}?per_page=100", f"repos/o/r/branches/{path}"])


ROWS = st.lists(st.fixed_dictionaries({
    "name": st.sampled_from("abcd"),
    "bucket": st.sampled_from(["pass", "skipping", "pending", "fail", "cancel"]),
    "state": st.sampled_from(["QUEUED", "IN_PROGRESS", "SUCCESS", ""]),
}), max_size=6)


class Verdict(unittest.TestCase):
    @settings(max_examples=500, deadline=None)
    @given(rows=ROWS, required=st.sets(st.sampled_from("abcde")), sec=st.sampled_from([0, 299, 300, 301, 1200]))
    def test_required_checks_in_ci_wait_property(self, rows, required, sec):
        pending = [r for r in rows if r["bucket"] == "pending"]
        bad = any(r["bucket"] in ("fail", "cancel") for r in rows)
        passed = all(any(r["name"] == n for r in rows) and all(
            r["bucket"] in ("pass", "skipping") for r in rows if r["name"] == n) for n in required)
        quiet = all(r["name"] in required and r["state"] != "IN_PROGRESS" for r in pending)
        if bad:
            want = "bad"
        elif rows and not pending and passed:
            want = "green"
        elif quiet and not passed:
            want = "stuck" if sec >= 300 else None
        else:
            want = None
        self.assertEqual(sp.ci_verdict(rows, required, sec, 300), want)


def alert(n, rule="js/bad-code-sanitization", path="src/check.ts", line=102, text="Code construction depends on an improperly sanitized value."):
    return {"number": n, "state": "open", "rule": {"id": rule, "description": "Improper code sanitization"},
            "most_recent_instance": {"ref": "refs/pull/7/merge", "location": {"path": path, "start_line": line},
                                     "message": {"text": text}}}


ALERTS_API = "repos/o/r/code-scanning/alerts?ref=refs/pull/7/merge&state=open&per_page=100"
GREEN_LINE = f"PR #7 {URL} CI: green"
CODEQL_LINE = f"PR #7 {URL} CI: codeql"
UNCHECKED = "code scanning alerts not checked"


class CodeScanning(Base):
    """Code scanning in CI wait: code scanning alerts after green checks."""

    def wait(self, e):
        return e.run("wait", URL, "--timeout", "5", "--interval", "0.05")

    def scans(self, e):
        return [c for c in e.calls("gh", "api") if "/code-scanning/" in c[2]]

    def test_open_alert(self):  # Open alert; green on the previous code
        e = self.env(checks_json=[[DONE]], alerts_json=[alert(28)])
        r = self.wait(e)
        self.assertEqual((r.returncode, r.stdout.splitlines()), (8, [
            CODEQL_LINE, "#28 js/bad-code-sanitization src/check.ts:102 Code construction depends on an improperly sanitized value."]),
            r.stderr)

    def test_query_ref_merge(self):  # a query with the ref of the PR merge commit, once, after green checks
        e = self.env(checks_json=[[chk("pending")], [chk("pending")], [DONE]])
        self.assertEqual(self.wait(e).returncode, 0)
        self.assertEqual([c[2] for c in self.scans(e)], [ALERTS_API])
        journal = e.journal()
        self.assertEqual(journal[-1][2], ALERTS_API)  # after the last checks poll
        self.assertEqual(len(e.calls("gh", "pr", "checks")), 3)

    @marks.slow
    def test_not_asked_when_not_green(self):
        for checks, log in (([[chk("fail", LINK)]], "job\tstep\tFAIL: t\n"), ([[chk("cancel", LINK)]], "job\tstep\tshutdown\n")):
            e = self.env(checks_json=checks, log_txt=log, alerts_json=[alert(1)])
            self.assertIn(self.wait(e).returncode, (3, 4))
            self.assertEqual(self.scans(e), [])
        e = self.env(checks_json=[[chk("pending")]], alerts_json=[alert(1)])
        self.assertEqual(e.run("wait", URL, "--timeout", "0.3", "--interval", "0.05").returncode, 4)
        self.assertEqual(self.scans(e), [])

    def test_no_alerts(self):
        r = self.wait(self.env(checks_json=[[DONE]], alerts_json=[]))
        self.assertEqual((r.returncode, r.stdout.splitlines(), r.stderr), (0, [GREEN_LINE], ""))

    @marks.slow
    def test_scanning_off(self):  # Scanning not enabled / Signs of disabled scanning
        for status, message in ((403, "Advanced Security must be enabled for this repository to use code scanning."),
                                (403, "Code scanning is not enabled for this repository. Please enable code scanning in the repository settings."),
                                (404, "no analysis found"), (404, "Not Found")):
            e = self.env(checks_json=[[DONE]], alertsfail_json={"status": status, "message": message})
            r = self.wait(e)
            self.assertEqual((r.returncode, r.stdout.splitlines(), r.stderr), (0, [GREEN_LINE], ""), message)

    @marks.slow
    def test_other_failure(self):  # Query failure / Another query failure; no line on the previous code
        for status, message in ((500, "Server Error"), (502, "Bad Gateway"),
                                (403, "Resource not accessible by integration"),  # the response body has a link to code-scanning
                                (403, "API rate limit exceeded for user ID 1.")):
            e = self.env(checks_json=[[DONE]], alertsfail_json={"status": status, "message": message})
            r = self.wait(e)
            self.assertEqual((r.returncode, r.stdout.splitlines()), (0, [GREEN_LINE, UNCHECKED]), message)

    @marks.slow
    def test_hostile_body(self):  # a 200 response that is not a list of alerts also means "not checked"
        for bad in ("{", "", "null", "7", '"text"', {"message": "x"}, [1], [None], ["x"],
                    [{"number": 1, "most_recent_instance": "x"}], [{"number": 1, "rule": 5}]):
            r = self.wait(self.env(checks_json=[[DONE]], alerts_json=bad))
            self.assertEqual((r.returncode, r.stdout.splitlines()), (0, [GREEN_LINE, UNCHECKED]), bad)

    def test_many_alerts(self):  # Many alerts
        r = self.wait(self.env(checks_json=[[DONE]], alerts_json=[alert(i) for i in range(1, 46)]))
        out = r.stdout.splitlines()
        self.assertEqual((r.returncode, out[0], len(out) - 1), (8, CODEQL_LINE, 20))
        self.assertEqual([x.split()[0] for x in out[1:]], [f"#{i}" for i in range(1, 21)])

    def test_multiline_text_is_one_line(self):
        r = self.wait(self.env(checks_json=[[DONE]], alerts_json=[alert(3, text="first\nsecond\r\n  third fourth")]))
        self.assertEqual((r.returncode, r.stdout.splitlines()[1:]),
                         (8, ["#3 js/bad-code-sanitization src/check.ts:102 first second third fourth"]))

    def test_missing_fields(self):
        r = self.wait(self.env(checks_json=[[DONE]], alerts_json=[{"number": 4}]))
        self.assertEqual((r.returncode, r.stdout.splitlines()[1:]), (8, ["#4 ? ?:?"]))

    def test_rules_warning_and_alerts(self):  # a warning about rules does not change the codeql summary
        r = self.wait(self.env(checks_json=[[DONE]], rulesfail_txt="1", alerts_json=[alert(5)]))
        self.assertEqual((r.returncode, r.stdout.splitlines()[0], r.stderr.strip()), (8, CODEQL_LINE, WARNING))

    @settings(max_examples=200, deadline=None)
    @given(n=st.integers(0, 60), texts=st.lists(st.text(max_size=400), min_size=1, max_size=4))
    @example(n=45, texts=["x" * 300])
    @example(n=21, texts=["a\nb\nc"])
    def test_code_scanning_in_ci_wait_line_limit(self, n, texts):
        alerts = [alert(i, text=texts[i % len(texts)]) for i in range(1, n + 1)]
        reply = subprocess.CompletedProcess([], 0, json.dumps(alerts), "")
        with mock.patch.object(sp, "checks", return_value=([DONE], "")), \
                mock.patch.object(sp, "required_checks", return_value=set()), \
                mock.patch.object(sp, "sh", return_value=reply) as sh, \
                mock.patch("sys.stdout", new_callable=io.StringIO) as out:
            code = sp.cmd_wait(URL, 5, 0.01, root=NO_SETTINGS)  # sh is mocked: no git for the main folder
        lines = out.getvalue().splitlines()
        self.assertEqual(sh.call_args.args, ("gh", "api", ALERTS_API))
        self.assertLessEqual(len(lines) - 1, 20)
        self.assertEqual(code == 8, n > 0)
        if n:
            self.assertEqual((code, lines[0]), (8, CODEQL_LINE))
            self.assertEqual([x.split()[0] for x in lines[1:]], [f"#{i}" for i in range(1, min(n, 20) + 1)])
        else:
            self.assertEqual((code, lines), (0, [GREEN_LINE]))


GREEN = [[chk("pass"), chk("skipping")]]
OPEN = {"headRefOid": "abc123", "headRefName": "change/x", "baseRefName": "main", "state": "OPEN", "author": {"login": "owner"}}
MERGE_API = "repos/o/r/pulls/7/merge"


class Merge(Base):
    def merge(self, *extra, how="squash", **files):
        files.setdefault("checks_json", GREEN)
        e = self.env(**files)
        return e, e.run("merge", URL, how, "abc123", *extra)

    def puts(self, e):
        return e.calls("gh", "api", "-X", "PUT")

    def no_merge(self, e):
        self.assertEqual(e.calls("gh", "pr", "merge"), [])
        self.assertEqual(self.puts(e), [])

    def fields(self, e):
        c = self.puts(e)[0]
        return c[4], [x for x in c[5:] if "=" in x]

    def test_owner_bypass_squash(self):  # PR closed by a rule with an owner bypass
        e, r = self.merge()
        self.assertEqual((r.returncode, r.stdout.strip()), (0, f"PR #7 {URL} merged (squash)"), r.stderr)
        self.assertEqual(len(self.puts(e)), 1)
        path, f = self.fields(e)
        self.assertEqual(path, MERGE_API)
        for x in ("merge_method=squash", "sha=abc123", "commit_title=PR title (#7)"):
            self.assertIn(x, f)
        self.assertEqual(e.calls("gh", "pr", "merge"), [])
        self.assertEqual(len(e.calls("gh", "api", "-X", "DELETE")), 1)
        self.assertEqual(e.calls("gh", "api", "-X", "DELETE")[0][4], "repos/o/r/git/refs/heads/change/x")

    @marks.slow
    def test_ci_not_green(self):  # CI not green
        for bad in ("fail", "pending", "cancel"):
            e, r = self.merge(checks_json=[[chk("pass"), chk(bad)]])
            self.assertEqual(r.returncode, 1, bad)
            self.assertIn("CI not green", r.stderr)
            self.no_merge(e)

    def test_no_checks(self):  # No checks
        e = self.env()
        r = e.run("merge", URL, "squash", "abc123")
        self.assertEqual(r.returncode, 1)
        self.assertIn("CI not green", r.stderr)
        self.no_merge(e)

    def test_github_refused(self):  # GitHub refused
        e, r = self.merge(merge_json={"code": 1, "err": "gh: Head branch was modified (HTTP 409)\n"})
        self.assertEqual(r.returncode, 1)
        self.assertIn("Head branch was modified", r.stderr)
        self.assertEqual((r.stdout, e.calls("gh", "api", "-X", "DELETE")), ("", []))

    def test_delete_failed(self):  # Could not delete the branch
        e, r = self.merge(delete_json={"code": 1, "err": "gh: Server Error (HTTP 500)\n"})
        self.assertEqual(r.returncode, 0)
        lines = r.stdout.splitlines()
        self.assertEqual(lines[0], f"PR #7 {URL} merged (squash)")
        self.assertTrue(lines[1].startswith("branch change/x not deleted: "), r.stdout)
        self.assertEqual(len(lines), 2)

    @marks.slow
    def test_delete_already_gone(self):
        for code in (404, 422):
            e, r = self.merge(delete_json={"code": 1, "err": f"gh: Reference does not exist (HTTP {code})\n"})
            self.assertEqual((r.returncode, r.stdout.strip()), (0, f"PR #7 {URL} merged (squash)"), code)

    def test_fork_branch_kept(self):  # PR branch from a fork
        e, r = self.merge(view_json=[dict(OPEN, title="T", isCrossRepository=True)])
        self.assertEqual((r.returncode, r.stdout.strip()), (0, f"PR #7 {URL} merged (squash)"), r.stderr)
        self.assertEqual(e.calls("gh", "api", "-X", "DELETE"), [])

    @marks.slow
    def test_empty_title(self):  # Empty title
        for t in ("", "   "):
            e, r = self.merge(view_json=[dict(OPEN, title=t)])
            self.assertEqual(r.returncode, 1, repr(t))
            self.assertIn("title", r.stderr)
            self.no_merge(e)
        e, r = self.merge("--title", "")
        self.assertEqual(r.returncode, 1)
        self.no_merge(e)

    def test_view_failed(self):  # gh pr view failed
        e, r = self.merge(viewfail_txt="x")
        self.assertEqual(r.returncode, 1)
        self.assertIn("TLS handshake timeout", r.stderr)
        self.no_merge(e)

    def test_title_from_local_commit(self):  # Title from the local commit
        e, r = self.merge("--title", "fix(222-ooxml): read templates")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("commit_title=fix(222-ooxml): read templates (#7)", self.fields(e)[1])

    def test_the_number_is_already_there(self):  # The number is already there
        for title, want in (("Add stats (#7)", "Add stats (#7)"), ("Add stats (#6)", "Add stats (#6) (#7)")):
            with self.subTest(title):
                e, r = self.merge("--title", title)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertIn("commit_title=" + want, self.fields(e)[1])

    def test_rebase_no_title(self):
        e, r = self.merge(how="rebase", view_json=[dict(OPEN, title="")])
        self.assertEqual(r.returncode, 0, r.stderr)
        f = self.fields(e)[1]
        self.assertIn("merge_method=rebase", f)
        self.assertFalse([x for x in f if x.startswith("commit_title")])

    def test_merge_method(self):
        e, r = self.merge(how="merge")
        self.assertEqual(r.returncode, 0, r.stderr)
        f = self.fields(e)[1]
        self.assertIn("merge_method=merge", f)
        self.assertIn("commit_title=PR title (#7)", f)

    def test_behind_before_ci(self):  # order: behind before CI
        e, r = self.merge(behind_json=2, checks_json=[[chk("fail")]])
        self.assertEqual(r.returncode, 5)
        self.no_merge(e)

    def test_already_merged(self):
        e = self.env(view_json=[dict(OPEN, headRefOid="zzz", state="MERGED")])
        r = e.run("merge", URL, "squash", "abc123")
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "PR #7 merged (already)"))
        self.no_merge(e)

    def test_hash_not_head(self):
        e = self.env()
        r = e.run("merge", URL, "squash", "other")
        self.assertEqual(r.returncode, 1)
        self.assertIn("hash other is not the PR head (abc123)", r.stderr)
        self.no_merge(e)

    def test_behind(self):
        e, r = self.merge(behind_json=2)
        self.assertEqual(r.returncode, 5)
        self.assertIn("behind 2", r.stdout)
        self.assertEqual(e.calls("gh", "api", "repos/o/r/compare/main...abc123")[0][2], "repos/o/r/compare/main...abc123")
        self.no_merge(e)

    def test_branch_names_encoded(self):  # A branch name with a hash; A base branch name with a hash
        for head, base, head_path, base_path in (("change/fix#2", "main", "change/fix%232", "main"),
                                                 ("change/50%", "rel#1", "change/50%25", "rel%231")):
            e, r = self.merge(view_json=[dict(OPEN, headRefName=head, baseRefName=base, title="T")])
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual([c[2] for c in e.calls("gh", "api") if "/compare/" in c[2]],
                             [f"repos/o/r/compare/{base_path}...abc123"])
            self.assertEqual(e.calls("gh", "api", "-X", "DELETE")[0][4], f"repos/o/r/git/refs/heads/{head_path}")


def frow(name, patch=None, prev=None):
    return {"filename": name, "previous_filename": prev, "patch": patch}


def agents(*items):
    return "# p\n\n## Delivery\n\n- Mode: pr\n" + "".join(f"- {x}\n" for x in items) + "\n## Other\n- Owner only: `x/**`\n"


RULE = "Owner only: `global/*.py`, `docs/**`"
PATCH_RULE = "@@ -5,1 +5,1 @@\n-- Owner only: `a`, `b`\n+- Owner only: `a`\n"


PREP_ITEM = "- Prepare: `sh x.sh`\n"
MERGED_PREP = "## Working copy\n\n" + PREP_ITEM
# the item is plain text at the end of ## Notes and a setting once that heading is dropped
NOTES = "# p\n\n## Working copy\n\ntext\n\n## Notes\n\n" + "".join("line %d\n" % n for n in range(9))


class OwnerOnlyPaths(Base):
    """Checks PR files against the "Owner only:" paths and .github/workflows before the merge request."""
    puts, no_merge = Merge.puts, Merge.no_merge

    def gate(self, files, agents_md=RULE, **kw):
        e = self.env(files_json=files, checks_json=GREEN, **kw)
        if agents_md:  # None/False: no file, the main AGENTS.md is unreadable
            (e.d / "main").mkdir()
            (e.d / "main/AGENTS.md").write_text(agents(agents_md))
        return e, e.run("merge", URL, "squash", "abc123")

    def waits(self, e, r, *paths):
        self.assertEqual(r.returncode, 8, r.stderr)
        self.assertEqual(r.stdout.strip(), "PR #7 waits for the owner: " + ", ".join(paths))
        self.no_merge(e)
        self.assertEqual(e.calls("gh", "api", "repos/o/r/compare/main...abc123"), [])  # before the behind check
        self.assertEqual(e.calls("gh", "pr", "checks"), [])

    def test_ci_edit(self):
        e, r = self.gate([frow(".github/workflows/ci.yml")], None)
        self.waits(e, r, ".github/workflows/ci.yml")

    def test_ci_edit_with_owner_rule(self):
        e, r = self.gate([frow(".github/workflows/ci.yml"), frow("README.md")])
        self.waits(e, r, ".github/workflows/ci.yml")

    def test_owner_path_star(self):
        e, r = self.gate([frow("global/work_hooks.py"), frow("README.md")])
        self.waits(e, r, "global/work_hooks.py")

    def test_owner_path_double_star(self):
        e, r = self.gate([frow("docs/a/b.md"), frow("docs/x.md")])
        self.waits(e, r, "docs/a/b.md", "docs/x.md")

    def test_star_stays_in_name(self):
        e, r = self.gate([frow("global/sub/x.py"), frow("global/x.pyc"), frow("xglobal/a.py")])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(self.puts(e)), 1)

    def test_no_match_merges(self):
        e, r = self.gate([frow("README.md"), frow("skills/a/SKILL.md")])
        self.assertEqual((r.returncode, r.stdout.strip()), (0, f"PR #7 {URL} merged (squash)"), r.stderr)

    def test_agents_without_rule_merges(self):
        e, r = self.gate([frow("AGENTS.md", "@@ -1 +1 @@\n-a\n+b\n")], None)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_rule_edit_in_patch(self):
        e, r = self.gate([frow("AGENTS.md", PATCH_RULE)])
        self.waits(e, r, "AGENTS.md («Owner only:»)")

    def test_other_agents_edit_merges(self):
        e, r = self.gate([frow("AGENTS.md", "@@ -1 +1 @@\n-Mode: pr\n+Mode: prod\n @@ Owner only: untouched\n")])
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_agents_without_patch(self):
        e, r = self.gate([frow("AGENTS.md")])
        self.waits(e, r, "AGENTS.md («Owner only:»)")

    def test_head_item(self):
        """Requirement: Owner check of the head item and carried files: the head's AGENTS.md is compared, not the patch
        lines (the stand proves A renamed Delivery heading)."""
        whole, patch = agents(RULE), "@@ -1 +1 @@\n-a\n+b\n"
        row = frow("AGENTS.md", patch)
        for name, files, kw in (
                ("heading added above", [row], dict(head_txt=whole.replace("- Owner", "## Notes\n- Owner", 1))),
                ("renamed away", [frow("old/AGENTS.md", patch, "AGENTS.md")], dict(nohead_txt="1")),
                ("not UTF-8", [row], dict(head_txt=whole))):
            with self.subTest(name):
                e = self.env(files_json=files, checks_json=GREEN, **kw)
                if name == "not UTF-8":
                    (e.d / "head.txt").write_bytes(whole.encode().replace(b"docs/**", b"docs/\xff**", 1))
                (e.d / "main").mkdir()
                (e.d / "main/AGENTS.md").write_text(whole)
                (e.d / "main/solo-sdd").mkdir()  # overrides the «Mode:» item, so a head without it differs in one item
                (e.d / "main/solo-sdd/config").write_text("delivery.mode: pr\n")
                self.waits(e, e.run("merge", URL, "squash", "abc123"), "AGENTS.md («Owner only:»)")
                self.assertEqual(e.calls("gh", "api")[2][2], "repos/o/r/contents/AGENTS.md?ref=abc123")

    def test_head_copy_failed(self):
        """Requirement: Owner check of the head item and carried files, scenario The head AGENTS.md cannot be fetched."""
        e, r = self.gate([frow("AGENTS.md", "@@ -1 +1 @@\n-a\n+b\n")], fail_json={"token": "/contents/", "code": 1})
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("not merged: head AGENTS.md: boom", r.stderr)
        self.no_merge(e)

    def test_main_agents_unreadable(self):  # CI only: an owner path passes
        e, r = self.gate([frow("global/work_hooks.py")], False)
        self.assertEqual(r.returncode, 0, r.stderr)
        e, r = self.gate([frow("AGENTS.md")], False)
        self.assertEqual(r.returncode, 0, r.stderr)
        e, r = self.gate([frow(".github/workflows/ci.yml"), frow("AGENTS.md")], False)
        self.waits(e, r, ".github/workflows/ci.yml")

    def test_main_agents_not_utf8(self):
        e = self.env(files_json=[frow("global/a.py")], checks_json=GREEN)
        (e.d / "main").mkdir()
        (e.d / "main/AGENTS.md").write_bytes(b"\xff\xfe## \x80")
        self.assertEqual(e.run("merge", URL, "squash", "abc123").returncode, 0)

    def test_rename_from_protected(self):
        e, r = self.gate([frow("old/place.py", prev="docs/a.md")])
        self.waits(e, r, "docs/a.md")

    def test_rename_into_protected(self):
        e, r = self.gate([frow(".github/workflows/x.yml", prev="ci.yml")])
        self.waits(e, r, ".github/workflows/x.yml")

    @marks.slow
    def test_hostile_gh(self):
        cases = {"fail": dict(fail_json={"token": "/files", "code": 1}),
                 "not json": dict(files_txt="oops\n"),
                 "array": dict(files_txt="[1, 2]\n"),
                 "no filename": dict(files_txt='{"patch": "x"}\n'),
                 "filename number": dict(files_txt='{"filename": 5}\n'),
                 "null": dict(files_txt="null\n")}
        for name, kw in cases.items():
            e = self.env(checks_json=GREEN, **kw)
            r = e.run("merge", URL, "squash", "abc123")
            self.assertEqual(r.returncode, 1, (name, r.stderr))
            self.assertIn("not merged: PR files", r.stderr, name)
            self.no_merge(e)

    def test_whole_list_of_changed_files(self):
        """Requirement: Whole list of changed files: rows are counted, not names; a shorter list decides nothing, also
        with an owner-only path in it; a longer one (a push between the two answers) does not refuse."""
        renamed = [frow("new.py", prev="old.py"), frow("README.md")]
        many = [frow("a%d.py" % i, prev="b%d.py" % i if i < 1000 else None) for i in range(2999)] + [frow("docs/x.md")]
        for name, files, count, code in (("the cap", many, 3001, 1), ("a rename", renamed, 2, 0),
                                         ("a push in between", renamed, 1, 0)):
            with self.subTest(name):
                e, r = self.gate(files, count_txt=str(count))
                self.assertEqual(r.returncode, code, r.stdout + r.stderr)
                if code:
                    self.assertIn("not merged: PR files: 3000 of 3001: the list is not whole, GitHub lists at most 3,000 "
                                  "files; a person merges such a pull request on GitHub", r.stderr)
                    self.no_merge(e)

    def test_count_not_read(self):
        """Requirement: Whole list of changed files, scenario A count that cannot be read."""
        for text in (None, "", "null", "true", "-1", "1.0", "1e3", "many", "1\n1", "9" * 5000):
            with self.subTest(text and text[:10]):
                kw = dict(countfail_txt="x") if text is None else dict(count_txt=text)
                e, r = self.gate([frow("README.md")], **kw)
                self.assertEqual(r.returncode, 1, r.stdout)
                self.assertIn("not merged: PR files: count not read: ", r.stderr)
                self.no_merge(e)

    def test_odd_names_do_not_match(self):
        e, r = self.gate([frow("docs ../x"), frow("a..b/x"), frow(".github/workflowsX/a")])
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_hostile_path(self):
        """Requirement: Owner check of the head item and carried files, scenario A hostile path in the file list."""
        for row in (frow("a b/../global/x.py"), frow("global/..\n/x.py"), frow("x\ry"), frow("ok.py", prev="../x")):
            with self.subTest(row):
                e, r = self.gate([frow("README.md"), row])
                self.assertEqual(r.returncode, 1, r.stdout)
                self.assertIn("not merged: unsafe path: " + repr(row["previous_filename"] or row["filename"]), r.stderr)
                self.no_merge(e)

    def test_pagination_flag(self):
        e, r = self.gate([frow("README.md")])
        self.assertEqual(e.calls("gh", "api", "--paginate", "repos/o/r/pulls/7/files")[0][4], "--jq")

    def gate_config(self, files, config, agents_md=RULE):
        e = self.env(files_json=files, checks_json=GREEN)
        (e.d / "main/solo-sdd").mkdir(parents=True)
        (e.d / "main/solo-sdd/config").write_text(config)
        if agents_md:
            (e.d / "main/AGENTS.md").write_text(agents(agents_md))
        return e, e.run("merge", URL, "squash", "abc123")

    def test_config_paths_replace_the_item(self):
        """Requirement: Owner-only paths gate (the stand proves Owner paths from the config): the file value replaces
        the AGENTS.md item, a path outside it merges."""
        e, r = self.gate_config([frow("global/x.py"), frow("README.md")], "delivery.owner-only: deploy/**\n")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_a_pr_edits_the_config(self):
        """Requirement: Owner-only paths gate (the stand proves A PR edits the config): renamed away from it, or matched
        by a pattern too, it is named once."""
        e, r = self.gate_config([frow("solo-sdd/old", prev="solo-sdd/config"), frow("docs/a.md")], "")
        self.waits(e, r, "docs/a.md", "solo-sdd/config")
        e, r = self.gate_config([frow("solo-sdd/config")], "delivery.owner-only: solo-sdd/**\n", None)
        self.waits(e, r, "solo-sdd/config")

    def test_broken_settings(self):
        """Requirement: Owner-only paths gate, scenario Broken settings: code 1, no fall back to fewer paths."""
        e, r = self.gate_config([frow("deploy/prod.yml")], "delivery.owner-only: deploy/**\nbroken line\n")
        self.assertEqual(r.returncode, 1)
        self.assertIn("solo-sdd/config:2", r.stderr)
        self.no_merge(e)

    def test_other_spellings_and_folders_above(self):
        """Requirements: Owner check of other path spellings, Owner check of folders above an owner path, Owner check of
        a folder in place of a protected file: a row per scenario, named after it (the stand owner-gate-names.py proves the link with land-local)."""
        notes, long = "notes/private/**", "notes/PRIVATE/" + "x" * 100_000
        for name, owner, paths, hits in (
                ("Another letter case", notes, ["notes/Private/new.md"], ["notes/Private/new.md"]),
                ("Another letter case of the built-in paths", "", ["Solo-SDD/config", ".GitHub/workflows/x.yml"],
                 [".GitHub/workflows/x.yml", "Solo-SDD/config"]),
                ("Another normalization form", "docs/caf\u00e9.md", ["docs/cafe\u0301.md"], ["docs/cafe\u0301.md"]),
                ("Combining marks in another order", "docs/\u1fb4.md", ["docs/\u03b1\u0345\u0301.md"],
                 ["docs/\u03b1\u0345\u0301.md"]),
                ("A wildcard before a combining mark", "docs/cafe*", ["docs/cafe\u0301.md", "docs/CAF\u00c9.md"],
                 ["docs/CAF\u00c9.md", "docs/cafe\u0301.md"]),
                ("A name that only looks alike", notes, ["notes/private\uff0fnew.md"], []),
                ("A name that cannot be printed", notes, ["notes/private/a\ud800.md", "notes/private/\x1b[2J"],
                 ["notes/private/\\x1b[2J", "notes/private/a\\ud800.md"]),
                ("A name of 100,000 characters", notes, [long], [long]),
                ("Two letters for one", "docs/stra\u00dfe", ["docs/STRASSE"], ["docs/STRASSE"]),
                ("A link in place of the settings folder", "", ["solo-sdd"], ["solo-sdd"]),
                ("Folders above an owner path", notes + ", secret.md",
                 ["notes", "Notes", "notes/private", "notes/other.md", "notes2", "README.md"],
                 ["Notes", "notes", "notes/private"]),
                ("A folder in place of the file", "secret.md", ["Secret.md/x"], ["Secret.md/x"]),
                ("A neighbour", "secret.md", ["secret.md.bak", "docs/secret.md"], []),
                ("A folder in place of the settings file", "", ["Solo-SDD/config/x"], ["Solo-SDD/config/x"]),
                ("A pattern that starts with a wildcard", "**/secret.md", ["README.md", "docs"], [])):
            with self.subTest(name):
                e, r = self.gate_config([frow(p) for p in paths], f"delivery.owner-only: {owner}\n" if owner else "", None)
                if hits:
                    self.waits(e, r, *hits)
                else:
                    self.assertEqual((r.returncode, len(self.puts(e))), (0, 1), r.stdout + r.stderr)

    def test_another_spelling_of_agents(self):
        """Requirement: Owner check of other path spellings, scenario Another spelling of AGENTS.md; another folder's
        file is no hit."""
        e, r = self.gate([frow("agents.md"), frow("x/agents.md")])
        self.waits(e, r, "agents.md")
        e, r = self.gate([frow("agents.md")], None)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_settings_in_agents(self):
        """Requirement: Owner check of settings in AGENTS.md; Requirement: Owner check of the head item and carried
        files, scenario The main AGENTS.md is unreadable; Requirement: Owner check of other path spellings, scenario
        Another spelling of AGENTS.md: a row per scenario, then a hostile head next to a new «Prepare:» item."""
        work, prep, limit = "\n## Working copy\n\n- Paths: `notes`\n", "- Prepare: `sh x.sh`\n", "- Orchestrators: "
        whole, only = agents("Merge: squash", RULE) + work, "## Working copy\n\n" + prep
        cmds = "\n## Commands\n\n- Loopback: needed\n"
        bad = whole.encode() + b"\n## Lessons\n- \xff\n"
        paths, new, merge = (f"AGENTS.md ({k})" for k in ("worktree.paths", "worktree.prepare", "delivery.merge"))
        squashed, owner = whole.replace("Merge: squash", "Merge: merge"), whole.replace(", `docs/**`", "")
        tab = whole.replace("- Owner", "- \tOwner")  # the settings reader takes it, owner_rule does not
        for name, main, head, config, hit in (
                ("A new copied path", whole, whole.replace("`notes`", "`notes`, `secret`"), "", paths),
                ("A new command", whole, whole + prep, "", new),
                ("Two items, one hit", whole, squashed + prep, "", "AGENTS.md (delivery.merge, worktree.prepare)"),
                ("A new loopback", whole, whole + cmds, "", "AGENTS.md (dispatch.loopback)"),
                ("An edited Merge item", whole, squashed, "", merge),
                ("An overridden item", whole, squashed, "delivery.merge: squash\n", None),
                ("The owner item stays", whole, owner, "delivery.owner-only: x\n", "AGENTS.md («Owner only:»)"),
                ("The owner item after a tab", tab, tab.replace(", `docs/**`", ""), "", "AGENTS.md («Owner only:»)"),
                ("Other text", whole + cmds, cmds + whole + "\n## Lessons\n- one\n", "", None),
                ("Not UTF-8 main, a new command", bad, whole + prep, "", new),
                ("Not UTF-8 main, a lesson", bad, whole + "\n## Lessons\n- one\n", "", None),
                ("No main AGENTS.md", None, only, "", new),
                ("No main AGENTS.md, no items", None, "# p\n", "", None),
                ("Unopenable main", "link", only, "", new),
                ("Unopenable main, no items", "link", "# p\n", "", None),
                ("Hostile: not UTF-8", whole, whole.encode() + prep.encode() + b"- After refresh: `\xff`\n", "",
                 "AGENTS.md (worktree.after-refresh, worktree.prepare)"),
                ("Hostile: 5,000 digits", whole, whole + limit + "9" * 5000 + "\n" + prep, "", new),
                ("Hostile: a line of 1 MB", whole, whole + "- Paths: " + "`" * 1_000_001 + "\n" + prep, "", new),
                ("Hostile: an unclosed backquote", whole, whole + "- Shared: `\n" + prep, "", new)):
            with self.subTest(name):
                e = self.env(files_json=[frow("AGENTS.md", "@@ -1 +1 @@\n-a\n+b\n")], checks_json=GREEN)
                (e.d / "head.txt").write_bytes(head if isinstance(head, bytes) else head.encode())
                (e.d / "main/solo-sdd").mkdir(parents=True)
                (e.d / "main/solo-sdd/config").write_text(config)
                if main == "link":
                    (e.d / "main/AGENTS.md").symlink_to("AGENTS.md")  # a loop: it exists and cannot be opened
                elif main is not None:
                    (e.d / "main/AGENTS.md").write_bytes(main if isinstance(main, bytes) else main.encode())
                r = e.run("merge", URL, "squash", "abc123")
                if hit:
                    self.waits(e, r, hit)
                else:
                    self.assertEqual((r.returncode, len(self.puts(e))), (0, 1), r.stdout + r.stderr)
        for mode, code, out in (("120000", 8, "waits for the owner: AGENTS.md (not a regular file)"), ("", 1, "head AGENTS.md: mode: no answer")):
            with self.subTest("A link in place of AGENTS.md", mode=mode):
                e, r = self.gate([frow("AGENTS.md", "@@ -1 +1 @@\n-a\n+b\n")], None, head_txt="docs/rules.md", mode_txt=mode)
                self.assertEqual(r.returncode, code, r.stdout + r.stderr)
                self.assertIn(out, r.stdout + r.stderr)
                self.no_merge(e)
        for text, config, hits in ((only, "", ["agents.md"]), (only, "worktree.prepare: true\n", ["agents.md"]), ("# p\n", "", [])):
            with self.subTest("Another spelling of AGENTS.md", text=text, config=config), tempfile.TemporaryDirectory() as d:
                pathlib.Path(d, "AGENTS.md").write_text(text)
                pathlib.Path(d, "solo-sdd").mkdir()
                pathlib.Path(d, "solo-sdd/config").write_text(config)
                self.assertEqual(sp.owner_paths(d, ["agents.md"], None, lambda f: text, None), hits)

    def linked(self, links, files, main_files, heads, **kw):
        """merge of a PR changing files, in a main folder with these links and files; heads: path -> text or (mode, text)."""
        heads = {k: v if isinstance(v, tuple) else ("100644", v) for k, v in heads.items()}
        e = self.env(files_json=[frow(f) for f in files], checks_json=GREEN, heads_json=heads, **kw)
        (e.d / "main").mkdir()
        for name, text in main_files.items():
            (e.d / "main" / name).parent.mkdir(parents=True, exist_ok=True)
            (e.d / "main" / name).write_text(text)
        for name, to in links.items():
            (e.d / "main" / name).parent.mkdir(parents=True, exist_ok=True)
            (e.d / "main" / name).symlink_to(to.replace("MAIN", str(e.d / "main")))
        return e, e.run("merge", URL, "squash", "abc123")

    def test_settings_under_another_name(self):
        """Requirement: Settings under another name of AGENTS.md: a row per scenario of merge, hostile chains last."""
        plain, prep = "# p\n\n## Working copy\n\n- one\n", "# p\n\n## Working copy\n\n- Prepare: `sh x.sh`\n"
        rules, one, new = "docs/rules.md", {"AGENTS.md": "docs/rules.md"}, " (worktree.prepare)"
        chain, folder = {"AGENTS.md": "a.md", "a.md": rules}, {"AGENTS.md": rules, "docs": "set"}
        no_file = " (not a regular file)"
        for name, links, files, main, heads, hits in (
                ("The target", one, [rules], {rules: plain}, {rules: prep}, [rules + new]),
                ("The target, not there yet", one, [rules], {}, {rules: prep}, [rules + new]),
                ("The owner item of the target", one, [rules], {rules: agents("Owner only: `x`")}, {rules: agents()},
                 [rules + " («Owner only:»)"]),
                ("An absolute target inside", {"AGENTS.md": "MAIN/docs/rules.md"}, [rules], {rules: plain}, {rules: prep}, [rules + new]),
                ("A chain, the end", chain, [rules], {rules: plain}, {rules: prep}, [rules + new]),
                ("A chain, a link points elsewhere", chain, ["a.md"], {rules: plain}, {"a.md": ("120000", "b.md")}, ["a.md" + no_file]),
                ("A chain, another spelling", chain, ["Docs/Rules.md"], {rules: plain}, {"Docs/Rules.md": prep}, ["Docs/Rules.md" + new]),
                ("A linked folder, the file", folder, ["set/rules.md"], {"set/rules.md": plain}, {"set/rules.md": prep},
                 ["set/rules.md" + new]),
                ("A linked folder, the link", folder, ["docs"], {"set/rules.md": plain}, {"docs": ("120000", "other")}, ["docs" + no_file]),
                ("The way leaves the folder and comes back", {"AGENTS.md": "../main/a.md", "a.md": rules}, ["a.md"], {rules: plain},
                 {"a.md": ("120000", "evil.md")}, ["a.md" + no_file]),
                ("The folder by another name", {"../other": "main", "AGENTS.md": "MAIN/../other/a.md", "a.md": rules}, ["a.md"],
                 {rules: plain}, {"a.md": ("120000", "evil.md")}, ["a.md" + no_file]),
                ("../ after a linked folder", {"AGENTS.md": "MAIN/docs/../rules.md", "docs": "deep/set"}, ["docs", "deep/rules.md"],
                 {"deep/set/x": "", "deep/rules.md": plain}, {"docs": ("120000", "other"), "deep/rules.md": prep},
                 ["docs" + no_file, "deep/rules.md" + new]),
                ("../ after a folder", {"AGENTS.md": "a/docs/../rules.md"}, ["a/docs/x", "a/docs", "a/docs2"],
                 {"a/docs/x": "", "a/rules.md": plain}, {"a/docs": ("120000", "../deep/set")}, ["a/docs", "a/docs/x"]),
                ("../ after a folder, a file in it", {"AGENTS.md": "docs/../rules.md"}, ["docs/x"], {"docs/x": "", "rules.md": plain},
                 {"docs/x": prep}, []),
                ("../ after a folder, its last file removed", {"AGENTS.md": "docs/../rules.md"}, ["docs/x"],
                 {"docs/x": "", "rules.md": prep}, {}, ["docs/x"]),
                ("../ after a folder, one file of two removed", {"AGENTS.md": "docs/../rules.md"}, ["docs/x"],
                 {"docs/x": "", "docs/y": "", "rules.md": prep}, {}, []),
                ("../ after a folder, its file renamed in it", {"AGENTS.md": "docs/../rules.md"}, ["docs/x", "docs/y"],
                 {"docs/x": "", "rules.md": prep}, {"docs/y": ""}, []),
                ("../ after no folder, its first file", {"AGENTS.md": "docs/../rules.md"}, ["docs/x"], {"rules.md": prep},
                 {"docs/x": ""}, ["docs/x"]),
                ("Other text", one, [rules], {rules: prep}, {rules: prep + "\n## Lessons\n\n- one\n"}, []),
                ("Removed", one, [rules], {rules: prep}, {}, [rules + new]),
                ("Made a link", one, [rules], {rules: prep}, {rules: ("120000", "x.md")}, [rules + no_file]),
                ("The folder replaced by a link", one, [rules, "docs"], {rules: prep}, {"docs": ("120000", "set")}, [rules + new, "docs"]),
                ("Another spelling", {}, ["agents.md"], {"AGENTS.md": plain}, {"agents.md": prep}, ["agents.md" + new]),
                ("Another spelling, no main file", {}, ["agents.md"], {}, {"agents.md": prep}, ["agents.md" + new]),
                ("Another spelling, no setting", {}, ["agents.md"], {"AGENTS.md": plain}, {"agents.md": plain}, []),
                ("Another spelling removed", {}, ["agents.md"], {"AGENTS.md": plain}, {}, []),
                ("Another spelling as a link", {}, ["agents.md"], {}, {"agents.md": ("120000", "x.md")}, ["agents.md" + no_file]),
                ("A neighbour of the target", one, ["docs/x.md"], {rules: plain}, {"docs/x.md": prep}, []),
                ("Hostile: a loop", {"AGENTS.md": "a.md", "a.md": "AGENTS.md"}, ["a.md"], {}, {"a.md": prep}, ["a.md" + new]),
                ("Hostile: a growing loop", {"AGENTS.md": "a.md", "a.md": "a.md/x"}, ["a.md"], {}, {"a.md": prep}, ["a.md" + new]),
                ("Hostile: ../ outside", {"AGENTS.md": "../out.md"}, ["out.md"], {"../out.md": plain}, {"out.md": prep}, []),
                ("Hostile: absolute outside", {"AGENTS.md": "/nonexistent/out.md"}, ["nonexistent/out.md"], {},
                 {"nonexistent/out.md": prep}, [])):
            with self.subTest(name):
                e, r = self.linked(links, files, main, heads)
                if hits:
                    self.waits(e, r, *hits)
                else:
                    self.assertEqual((r.returncode, len(self.puts(e))), (0, 1), r.stdout + r.stderr)
        for path, links in ((rules, one), ("agents.md", {})):
            with self.subTest("A head copy that cannot be read", path=path):
                e, r = self.linked(links, [path], {rules: plain}, {path: prep}, fail_json={"token": "/contents/", "code": 1})
                self.assertEqual(r.returncode, 1, r.stdout)
                self.assertIn(f"not merged: head {path}: boom", r.stderr)
                self.no_merge(e)

    def test_settings_file_reached_through_a_link(self):
        """Requirement: Settings file reached through a link: a row per scenario of merge; the stand
        owner-gate-config-link.py proves A link to itself and Another file next to the target."""
        cfg, target, on = "solo-sdd/config", "docs/settings", "worktree.prepare: true\n"
        one = {cfg: "../docs/settings"}
        chain, folder = {cfg: "../docs/a", "docs/a": "../set/b"}, {"solo-sdd": "process"}
        left, at = {cfg: "../docs/../settings"}, {"docs/x": "", "settings": on}
        for name, links, files, main, heads, hits in (
                ("The target of a linked config", one, [target], {target: on}, {}, [target]),
                ("A target that does not exist yet", one, [target], {}, {target: on}, [target]),
                ("A chain, the end", chain, ["set/b"], {"set/b": on}, {}, ["set/b"]),
                ("A chain, a link of the way, another letter case", chain, ["Docs/A"], {"set/b": on}, {}, ["Docs/A"]),
                ("A chain of long links", {cfg: "../" + "./" * 500 + "docs/a", "docs/a": "./" * 500 + "b"}, ["docs/b"], {"docs/b": on},
                 {}, ["docs/b"]),
                ("A linked folder", folder, ["process/config"], {"process/config": on}, {}, ["process/config"]),
                ("A linked folder, another letter case", folder, ["Process/Config"], {"process/config": on}, {}, ["Process/Config"]),
                ("The way made a folder", chain, ["set/b", "set/b/x"], {"set/b": on}, {"set/b/x": ""}, ["set/b", "set/b/x"]),
                ("A link in place of the folder", chain, ["set"], {"set/b": on}, {"set": ("120000", "x")}, ["set"]),
                ("A folder the link leaves, a link in its place", left, ["docs"], at, {"docs": ("120000", "x/y")}, ["docs"]),
                ("A folder the link leaves, its last file", left, ["docs/x"], at, {}, ["docs/x"]),
                ("A folder the link leaves, its first file", left, ["docs/x"], {"settings": on}, {"docs/x": ""}, ["docs/x"]),
                ("A folder the link leaves, another edit", left, ["docs/x"], at, {"docs/x": "new"}, []),
                ("An asterisk in the name of the target", {cfg: "../docs/a*"}, ["docs/a*/x", "docs/ab"], {"docs/a*": on}, {}, ["docs/a*/x"]),
                ("A link out of the folder", {cfg: "../../out"}, ["README.md", "out"], {"../out": on}, {}, [])):
            with self.subTest(name):
                e, r = self.linked(links, files, main, heads)
                if hits:
                    self.waits(e, r, *hits)
                else:
                    self.assertEqual((r.returncode, len(self.puts(e))), (0, 1), r.stdout + r.stderr)

    def test_carried_other_spelling_of_agents(self):
        """Requirement: Owner check of other path spellings: a carried file asks before the merge and before the transfer."""
        with tempfile.TemporaryDirectory() as d:
            main, wt = (os.path.join(d, n) for n in ("main", "wt"))
            for x in (main, wt):
                os.mkdir(x)
                pathlib.Path(x, "AGENTS.md").write_text(agents(RULE))

            def plan(*names):
                self.assertIn(names, ((), ("Agents.md",)))
                return subprocess.CompletedProcess([], 0, "{}" if names else "Agents.md\0x/agents.md\0", "")
            self.assertEqual(sp.owner_paths(main, [], wt, None, plan), ["Agents.md"])
            self.assertEqual(sp.transfer_hits(main, wt, plan), ["Agents.md"])

            # Requirement: Settings of a merged carried AGENTS.md: the text the transfer would write under that name
            for x in (main, wt):
                pathlib.Path(x, "AGENTS.md").write_text("# p\n")

            def merged(*names):
                return subprocess.CompletedProcess([], 0, json.dumps({x: MERGED_PREP for x in names}) if names else "Agents.md\0", "")
            self.assertEqual(sp.owner_paths(main, [], wt, None, merged), ["Agents.md (worktree.prepare)"])
            self.assertEqual(sp.transfer_hits(main, wt, merged), ["Agents.md (worktree.prepare)"])
            for out in ("", "[]", '{"Agents.md": 1}'):  # no texts: a failed check, never a pass
                with self.assertRaises(ValueError):
                    sp.transfer_hits(main, wt, lambda *names: subprocess.CompletedProcess([], 0, out if names else "Agents.md\0", ""))

    def test_unit_helpers(self):
        self.assertIsNone(sp.owner_rule(None))
        self.assertIsNone(sp.owner_rule("## Other\n- Owner only: `x`\n"))
        self.assertEqual(sp.owner_rule(agents(RULE)), "- " + RULE)
        self.assertEqual(sp.owner_rule("## Delivery\n* Owner only: `a`\n"), "* Owner only: `a`")
        self.assertEqual(sp.owner_patterns(None), [sp.CI_PATTERN])
        self.assertEqual(sp.owner_patterns("Owner only: `/a/*.py`, ``, `b`"), [sp.CI_PATTERN, "a/*.py", "b"])
        self.assertEqual(sp.owner_hits(["b", "a", "a", "c"], ["a", "b"]), ["a", "b"])
        self.assertTrue(sp.glob_re("**/*.py").fullmatch("a/b/c.py") and not sp.glob_re("*.py").fullmatch("a/c.py"))
        self.assertIsNone(sp.read_text("/nonexistent/AGENTS.md"))
        self.assertEqual(sp.owner_patterns("Owner only: `./global/*.py`, `/./a`, `.//b`"), [sp.CI_PATTERN, "global/*.py", "a", "b"])
        for pat, path in (("docs/**/*.md", "docs/x.md"), ("**/*.py", "c.py"), ("a/**/b.py", "a/b.py"), ("a/**/b.py", "a/x/y/b.py")):
            self.assertTrue(sp.glob_re(pat).fullmatch(path), (pat, path))
        self.assertFalse(sp.glob_re("a/**/b.py").fullmatch("a/xb.py"))
        two = sp.owner_rule("## Delivery\n- Owner only: `a/*.py`\n- Owner only: `b/**`\n")
        self.assertEqual(sp.owner_hits(["a/x.py", "b/x/y.md", "c"], sp.owner_patterns(two)), ["a/x.py", "b/x/y.md"])
        self.assertEqual(sp.owner_hits(["docs/x.md", "docs/a/b.md", "docsx"], sp.owner_patterns("Owner only: `docs/`")),
                         ["docs/a/b.md", "docs/x.md"])


SEG = st.text(alphabet="ab.-_ ", min_size=0, max_size=4)
LETTERS = "abK\u00e9\u00df\u03c3\u1fb4\u0301\u0323\u0345"  # letters of both cases and combining marks
NAMES = st.lists(st.text(alphabet=LETTERS, min_size=1, max_size=4), min_size=1, max_size=3)
NFD = functools.partial(unicodedata.normalize, "NFD")  # before a case change: \u0345 becomes a letter and keeps its place
RESPELL = [lambda s: NFD(s).upper(), lambda s: NFD(s).lower(), lambda s: NFD(s).swapcase(), NFD,
           functools.partial(unicodedata.normalize, "NFC")]


LINKED = ["a", "b", "docs", "docs/x", "docs/y", "set", "set/b", "process/config", "solo-sdd"]
TARGETS = [up + x for x in LINKED for up in ("", "docs/../", "../main/", "MAIN/")] + ["process", "../out", "/nonexistent/x"]


class OwnerGateProperty(unittest.TestCase):
    @settings(max_examples=400, deadline=None)
    @given(st.sampled_from(TARGETS), st.dictionaries(st.sampled_from(LINKED), st.none() | st.sampled_from(TARGETS)))
    @example("a", {"a": "docs/x", "docs/x": "set/b", "set/b": None})  # red on a walk that stops after the first link
    @example("docs/../a", {"a": None, "docs/x": None})
    @example("docs/../a", {"a": None, "docs/x": None, "docs/y": "solo-sdd"})  # a link to a folder keeps docs
    @example("a", {"solo-sdd": "process", "process/config": None})
    @example("a", {"a": "b", "b": "a"})
    def test_settings_file_reached_through_a_link_property(self, target, layout):
        """Requirement: Settings file reached through a link. The oracle opens the file before and after a deletion."""
        with tempfile.TemporaryDirectory() as d:
            main = os.path.join(os.path.realpath(d), "main")
            pathlib.Path(d, "out").write_text("dispatch.limit: 1\n")

            def build(without=None):
                """The tree as git checks it out, a folder only for its files; the names in it and what an open reads."""
                shutil.rmtree(main, True)
                os.mkdir(main)
                made = []
                for i, (name, to) in enumerate([*sorted(layout.items()), ("solo-sdd/config", target)]):
                    path = os.path.join(main, name)
                    if any(name.startswith(x + "/") or x.startswith(name + "/") for x in made):
                        continue
                    made.append(name)
                    if name == without:
                        continue
                    os.makedirs(os.path.dirname(path), exist_ok=True)
                    if to is None:
                        pathlib.Path(path).write_text(f"dispatch.limit: {i + 2}\n")
                    else:
                        os.symlink(to.replace("MAIN", main) if to[0] in "M/" else "../" * name.count("/") + to, path)
                try:
                    return made, pathlib.Path(main, "solo-sdd/config").read_text()
                except OSError:
                    return made, None
            names, before = build()
            changed = {x for x in names if build(x)[1] != before}
            build()
            try:
                hits = {x for x in names if sp.settings_hits(main, [x], lambda f: None)}
            except OSError:  # a loop or a folder: broken settings, the caller refuses
                self.assertIsNone(before)
                return
            self.assertEqual(sp.settings_hits(main, ["out", "nonexistent/x"], lambda f: None), [])
            self.assertLessEqual(changed, hits)
            if before is not None:
                self.assertEqual(hits, changed)

    @settings(max_examples=200, deadline=None)
    @given(prefix=st.lists(st.text(alphabet="ab.-_", min_size=1, max_size=3), min_size=1, max_size=3),
           rest=st.lists(SEG, min_size=1, max_size=4), seg=st.text(alphabet="ab.-_", min_size=1, max_size=3),
           tail=st.lists(SEG, min_size=1, max_size=3))
    def test_owner_only_paths_gate_property(self, prefix, rest, seg, tail):
        pre = "/".join(prefix)
        self.assertTrue(sp.owner_hits([pre + "/" + "/".join(rest)], [pre + "/**"]))  # any path under prefix/
        deeper = seg + "/" + "/".join(tail[:1]) + "/" + "/".join(tail)  # after seg/ there is another "/"
        name = tail[0].replace("/", "") or "n"
        for path in (f"{pre}/{name}", f"{pre}/x/y/{name}"):  # `**/` covers zero depth too
            self.assertTrue(sp.owner_hits([path], [f"{pre}/**/{name}"]), path)
        self.assertEqual(sp.owner_hits([deeper], [seg + "/*"]), [])
        self.assertTrue(sp.owner_hits([seg + "/" + tail[0].replace("/", "")], [seg + "/*"]))

    @settings(max_examples=200, deadline=None)
    @given(NAMES, st.lists(st.sampled_from(RESPELL), min_size=1, max_size=4), st.text(alphabet=LETTERS, max_size=3))
    def test_owner_check_of_other_path_spellings_property(self, parts, how, mid):
        path = other = "/".join(parts)
        for f in how:
            other = f(other)
        self.assertEqual(sp.owner_hits([other], [path]), [other])
        self.assertEqual(sp.owner_hits([other + "/new.md"], [path + "/**"]), [other + "/new.md"])
        self.assertEqual(sp.owner_hits([other + "2"], [path, path + "/**"]), [])
        written = path + mid + "\u0301"
        self.assertEqual(sp.owner_hits([written], [path + "*\u0301"]), [written])  # `*` before a combining mark

    @settings(max_examples=200, deadline=None)
    @given(NAMES, st.sampled_from(RESPELL), NAMES)
    def test_owner_check_of_a_folder_in_place_of_a_protected_file_property(self, parts, how, rest):
        path = "/".join(parts)
        below = how(path) + "/" + "/".join(rest)
        self.assertEqual(sp.owner_hits([below], [path]), [below])
        self.assertEqual(sp.owner_hits([how(path) + "2/" + "/".join(rest), "2/" + below], [path]), [])

    @settings(max_examples=200, deadline=None)
    @given(NAMES, st.sampled_from(RESPELL), st.sampled_from(["/**", "/*.md", "/a*/b", "/x"]))
    def test_owner_check_of_folders_above_an_owner_path_property(self, parts, how, tail):
        for i in range(1, len(parts) + 1):
            above = how("/".join(parts[:i]))
            self.assertEqual(sp.owner_hits([above, above + "2"], ["/".join(parts) + tail]), [above])
        self.assertEqual(sp.owner_hits([how(x) for x in parts], ["*" + "/".join(parts) + tail]), [])


GITENV = dict(GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
GENV = dict(os.environ, **GITENV)


def g(cwd, *args, check=True):
    p = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, env=GENV,
                       stdin=subprocess.DEVNULL)
    if check and p.returncode:
        raise AssertionError(f"git {args}: {p.stderr}")
    return p.stdout.strip()


def worktree(cmd, main, wt):
    return subprocess.run([sys.executable, str(WT_SCRIPT), cmd, str(main), str(wt)], capture_output=True,
                          text=True, env=GENV, stdin=subprocess.DEVNULL, timeout=30)


def build_ship_land(root):
    """The bare origin, the main folder and the set-up worktree of ShipLandRepo in root."""
    origin, main, wt = (root / n for n in ("origin.git", "main", "wt"))
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True, env=GENV)
    subprocess.run(["git", "init", "-q", "-b", "main", str(main)], check=True, env=GENV)
    ShipLandRepo.put(main, ".gitignore", "openspec/\n")
    ShipLandRepo.put(main, "docs/cli.md", "one\ntwo\nthree\n")
    ShipLandRepo.put(main, "README.md", "r\n")
    g(main, "add", "-A")
    g(main, "commit", "-qm", "init")
    g(main, "remote", "add", "origin", str(origin))
    g(main, "push", "-q", "-u", "origin", "main")
    ShipLandRepo.put(main, "openspec/a.md", "a\nb\nc\n")
    g(main, "worktree", "add", "-q", "-b", "change/x", str(wt), "origin/main")
    r = worktree("setup", main, wt)
    assert r.returncode == 0, r.stdout + r.stderr
    ShipLandRepo.put(wt, "feature.txt", "f\n")
    g(wt, "add", "-A")
    g(wt, "commit", "-qm", "own title")


class ShipLandRepo(Base):
    """ship and land on real git and the real sdd_worktree.py; only gh is faked. The repositories are a copy of ones
    built once (tests/shared_repo.py)."""

    BUILD = staticmethod(build_ship_land)  # a subclass with more fixture names its own build

    def setUp(self):
        folder, _ = shared_repo.template(("ShipLandRepo", self.BUILD), self.BUILD)
        self.root = shared_repo.copy(folder)
        self.addCleanup(shutil.rmtree, self.root, True)
        self.origin, self.main, self.wt = (self.root / n for n in ("origin.git", "main", "wt"))

    @staticmethod
    def put(base, rel, text):
        p = pathlib.Path(base) / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)

    def head(self):
        return g(self.wt, "rev-parse", "HEAD")

    def mk(self, **files):
        if "view_json" not in files:
            files["view_json"] = [dict(OPEN, headRefOid=self.head(), title="T")]
        files.setdefault("checks_json", GREEN)
        e = self.env(**files)
        (e.d / "bin/git").unlink()  # git is real, gh is faked
        e.env.update(GITENV)
        return e

    def advance_origin(self, rel="srv.txt", text="x\n", msg="squash (#7)"):
        helper = self.root / "helper"
        if not helper.exists():
            subprocess.run(["git", "clone", "-q", str(self.origin), str(helper)], check=True, env=GENV)
        self.put(helper, rel, text)
        g(helper, "add", "-A")
        g(helper, "commit", "-qm", msg)
        g(helper, "push", "-q", "origin", "main")

    def ship(self, e):
        return e.run("ship", str(self.main), str(self.wt), "main", "T")

    def land(self, e, how="squash"):
        return e.run("land", str(self.main), str(self.wt), URL, how)

    def no_branch_on_origin(self):
        self.assertEqual(g(self.origin, "branch", "--list", "change/x"), "")

    def worktrees(self):
        return g(self.main, "worktree", "list").splitlines()


class ShipLand(ShipLandRepo):
    def test_ship_push_failed(self):
        g(self.wt, "remote", "set-url", "--push", "origin", "/no/such/path")
        e = self.mk()
        r = self.ship(e)
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("push", r.stderr)
        self.assertEqual(e.calls("gh", "pr", "checks"), [])

    def test_ship_update_conflict(self):
        self.put(self.wt, "docs/cli.md", "one\nWT\nthree\n")
        g(self.wt, "commit", "-qam", "wt edit")
        self.put(self.main, "docs/cli.md", "one\nMAIN\nthree\n")
        g(self.main, "commit", "-qam", "main edit")
        g(self.main, "push", "-q", "origin", "main")
        r = self.ship(self.mk())
        self.assertEqual(r.returncode, 6, r.stderr)
        self.assertIn("docs/cli.md", r.stderr)
        self.assertEqual(g(self.wt, "status", "--porcelain"), "")
        self.assertNotEqual(subprocess.run(["git", "-C", str(self.wt), "rev-parse", "-q", "--verify", "MERGE_HEAD"],
                                           capture_output=True).returncode, 0)
        self.no_branch_on_origin()

    def test_ship_update_conflict_unusual_name(self):
        for base, text in ((self.wt, "WT\n"), (self.main, "MAIN\n")):
            self.put(base, "caf\u00e9 plan.md", text)
            g(base, "add", "caf\u00e9 plan.md")
            g(base, "commit", "-qm", "add")
        g(self.main, "push", "-q", "origin", "main")
        r = self.ship(self.mk())
        self.assertEqual(r.returncode, 6, r.stderr)
        self.assertIn("conflict on update: caf\u00e9 plan.md\n", r.stderr)

    def test_ship_keeps_worktree_ignored_files(self):
        # Requirement: Ship keeps worktree ignored files. Scenario: The base branch now tracks an ignored file
        self.put(self.main, ".git/info/exclude", "docs/notes.md\ncache\nNotes.md\nvendor\nlib\next\n")
        self.put(self.wt, "docs/notes.md", "mine\n")
        self.put(self.wt, "cache", "mine\n")  # an ignored file where origin/main now needs a directory
        self.put(self.wt, "Notes.md", "mine\n")  # the same file as notes.md on a case-insensitive disk
        g(self.wt, "init", "-q", "vendor")  # an ignored nested repository: git lists it as `vendor/`
        self.put(self.wt, "vendor/x", "mine\n")
        g(self.wt, "init", "-q", "lib")  # a nested repository origin/main adds a new file to: nothing in the way
        self.put(self.wt, "lib/y", "mine\n")
        g(self.wt, "init", "-q", "ext")  # a file in a nested repository where origin/main needs a directory
        self.put(self.wt, "ext/a", "mine\n")
        self.advance_origin("docs/notes.md", "main\n")
        for rel in ("cache/x", "notes.md", "vendor/x", "lib/new", "ext/a/b"):
            self.advance_origin(rel, "x\n", rel)
        head = self.head()
        e = self.mk()
        r = self.ship(e)
        self.assertEqual(r.returncode, 1, r.stderr)
        fold = (self.wt / "NOTES.MD").exists()
        self.assertIn("not shipped: merge would overwrite ignored files in WORKTREE: cache, docs/notes.md, ext/, "
                      + "Notes.md, " * fold + "vendor/", r.stderr.splitlines())
        self.assertEqual(self.head(), head)
        for rel in ("docs/notes.md", "cache", "Notes.md", "vendor/x", "ext/a"):
            self.assertEqual((self.wt / rel).read_text(), "mine\n")
        self.no_branch_on_origin()
        self.assertEqual(e.calls("gh", "pr", "create"), [])

    def test_overwrites_command(self):
        # Requirement: Overwrite check command. Rows: an unknown ref, a branch with its own commit (no match: the stand)
        self.put(self.main, ".git/info/exclude", "solo-sdd/config\n")
        self.put(self.wt, "solo-sdd/config", "mine\n")
        self.put(self.wt, "own.txt", "own\n")
        g(self.wt, "add", "own.txt")
        g(self.wt, "commit", "-qm", "own commit")
        e = self.mk()
        state = lambda: (self.head(), g(self.wt, "status", "--porcelain", "--ignored"), g(self.wt, "ls-files", "-s"))
        before = state()
        for name, track, ref, code, err in (
                ("unknown ref", False, "no/such/ref", 1, "merge-base: "),
                ("own commit", True, "origin/main", 1,
                 "merge would overwrite ignored files in WORKTREE: solo-sdd/config\n")):
            with self.subTest(name):
                if track:
                    self.advance_origin("solo-sdd/config", "main\n", "track config")
                    g(self.wt, "fetch", "-q", "origin")
                    before = state()
                r = e.run("overwrites", str(self.wt), ref)
                self.assertEqual(r.returncode, code, r.stderr)
                self.assertEqual(r.stdout, "")
                self.assertTrue(r.stderr.startswith(err), r.stderr)
                self.assertEqual(state(), before)
                self.assertEqual((self.wt / "solo-sdd/config").read_text(), "mine\n")

    def test_ship_tracked_dir_becomes_file(self):
        # Requirement: Ship keeps worktree ignored files: origin/main turns the tracked directory docs/ into a file and
        # WORKTREE holds only tracked files there, so nothing is refused
        self.advance_origin("README.md", "r2\n")  # the helper clone
        helper = self.root / "helper"
        g(helper, "rm", "-q", "docs/cli.md")
        self.put(helper, "docs", "file\n")
        g(helper, "add", "docs")
        g(helper, "commit", "-qm", "docs file")
        g(helper, "push", "-q", "origin", "main")
        r = self.ship(self.mk())
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual((self.wt / "docs").read_text(), "file\n")

    def test_ship_refresh_conflict(self):
        self.put(self.main, "openspec/a.md", "a\nMAIN\nc\n")
        self.put(self.wt, "openspec/a.md", "a\nWT\nc\n")
        r = self.ship(self.mk())
        self.assertEqual(r.returncode, 6, r.stderr)
        self.assertIn("openspec/a.md", r.stderr)
        self.assertIn("<<<<<<<", (self.wt / "openspec/a.md").read_text())  # the markers stayed in WORKTREE
        self.no_branch_on_origin()

    @marks.slow
    def test_ship_no_worktree_script(self):
        e = self.mk()
        lone = self.root / "lone"
        lone.mkdir()
        shutil.copy(SCRIPT, lone / "sdd_pr.py")
        args = ["ship", str(self.main), str(self.wt), "main", "T"]
        run = lambda d: subprocess.run([sys.executable, str(d / "sdd_pr.py"), *args], capture_output=True,
                                       text=True, env=e.env, stdin=subprocess.DEVNULL, timeout=30)
        r = run(lone)
        self.assertEqual(r.returncode, 1)
        self.assertIn("refresh", r.stderr)
        for name in ("sdd-worktree.py", "sdd_worktree.py"):  # both names are found
            d = self.root / name
            d.mkdir()
            shutil.copy(SCRIPT, d / "sdd_pr.py")
            (d / name).write_text("import sys\nsys.exit(0)\n")
            r = run(d)
            self.assertEqual((r.returncode, r.stdout.strip()), (0, f"PR #7 {URL} CI: green"), (name, r.stderr))

    def test_ship_refresh_build_failed(self):  # refresh code 4: the summary line reaches the dispatcher even when printed to stderr
        e = self.mk()
        d = self.root / "built"
        d.mkdir()
        shutil.copy(SCRIPT, d / "sdd_pr.py")
        (d / "sdd-worktree.py").write_text(
            "import sys\nprint('warning: x', file=sys.stderr)\n"
            "print('refreshed: copied 0, merged 0, deleted 0')\nprint('boom')\n"
            "print('after refresh: sh build.sh — code 1')\nsys.exit(4)\n")
        r = subprocess.run([sys.executable, str(d / "sdd_pr.py"), "ship", str(self.main), str(self.wt), "main", "T"],
                           capture_output=True, text=True, env=e.env, stdin=subprocess.DEVNULL, timeout=30)
        self.assertEqual(r.returncode, 1, r.stderr)
        tail = r.stderr.strip().splitlines()
        self.assertEqual(tail[-1], "after refresh: sh build.sh — code 1", r.stderr)
        self.assertIn("boom", tail)
        self.no_branch_on_origin()

    @marks.slow
    def test_ship_codes(self):
        r = self.ship(self.mk())
        self.assertEqual((r.returncode, r.stdout), (0, f"PR #7 {URL} CI: green\n"), r.stderr)
        log = "job\tstep\t2026-01-01T10:00:00Z FAIL: test_x (x.T)\n"
        r = self.ship(self.mk(checks_json=[[chk("fail", LINK)]], log_txt=log))
        self.assertEqual(r.returncode, 3, r.stderr)
        r = self.ship(self.mk(checks_json=[[chk("cancel", LINK)]], log_txt="job\tstep\tError: runner shutdown\n"))
        self.assertEqual(r.returncode, 4, r.stderr)

    def test_ship_passes_codeql(self):  # ship passes code 8; 0 on the previous code
        r = self.ship(self.mk(alerts_json=[alert(28)]))
        out = r.stdout.splitlines()
        self.assertEqual((r.returncode, out[0], out[1].split()[:3]),
                         (8, CODEQL_LINE, ["#28", "js/bad-code-sanitization", "src/check.ts:102"]), r.stderr)

    def test_land_transport_plan_fails(self):
        """Requirement: Owner check of the head item and carried files, scenario The transport plan fails: git in
        WORKTREE fails only on check-ignore."""
        e = self.mk()
        real = shutil.which("git")
        (e.d / "bin/git").write_text(f'#!/bin/sh\ncase " $* " in *" check-ignore "*) echo broken >&2; exit 128;; esac\nexec {real} "$@"\n')
        (e.d / "bin/git").chmod(0o755)
        r = self.land(e)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("not merged: transport plan: error: git check-ignore: broken", r.stderr)
        self.assertEqual(e.calls("gh", "api", "-X", "PUT"), [])

    def test_land_merge_refused(self):
        self.advance_origin()
        before = (g(self.main, "rev-parse", "main"), g(self.main, "rev-parse", "origin/main"))
        e = self.mk(merge_json={"code": 1, "err": "gh: nope (HTTP 405)\n"})
        r = self.land(e)
        self.assertEqual(r.returncode, 1)
        self.assertIn("not merged: merge", r.stderr)
        self.assertIn("nope", r.stderr)
        self.assertEqual((g(self.main, "rev-parse", "main"), g(self.main, "rev-parse", "origin/main")), before)
        self.assertTrue(self.wt.is_dir() and not pathlib.Path(str(self.wt) + ".undo").exists())

    def test_land_behind(self):
        e = self.mk(behind_json=2)
        r = self.land(e)
        self.assertEqual(r.returncode, 5, r.stderr)
        self.assertEqual(e.calls("gh", "api", "-X", "PUT"), [])
        self.assertTrue(self.wt.is_dir())
        self.assertIn("change/x", g(self.main, "branch", "--list", "change/x"))

    @marks.slow
    def test_land_success(self):
        self.advance_origin()
        e = self.mk()
        r = self.land(e)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.splitlines()[-1], f"PR #7 {URL} land: done")
        self.assertEqual(g(self.main, "rev-parse", "main"), g(self.main, "rev-parse", "origin/main"))
        self.assertEqual(len(self.worktrees()), 1)
        self.assertEqual(g(self.main, "branch", "--list", "change/x"), "")

    def test_land_passes_not_carried_line(self):
        self.put(self.main, ".git/info/exclude", "notes.md\n")  # an individually ignored document, different in MAIN and WORKTREE
        self.put(self.main, "notes.md", "main\n")
        self.put(self.wt, "notes.md", "wt\n")
        e = self.mk()
        r = self.land(e)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("not transported: notes.md", r.stdout)  # the dispatcher reads this line
        self.assertEqual(r.stdout.splitlines()[-1], f"PR #7 {URL} land: done")

    def test_skipped_symlink_passed_on(self):
        """Requirement: Worktree script messages: ship passes on the stderr of refresh, land that of transport."""
        out = self.root / "outside.md"
        out.write_text("outside\n")
        (self.wt / "openspec/a.md").unlink()
        (self.wt / "openspec/a.md").symlink_to(out)
        line = "skipped, a symlink in WORKTREE: openspec/a.md"
        r = self.ship(self.mk())
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn(line, r.stderr.splitlines())
        r = self.land(self.mk())
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(line, r.stderr.splitlines())
        self.assertIn("not transported: openspec/a.md (symlink)", r.stdout.splitlines())
        self.assertEqual((self.main / "openspec/a.md").read_text(), "a\nb\nc\n")

    def link_to_secret(self):
        """MAIN without a remote: secret/** is owner-only, notes are carried; the change commits the link notes/s to
        ../secret and WORKTREE holds a real folder with new.md in its place, hidden by skip-worktree."""
        self.put(self.main, ".git/info/exclude", "solo-sdd/\nnotes/\n")
        self.put(self.main, "solo-sdd/config", "delivery.owner-only: secret/**\nworktree.paths: notes\n")
        self.put(self.main, "secret/a.md", "a\n")
        g(self.main, "add", "-A")
        g(self.main, "commit", "-qm", "secret")
        g(self.main, "remote", "remove", "origin")
        g(self.wt, "merge", "-q", "--no-edit", "main")
        (self.wt / "notes").mkdir()
        (self.wt / "notes/s").symlink_to("../secret")
        g(self.wt, "add", "-f", "notes/s")
        g(self.wt, "commit", "-qm", "link")
        g(self.wt, "update-index", "--skip-worktree", "notes/s")
        (self.wt / "notes/s").unlink()
        self.put(self.wt, "notes/s/new.md", "past the owner\n")

    def test_land_link_of_the_change(self):
        """Requirement: Links in the main folder, scenario A link of the change leads to an owner-only folder. GitHub's
        merge is a local commit, `git fetch` alone is faked: MAIN has no remote."""
        self.link_to_secret()
        g(self.main, "update-ref", "refs/remotes/origin/main", self.head())
        e = self.mk(files_json=[frow("feature.txt"), frow("notes/s")])
        (e.d / "bin/git").write_text(
            f'#!/bin/sh\ncase " $* " in *" fetch "*) exit 0;; esac\nexec {shutil.which("git")} "$@"\n')
        (e.d / "bin/git").chmod(0o755)
        r = self.land(e)
        self.assertEqual(r.returncode, 7, r.stdout + r.stderr)
        self.assertIn("merged, not finished: transport: transport plan: error: a symlink in MAIN", r.stderr)
        self.assertIn("notes/s/new.md", r.stderr)
        self.assertEqual(len(e.calls("gh", "api", "-X", "PUT")), 1)
        self.assertEqual(os.listdir(self.main / "secret"), ["a.md"])

    def test_land_link_in_main(self):
        """Requirement: Links in the main folder, scenario A link that stood in the main folder: land merges nothing."""
        self.link_to_secret()
        (self.main / "notes").mkdir()
        (self.main / "notes/s").symlink_to("../secret")
        e = self.mk()
        r = self.land(e)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("not merged: transport plan: error: a symlink in MAIN, nothing transported: notes/s/new.md", r.stderr)
        self.assertEqual(e.calls("gh", "api", "-X", "PUT"), [])
        self.assertEqual(os.listdir(self.main / "secret"), ["a.md"])

    def test_land_unopenable_main_agents(self):
        """Requirement: Owner check of the head item and carried files, scenario An unopenable main AGENTS.md with a
        WORKTREE."""
        self.put(self.main, ".git/info/exclude", "AGENTS.md\n")
        (self.main / "AGENTS.md").symlink_to("missing.md")
        e = self.mk()
        r = self.land(e)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("not merged: transport plan: error: settings: AGENTS.md cannot be opened", r.stderr)
        self.assertEqual(e.calls("gh", "api", "-X", "PUT"), [])
        self.assertTrue(self.wt.is_dir())

    def test_land_passes_kept_line(self):
        """Requirement Land passes the kept line: after a done land and after remove failed on a locked worktree."""
        self.put(self.main, ".git/info/exclude", "notes.md\n")
        self.put(self.main, "notes.md", "main\n")
        self.put(self.wt, "notes.md", "wt\n")
        kept = f"kept: {self.main}/.git/sdd-kept/wt-{self.head()[:12]}: notes.md"
        g(self.main, "worktree", "lock", "--reason", "locked", str(self.wt))
        r = self.land(self.mk())
        self.assertEqual(r.returncode, 7, r.stderr)
        self.assertIn(kept, r.stdout.splitlines())
        self.assertIn("merged, not finished: remove: error: git worktree remove: fatal: cannot remove a locked working "
                      "tree, lock reason: locked", r.stderr)
        g(self.main, "worktree", "unlock", str(self.wt))
        e = self.mk(view_json=[dict(OPEN, headRefOid=self.head(), state="MERGED")])
        r = self.land(e)
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = r.stdout.splitlines()
        self.assertLess(lines.index("not transported: notes.md"), lines.index(kept))
        self.assertLess(lines.index(kept), lines.index(f"PR #7 {URL} land: done"))

    @marks.slow
    def test_land_failure_after_merge_then_resume(self):
        self.put(self.main, "openspec/a.md", "a\nMAIN\nc\n")
        self.put(self.wt, "openspec/a.md", "a\nWT\nc\n")
        e = self.mk()
        r = self.land(e)
        self.assertEqual(r.returncode, 7, r.stderr)
        self.assertIn("merged, not finished: transport", r.stderr)
        self.assertTrue(self.wt.is_dir())
        self.put(self.main, "openspec/a.md", "a\nb\nc\n")
        (e.d / "view.json").write_text(json.dumps([dict(OPEN, headRefOid=self.head(), state="MERGED")]))
        r = self.land(e)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(e.calls("gh", "api", "-X", "PUT")), 1)
        self.assertEqual(len(self.worktrees()), 1)

    def test_land_again_when_all_gone(self):
        head = self.head()
        self.assertEqual(worktree("remove", self.main, self.wt).returncode, 0)
        g(self.main, "branch", "-D", "change/x")
        e = self.mk(view_json=[dict(OPEN, headRefOid=head, state="MERGED")])
        r = self.land(e)
        self.assertEqual((r.returncode, r.stdout.splitlines()[-1]), (0, f"PR #7 {URL} land: done"), r.stderr)
        self.assertEqual(e.calls("gh", "api", "-X", "PUT"), [])

    @marks.slow
    def test_land_title_with_a_service_commit_head(self):  # The head is a service commit
        self.advance_origin()
        g(self.wt, "fetch", "-q", "origin")
        g(self.wt, "merge", "-q", "--no-edit", "origin/main")
        g(self.wt, "commit", "-q", "--allow-empty", "-m", "ci rerun")
        head = self.head()
        e = self.mk()
        r = self.land(e)
        self.assertEqual(r.returncode, 0, r.stderr)
        put = e.calls("gh", "api", "-X", "PUT")[0]
        self.assertIn("commit_title=T (#7)", put)
        self.assertIn(f"sha={head}", put)

    def test_land_empty_pr_title(self):  # The merge title
        e = self.mk(view_json=[dict(OPEN, headRefOid=self.head(), title=" ")])
        r = self.land(e)
        self.assertEqual(r.returncode, 1)
        self.assertIn("title", r.stderr)
        self.assertEqual(e.calls("gh", "api", "-X", "PUT"), [])

    def test_land_keeps_foreign_branch(self):
        g(self.main, "branch", "main2")
        e = self.mk(view_json=[dict(OPEN, headRefOid=self.head(), headRefName="main2", title="T")])
        r = self.land(e)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("main2", g(self.main, "branch", "--list", "main2"))


PULLED = {"a.txt": 0o644, "d/run.sh": 0o755, "d/z": 0o644}  # the files the merge of PullProperty brings
BYTES = b"one\ntwo\n"


def build_pull(root):
    """A main folder one commit behind its branch `incoming`, which adds the files of PULLED."""
    subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True, env=GENV)
    g(root, "commit", "-q", "--allow-empty", "-m", "init")
    g(root, "checkout", "-q", "-b", "incoming")
    for rel, mode in PULLED.items():
        ShipLandRepo.put(root, rel, BYTES.decode())
        (root / rel).chmod(mode)
    g(root, "add", "-A")
    g(root, "commit", "-qm", "add")
    g(root, "checkout", "-q", "main")


def put_untracked(root, rel, kind):
    path = root / rel
    path.parent.mkdir(exist_ok=True)
    if kind == "link":
        path.symlink_to(root / ".git/description")
    elif kind == "folder":
        path.mkdir()
        (path / "in").write_bytes(BYTES)
    elif kind != "absent":
        path.write_bytes(BYTES[:-1] + b"!" if kind == "byte" else BYTES)
        path.chmod(PULLED[rel] ^ (0o111 if kind == "mode" else 0))


def disk(root):
    """Every entry under root outside .git: a link's target, or a file's bytes and mode."""
    out = {}
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x != ".git"]
        for p in (pathlib.Path(d) / f for f in files):
            out[str(p.relative_to(root))] = os.readlink(p) if p.is_symlink() else (p.read_bytes(), p.stat().st_mode & 0o111)
    return out


def check_pull(kinds, ignored):
    root = shared_repo.copy(shared_repo.template("PullProperty", build_pull)[0])
    try:
        for (rel, kind), ign in zip(kinds.items(), ignored):
            put_untracked(root, rel, kind)
            if ign:
                with open(root / ".git/info/exclude", "a") as f:
                    f.write("/" + rel + "\n")
        before, head = disk(root), g(root, "rev-parse", "HEAD")
        why = sp.pull_ff(str(root), "incoming")
        other = {rel + "/in" * (kind == "folder") for rel, kind in kinds.items() if kind not in ("absent", "equal")}
        if other:
            assert why and set(why.split(": ", 1)[1].split(", ")) == other, (kinds, why)
            assert (disk(root), g(root, "rev-parse", "HEAD"), g(root, "ls-files")) == (before, head, ""), kinds
        else:
            assert why is None, (kinds, why)
            assert disk(root) == {rel: (BYTES, mode & 0o111) for rel, mode in PULLED.items()}, kinds
            assert g(root, "rev-parse", "HEAD") == g(root, "rev-parse", "incoming"), kinds
            assert g(root, "status", "--porcelain") == "", kinds
    finally:
        shutil.rmtree(root, ignore_errors=True)


class PullProperty(unittest.TestCase):
    """Requirement: An identical untracked file in the pull."""
    KINDS = st.sampled_from(["equal", "equal", "equal", "absent", "byte", "mode", "link", "folder"])

    @marks.slow
    @settings(max_examples=marks.examples(100), deadline=None)
    @given(kinds=st.fixed_dictionaries(dict.fromkeys(PULLED, KINDS)), ignored=st.tuples(*[st.booleans()] * len(PULLED)))
    @example(kinds=dict.fromkeys(PULLED, "equal"), ignored=(True, False, True))
    def test_an_identical_untracked_file_in_the_pull_property(self, kinds, ignored):
        check_pull(kinds, ignored)

    def pull_repo(self, *names):
        """A copy of the main folder with the files of PULLED untracked, and `incoming` adding the names as well."""
        root = shared_repo.copy(shared_repo.template("PullProperty", build_pull)[0])
        self.addCleanup(shutil.rmtree, root, True)
        g(root, "checkout", "-q", "incoming")
        for rel in names:
            (root / rel).write_bytes(BYTES)
        g(root, "add", "-A")
        g(root, "commit", "-q", "--allow-empty", "-m", "names")
        g(root, "checkout", "-q", "main")
        for rel in PULLED:
            put_untracked(root, rel, "equal")
        return root

    def test_a_setting_never_takes_the_file_off_the_disk(self):  # The same bytes; The pull fails for another reason
        for name, config in (("autostash", ["merge.autostash", "true"]),
                             ("autostash of the branch", ["branch.main.mergeoptions", "--autostash"]),
                             ("sparse", ["core.sparseCheckout", "true"])):
            for fails in (False, True):
                with self.subTest(name, fails=fails):
                    root = self.pull_repo("0.u")
                    g(root, "config", *config)
                    (root / ".git/info/sparse-checkout").write_text("/*\n!/d/\n")
                    if fails:  # a required filter fails while git writes 0.u, the first file: after the check, in the merge itself
                        (root / ".git/info/attributes").write_text("*.u filter=no\n")
                        g(root, "config", "filter.no.smudge", "false")
                        g(root, "config", "filter.no.required", "true")
                    before = disk(root)
                    why = sp.pull_ff(str(root), "incoming")
                    self.assertEqual(bool(why), fails, why)
                    after = disk(root)
                    self.assertEqual({k: after.get(k) for k in before}, before)
                    self.assertEqual(g(root, "ls-files", *PULLED).split(), [] if fails else sorted(PULLED))

    def test_names_git_reads_specially(self):  # The same bytes
        names = [":x", ":(top)y", ":!z", "Icon\r", "a,b", "*", " s "]
        root = self.pull_repo(*names)
        for rel in names:
            (root / rel).write_bytes(BYTES)
        self.assertIsNone(sp.pull_ff(str(root), "incoming"))
        self.assertEqual(g(root, "status", "--porcelain"), "")

    def test_no_mode_comparison_mutant_fails(self):
        real = sp.incoming_equal

        def mutant(repo, ref, path):
            full = pathlib.Path(repo, path)
            if full.is_file() and not full.is_symlink():
                mode = full.stat().st_mode
                try:
                    full.chmod(PULLED[path])
                    return real(repo, ref, path)
                finally:
                    full.chmod(mode)
            return real(repo, ref, path)
        with mock.patch.object(sp, "incoming_equal", mutant), self.assertRaises(AssertionError):
            check_pull({"a.txt": "mode", "d/run.sh": "equal", "d/z": "absent"}, (False, False, False))


class LandOwnerPaths(ShipLand):
    def test_land_wt_agents_rule_differs(self):  # AGENTS.md outside git: the item in WORKTREE differs from the main folder
        self.put(self.main, "AGENTS.md", agents("Owner only: `a`, `b`"))
        self.put(self.wt, "AGENTS.md", agents("Owner only: `a`"))
        e = self.mk(files_json=[frow("feature.txt")])
        r = self.land(e)
        self.assertEqual(r.returncode, 8, r.stderr)
        self.assertIn("AGENTS.md («Owner only:»)", r.stdout)
        self.assertEqual(e.calls("gh", "api", "-X", "PUT"), [])
        self.assertTrue(self.wt.is_dir())

    def test_land_wt_agents_same_merges(self):
        self.put(self.main, ".git/info/exclude", "AGENTS.md\n")  # ignored by git: remove does not see it as an edit
        self.put(self.main, "AGENTS.md", agents("Owner only: `a`"))
        self.put(self.wt, "AGENTS.md", agents("Owner only: `a`"))
        e = self.mk(files_json=[frow("feature.txt")])
        r = self.land(e)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(e.calls("gh", "api", "-X", "PUT")), 1)

    def test_land_agents_settings(self):
        """Requirement: Owner check right before the transfer, scenarios The change widens the transfer and A carried
        AGENTS.md of a merged PR."""
        with self.subTest("The change widens the transfer"):
            self.put(self.main, ".git/info/exclude", "notes/\nsolo-sdd/\n")
            self.put(self.main, "solo-sdd/config", "delivery.owner-only: notes/**\n")
            self.put(self.main, "AGENTS.md", "# p\n")
            self.put(self.wt, "notes/new.md", "agent\n")
            e = self.mk(files_json=[frow("AGENTS.md", "@@ -1 +1 @@\n-a\n+b\n")], head_txt="## Working copy\n\n- Paths: `notes`\n")
            r = self.land(e)
            self.assertEqual(r.returncode, 8, r.stdout + r.stderr)
            self.assertIn("waits for the owner: AGENTS.md (worktree.paths)", r.stdout)
            self.assertEqual(e.calls("gh", "api", "-X", "PUT"), [])
            self.assertFalse((self.main / "notes").exists())
        with self.subTest("A carried AGENTS.md of a merged PR"):
            self.put(self.main, ".git/info/exclude", "AGENTS.md\nnotes/\nsolo-sdd/\n")
            self.put(self.wt, "AGENTS.md", "# p\n\n## Working copy\n\n- Prepare: `sh x.sh`\n")
            e = self.mk(files_json=[frow("feature.txt")])  # still open: the same copy asks before the merge
            r = self.land(e)
            self.assertEqual(r.returncode, 8, r.stdout + r.stderr)
            self.assertIn("waits for the owner: AGENTS.md (worktree.prepare)", r.stdout)
            self.assertEqual(e.calls("gh", "api", "-X", "PUT"), [])
            e = self.mk(view_json=[dict(OPEN, headRefOid=self.head(), state="MERGED")])
            r = self.land(e)
            self.assertEqual(r.returncode, 7, r.stdout + r.stderr)
            self.assertIn("transport waits for the owner: AGENTS.md (worktree.prepare)", r.stderr)
            self.assertEqual((self.main / "AGENTS.md").read_text(), "# p\n")

    def test_land_settings_under_another_name(self):
        """Requirement: Settings under another name of AGENTS.md, scenarios The target of a linked AGENTS.md (land) and A
        carried target."""
        prep = "## Working copy\n\n- Prepare: `sh x.sh`\n"
        self.put(self.main, ".git/info/exclude", "AGENTS.md\nCLAUDE.md\n")
        for d in (self.main, self.wt):
            (d / "AGENTS.md").symlink_to("CLAUDE.md")
            self.put(d, "CLAUDE.md", "# p\n")
        e = self.mk(files_json=[frow("CLAUDE.md")], heads_json={"CLAUDE.md": ["100644", prep]})
        r = self.land(e)
        self.assertEqual(r.returncode, 8, r.stdout + r.stderr)
        self.assertIn("waits for the owner: CLAUDE.md (worktree.prepare)", r.stdout)
        self.put(self.wt, "CLAUDE.md", prep)
        for state, code in (("OPEN", 8), ("MERGED", 7)):
            with self.subTest("A carried target", state=state):
                e = self.mk(files_json=[frow("feature.txt")], view_json=[dict(OPEN, headRefOid=self.head(), state=state, title="T")])
                r = self.land(e)
                self.assertEqual(r.returncode, code, r.stdout + r.stderr)
                self.assertIn("waits for the owner: ", r.stdout + r.stderr)
                self.assertIn("CLAUDE.md (worktree.prepare)", r.stdout + r.stderr)
                self.assertEqual(e.calls("gh", "api", "-X", "PUT"), [])
                self.assertEqual((self.main / "CLAUDE.md").read_text(), "# p\n")

    def carried_agents(self, base, main, wt):
        """An AGENTS.md git ignores: the snapshot of the setup and the two copies made of it since."""
        self.put(self.main, ".git/info/exclude", "AGENTS.md\n")
        for d, text in ((self.wt.parent / (self.wt.name + ".base"), base), (self.main, main), (self.wt, wt)):
            self.put(d, "AGENTS.md", text)

    def land_as(self, state, how, scripts=None):
        e = self.mk(files_json=[frow("feature.txt")], view_json=[dict(OPEN, headRefOid=self.head(), state=state, title="T")])
        if scripts is None:
            return e, self.land(e, how)
        return e, subprocess.run([sys.executable, str(scripts / "sdd_pr.py"), "land", str(self.main), str(self.wt), URL, how],
                                 capture_output=True, text=True, env=e.env, stdin=subprocess.DEVNULL, timeout=60)

    def test_land_settings_of_a_merged_carried_agents(self):
        """Requirement: Settings of a merged carried AGENTS.md, scenarios A setting neither copy has (land), A PR already
        merged, The text cannot be computed (land) and A text conflict (land)."""
        dropped = NOTES.replace("## Notes\n", "")
        old = self.root / "old"  # an older sdd-worktree.py: `plan` as now, `texts` unknown
        old.mkdir()
        shutil.copy(SCRIPT, old / "sdd_pr.py")
        script = WT_SCRIPT.read_text()
        self.assertEqual(script.count('"texts": show_texts, '), 1)
        (old / "sdd_worktree.py").write_text(script.replace('"texts": show_texts, ', ""))
        self.carried_agents(NOTES, NOTES + PREP_ITEM, dropped)
        for state, how, scripts, code, line in (
                ("OPEN", "squash", old, 1, "not merged: transport texts: usage: "),
                ("MERGED", "squash", old, 7, "merged, not finished: transport: transport texts: usage: "),
                ("MERGED", "--after-merge", old, 7, "merged, not finished: transport: transport texts: usage: "),
                ("OPEN", "squash", None, 8, "waits for the owner: AGENTS.md (worktree.prepare)\n"),
                ("MERGED", "squash", None, 7, "transport waits for the owner: AGENTS.md (worktree.prepare)\n")):
            with self.subTest(state=state, how=how, older=scripts is not None):
                e, r = self.land_as(state, how, scripts)
                self.assertEqual(r.returncode, code, r.stdout + r.stderr)
                self.assertIn(line, r.stdout + r.stderr)
                self.assertEqual(e.calls("gh", "api", "-X", "PUT"), [])
                self.assertEqual((self.main / "AGENTS.md").read_text(), NOTES + PREP_ITEM)
        with self.subTest("git merge-file fails"):
            e = self.mk(files_json=[frow("feature.txt")])
            (e.d / "bin/git").write_text('#!/bin/sh\ncase " $* " in *" merge-file "*) echo broken >&2; exit 128;; esac\n'
                                         f'exec {shutil.which("git")} "$@"\n')
            (e.d / "bin/git").chmod(0o755)
            r = self.land(e)
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertRegex(r.stderr, "not merged: transport .*git merge-file: .*broken")
            self.assertEqual(e.calls("gh", "api", "-X", "PUT"), [])
        with self.subTest("A text conflict"):
            self.carried_agents(NOTES, NOTES.replace("line 4", "main"), NOTES.replace("line 4", "wt"))
            _, r = self.land_as("MERGED", "squash")
            self.assertEqual(r.returncode, 7, r.stdout + r.stderr)
            self.assertIn("merged, not finished: transport: conflict, MAIN not changed: AGENTS.md", r.stderr)
            self.assertEqual((self.main / "AGENTS.md").read_text(), NOTES.replace("line 4", "main"))
        self.carried_agents(NOTES, NOTES + PREP_ITEM, dropped)
        _, r = self.land_as("MERGED", "--after-merge")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("transport carries owner paths: AGENTS.md (worktree.prepare)\n", r.stdout)
        self.assertEqual((self.main / "AGENTS.md").read_text(), dropped + PREP_ITEM)

    def test_land_settings_through_a_link(self):
        """Requirement: Settings file reached through a link, scenarios The target of a linked config (land) and A carried
        target."""
        old, new = "worktree.paths: docs/\n", "worktree.paths: docs/\nworktree.prepare: true\n"
        self.put(self.main, ".git/info/exclude", "docs/\nsolo-sdd/\n")
        for d in (self.main, self.wt):
            self.put(d, "docs/settings", old)
            (d / "solo-sdd").mkdir()
            (d / "solo-sdd/config").symlink_to("../docs/settings")
        self.put(self.wt.parent, self.wt.name + ".base/docs/settings", old)  # the snapshot of the setup
        e = self.mk(files_json=[frow("docs/settings")])
        r = self.land(e)
        self.assertEqual(r.returncode, 8, r.stdout + r.stderr)
        self.assertIn("waits for the owner: docs/settings", r.stdout)
        with self.subTest("The way made a folder"):
            (self.wt / "docs/settings").unlink()
            self.put(self.wt, "docs/settings/x", "")
            e = self.mk(files_json=[frow("docs/settings"), frow("docs/settings/x")])
            r = self.land(e)
            self.assertEqual(r.returncode, 8, r.stdout + r.stderr)
            self.assertIn("waits for the owner: docs/settings, docs/settings/x", r.stdout)
            shutil.rmtree(self.wt / "docs/settings")
        self.put(self.wt, "docs/settings", new)
        for state, how, code, text in (("OPEN", "squash", 8, old), ("MERGED", "squash", 7, old), ("MERGED", "--after-merge", 0, new)):
            with self.subTest("A carried target", state=state, how=how):
                e = self.mk(files_json=[frow("feature.txt")], view_json=[dict(OPEN, headRefOid=self.head(), state=state, title="T")])
                r = self.land(e, how)
                self.assertEqual(r.returncode, code, r.stdout + r.stderr)
                self.assertRegex(r.stdout + r.stderr, "(waits for the owner|transport carries owner paths): .*docs/settings")
                self.assertEqual(e.calls("gh", "api", "-X", "PUT"), [])
                self.assertEqual((self.main / "docs/settings").read_text(), text)

    def test_land_config_that_cannot_be_opened(self):
        """Requirement: Owner-only paths gate: an ignored WORKTREE copy that is a folder, with no other hit, merges nothing."""
        self.put(self.main, ".git/info/exclude", "solo-sdd/\n")
        self.put(self.main, "solo-sdd/config", "dispatch.limit: 2\n")
        self.put(self.wt, "solo-sdd/config/x", "")
        e = self.mk(files_json=[frow("feature.txt")])
        r = self.land(e)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("not merged: ", r.stderr)
        self.assertEqual(e.calls("gh", "api", "-X", "PUT"), [])

    def test_land_owner_path(self):
        e = self.mk(files_json=[frow(".github/workflows/ci.yml")])
        r = self.land(e)
        self.assertEqual(r.returncode, 8, r.stderr)
        self.assertEqual(e.calls("gh", "api", "-X", "PUT"), [])

    def test_land_config_outside_git(self):
        """Requirement: Owner-only paths gate, scenario The config outside git: an ignored WORKTREE copy written after
        setup (fewer paths) waits."""
        self.put(self.main, ".git/info/exclude", "solo-sdd/\n")
        self.put(self.main, "solo-sdd/config", "delivery.owner-only: deploy/**\n")
        self.put(self.wt, "solo-sdd/config", "delivery.owner-only: other/**\n")
        e = self.mk(files_json=[frow("feature.txt")])
        r = self.land(e)
        self.assertEqual(r.returncode, 8, r.stderr)
        self.assertIn("waits for the owner: solo-sdd/config", r.stdout)
        self.assertEqual(e.calls("gh", "api", "-X", "PUT"), [])
        self.assertTrue(self.wt.is_dir())


EDITS = {"drop heading": lambda t, who: t.replace("## Notes\n", ""),
         "item at the end": lambda t, who: t + PREP_ITEM,
         "item in Working copy": lambda t, who: t.replace("text\n", "text\n- Paths: `docs/a.md`\n"),
         "heading at the end": lambda t, who: t + "## Delivery\n- Mode: pr\n",
         "same line": lambda t, who: t.replace("line 4", who),
         "own line": lambda t, who: t.replace("line %d" % (2 if who == "main" else 6), who)}


class TransferTextProperty(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = pathlib.Path(tempfile.mkdtemp(prefix="transfer-text-"))
        cls.addClassCleanup(shutil.rmtree, cls.root, True)
        for name in ("main", "wt"):
            subprocess.run(["git", "init", "-q", str(cls.root / name)], check=True, env=GENV)
            ShipLandRepo.put(cls.root / name, ".git/info/exclude", "AGENTS.md\n")

    def check(self, main_edits, wt_edits):
        main, wt = self.root / "main", self.root / "wt"
        texts = {"wt.base": NOTES, "main": NOTES, "wt": NOTES}
        for who, edits in (("main", main_edits), ("wt", wt_edits)):
            for name in EDITS:
                if name in edits:
                    texts[who] = EDITS[name](texts[who], who)
        for who, text in texts.items():
            ShipLandRepo.put(self.root / who, "AGENTS.md", text)
        hits = sp.transfer_hits(str(main), str(wt), lambda *x: sp.plan_run(str(main), str(wt), *x))
        written = sp.written_texts(lambda *x: sp.plan_run(str(main), str(wt), *x), ["AGENTS.md"])
        r = worktree("transport", main, wt)
        after = (main / "AGENTS.md").read_text()
        copy = sp.agents_hits(str(main), texts["main"], texts["wt"]) if written or r.returncode else []
        if r.returncode == 3:
            self.assertEqual((written, after, hits), ({}, texts["main"], copy))
            return "conflict"
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(written.get("AGENTS.md", texts["main"]), after)
        self.assertEqual(hits, list(dict.fromkeys(copy + sp.agents_hits(str(main), texts["main"], after))))
        return hits

    @settings(max_examples=marks.examples(20), deadline=None)
    @given(st.sets(st.sampled_from(sorted(EDITS))), st.sets(st.sampled_from(sorted(EDITS))))
    @example({"item at the end"}, {"drop heading"})
    @example({"drop heading"}, {"item at the end"})
    @example({"same line"}, {"same line"})
    def test_settings_of_a_merged_carried_agents_property(self, main_edits, wt_edits):
        """Requirement: Settings of a merged carried AGENTS.md: the settings the check compares are those of the file the
        transfer then writes; on a conflict it writes nothing."""
        self.check(main_edits, wt_edits)

    def test_reading_the_worktree_copy_mutant_fails(self):
        self.assertEqual(self.check({"item at the end"}, {"drop heading"}), ["AGENTS.md (worktree.prepare)"])
        self.assertEqual(self.check({"same line"}, {"same line"}), "conflict")
        copy = lambda plan, names: {x: (self.root / "wt" / x).read_text() for x in names}
        with mock.patch.object(sp, "written_texts", copy), self.assertRaises(AssertionError):
            self.check({"item at the end"}, {"drop heading"})


WT_STUB = f"""#!{sys.executable}
import json, os, sys
d = os.environ["FAKE_DIR"]
a = sys.argv[1:]
open(d + "/journal", "a").write(json.dumps(["sdd-worktree", a[0]]) + "\\n")
try:
    fj = json.load(open(d + "/fail.json"))
except OSError:
    fj = None
if fj and fj["token"] in " ".join(a):
    sys.stderr.write("boom " + fj["token"] + "\\n")
    sys.exit(fj["code"])
"""

SHIP_STEPS = [("git", " fetch "), ("git", " merge -q --no-edit "), ("sdd-worktree", "refresh"),
              ("git", " push "), ("gh", "pr list"), ("gh", "pr create")]
LAND_STEPS = [("gh", "-X PUT"), ("git", " fetch -q origin"), ("git", "--ff-only"),
              ("sdd-worktree", "transport"), ("sdd-worktree", "remove"), ("git", "branch -D")]
TOKENS = {"ship": ["fetch", "merge -q", "refresh", "push", "pr list", "pr create"],
          "land": ["-X PUT", "fetch", "--ff-only", "transport", "remove", "branch -D"]}


def build_delivery(root):
    """ShipLandRepo's fixture plus a dev branch on origin, fetched into main."""
    build_ship_land(root)
    helper = root / "helper"
    subprocess.run(["git", "clone", "-q", str(root / "origin.git"), str(helper)], check=True, env=GENV)
    g(helper, "checkout", "-q", "-b", "dev")
    ShipLandRepo.put(helper, "dev.txt", "d\n")
    g(helper, "add", "-A")
    g(helper, "commit", "-qm", "on dev")
    g(helper, "push", "-q", "origin", "dev")
    g(root / "main", "fetch", "-q", "origin")


class DeliveryBase(ShipLandRepo):
    """Requirement: Base branch from settings; Promotion line in the report (the line of land)."""

    BUILD = staticmethod(build_delivery)

    def setUp(self):
        super().setUp()
        self.config("delivery.base: dev\ndelivery.promote: staging, release/*, main\n")

    def config(self, text):
        self.put(self.main, "solo-sdd/config", text)

    def dev_view(self, **kw):
        return [dict(OPEN, headRefOid=self.head(), title="T", baseRefName="dev", **kw)]

    def advance_dev(self):
        helper = self.root / "helper"
        self.put(helper, "srv.txt", "x\n")
        g(helper, "add", "-A")
        g(helper, "commit", "-qm", "squash (#7)")
        g(helper, "push", "-q", "origin", "dev")

    @marks.slow
    def test_ship_targets_and_updates_from_base(self):
        e = self.mk()
        r = self.ship(e)  # the argument names main, the setting wins
        self.assertEqual((r.returncode, r.stdout), (0, f"PR #7 {URL} CI: green\n"), r.stderr)
        c = e.calls("gh", "pr", "create")[0]
        self.assertEqual(c[c.index("--base") + 1], "dev")
        self.assertTrue((self.wt / "dev.txt").exists(), "ship merged origin/dev into the branch")
        g(self.wt, "merge-base", "--is-ancestor", "origin/dev", "HEAD")  # raises when origin/dev is not in the branch

    def test_without_the_key_the_argument_stays(self):
        self.config("")
        e = self.mk()
        self.assertEqual(self.ship(e).returncode, 0)
        c = e.calls("gh", "pr", "create")[0]
        self.assertEqual(c[c.index("--base") + 1], "main")
        self.assertFalse((self.wt / "dev.txt").exists())

    @marks.slow
    def test_land_on_base_and_promotion_line(self):
        g(self.main, "checkout", "-q", "-b", "dev", "origin/dev")
        self.advance_dev()
        e = self.mk(view_json=self.dev_view())
        r = self.land(e)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.splitlines()[-2:], [f"PR #7 {URL} land: done",
                                                       "promotion: dev → staging: sdd-pr.py promote dev staging"])
        self.assertEqual(g(self.main, "rev-parse", "HEAD"), g(self.main, "rev-parse", "origin/dev"))
        self.assertEqual(g(self.main, "branch", "--show-current"), "dev")
        self.assertEqual(e.calls("gh", "pr", "create"), [])  # the promotion is only a line

    @marks.slow
    def test_land_main_folder_on_another_branch(self):
        main_before = g(self.main, "rev-parse", "main")
        g(self.main, "branch", "dev", "origin/dev")
        self.advance_dev()
        r = self.land(self.mk(view_json=self.dev_view()))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(g(self.main, "rev-parse", "main"), main_before, "main is not moved by a merge into dev")
        self.assertEqual(g(self.main, "rev-parse", "dev"), g(self.main, "rev-parse", "origin/dev"))

    @marks.slow
    def test_no_promotion_line_off_the_base(self):
        g(self.main, "checkout", "-q", "-b", "dev", "origin/dev")
        self.config("delivery.base: dev\n")  # no delivery.promote
        r = self.land(self.mk(view_json=self.dev_view()))
        self.assertEqual((r.returncode, r.stdout.splitlines()[-1]), (0, f"PR #7 {URL} land: done"), r.stderr)

    @marks.slow
    def test_no_promotion_line_for_a_pr_outside_the_base(self):
        g(self.main, "checkout", "-q", "-b", "dev", "origin/dev")
        self.config("delivery.base: staging\ndelivery.promote: main\n")  # a PR into dev is not a merge into the base
        r = self.land(self.mk(view_json=self.dev_view()))
        self.assertEqual((r.returncode, r.stdout.splitlines()[-1]), (0, f"PR #7 {URL} land: done"), r.stderr)

    def test_broken_settings_exit_1(self):
        self.config("# c\ndelivery.base dev\n")
        before = g(self.origin, "branch", "--list")
        e = self.mk()
        r = self.ship(e)
        self.assertEqual(r.returncode, 1)
        self.assertIn("settings: solo-sdd/config:2", r.stderr)
        self.assertEqual(e.calls("gh", "pr", "create"), [])
        self.assertEqual(g(self.origin, "branch", "--list"), before, "nothing pushed")
        e = self.mk(view_json=self.dev_view())
        r = self.land(e)
        self.assertEqual(r.returncode, 1)
        self.assertIn("settings: solo-sdd/config:2", r.stderr)
        self.assertEqual(e.calls("gh", "api", "-X", "PUT"), [])


class HumanMerge(ShipLandRepo):
    """Requirement: Human merge mode: merge and land leave the PR open; land --after-merge finishes after a person."""

    def setUp(self):
        super().setUp()
        self.put(self.main, "solo-sdd/config", "mode: team\n")  # the team default is delivery.merge-by: human

    def after(self, e):
        return e.run("land", str(self.main), str(self.wt), URL, "--after-merge")

    def test_land_refuses_then_after_merge_finishes(self):
        e = self.mk()
        r = self.land(e)
        self.assertEqual((r.returncode, r.stdout.strip()), (8, f"PR #7 waits for human merge: {URL}"), r.stderr)
        self.assertEqual(e.calls("gh", "api", "-X", "PUT"), [])
        self.assertTrue(self.wt.is_dir())
        r = self.after(e)  # the PR is still open: nothing moves
        self.assertEqual((r.returncode, r.stdout.strip()), (8, f"PR #7 waits for human merge: {URL}"), r.stderr)
        self.assertTrue(self.wt.is_dir())
        self.advance_origin()  # a person merged the PR on the server
        (e.d / "view.json").write_text(json.dumps([dict(OPEN, headRefOid=self.head(), state="MERGED")]))
        r = self.after(e)
        self.assertEqual((r.returncode, r.stdout.splitlines()[-1]), (0, f"PR #7 {URL} land: done"), r.stderr)
        self.assertEqual(g(self.main, "rev-parse", "main"), g(self.main, "rev-parse", "origin/main"))
        self.assertEqual(len(self.worktrees()), 1)
        self.assertEqual(g(self.main, "branch", "--list", "change/x"), "")
        self.assertEqual(e.calls("gh", "api", "-X", "PUT"), [], "the agent merged nothing")

    def test_merge_refuses(self):
        e = self.mk()
        e.env["GIT_DIR"] = str(self.main / ".git")  # merge reads the settings of the main folder of the current repository
        r = e.run("merge", URL, "squash", self.head())
        self.assertEqual((r.returncode, r.stdout.strip()), (8, f"PR #7 waits for human merge: {URL}"), r.stderr)
        self.assertEqual(e.calls("gh", "api"), [])

    def test_agent_mode_merges_as_before(self):
        self.put(self.main, "solo-sdd/config", "mode: team\ndelivery.merge-by: agent\n")
        r = self.land(self.mk())
        self.assertEqual((r.returncode, r.stdout.splitlines()[-1]), (0, f"PR #7 {URL} land: done"), r.stderr)

    def test_after_merge_in_agent_mode_never_merges(self):
        self.put(self.main, "solo-sdd/config", "")
        e = self.mk()
        r = self.after(e)
        self.assertEqual(r.returncode, 8, r.stderr)
        self.assertEqual(e.calls("gh", "api", "-X", "PUT"), [])

    def test_broken_settings_exit_1(self):
        self.put(self.main, "solo-sdd/config", "delivery.merge-by: bot\n")
        e = self.mk()
        r = self.land(e)
        self.assertEqual(r.returncode, 1)
        self.assertIn("settings: solo-sdd/config:1", r.stderr)
        self.assertEqual(e.calls("gh", "api", "-X", "PUT"), [])


class OpenBase(Base):
    """Requirement: Base branch from settings (open; settings of the main folder of the worktree)."""

    def test_open_takes_the_base(self):
        e = self.env()
        (e.d / "main/solo-sdd").mkdir(parents=True)
        (e.d / "main/solo-sdd/config").write_text("delivery.base: dev\n")
        r = e.run("open", str(e.d), "main", "T")
        self.assertEqual(r.returncode, 0, r.stderr)
        c = e.calls("gh", "pr", "create")[0]
        self.assertEqual(c[c.index("--base") + 1], "dev")

    def test_open_broken_settings(self):
        e = self.env()
        (e.d / "main/solo-sdd").mkdir(parents=True)
        (e.d / "main/solo-sdd/config").write_text("delivery.base: -x\n")
        r = e.run("open", str(e.d), "main", "T")
        self.assertEqual(r.returncode, 1)
        self.assertIn("settings: solo-sdd/config:1", r.stderr)
        self.assertEqual(e.calls("gh", "pr", "create"), [])
        self.assertEqual(e.calls("git", "-C", str(e.d), "push"), [])


def build_promote(root):
    """The bare origin and the work folder of Promote in root."""
    origin, work = root / "origin.git", root / "work"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True, env=GENV)
    subprocess.run(["git", "init", "-q", "-b", "main", str(work)], check=True, env=GENV)
    (work / "r").write_text("r\n")
    g(work, "add", "-A")
    g(work, "commit", "-qm", "init")
    g(work, "remote", "add", "origin", str(origin))


class Promote(Base):
    """Requirement: Promotion PR. The repositories are a copy of ones built once (tests/shared_repo.py)."""

    def setUp(self):
        folder, _ = shared_repo.template("Promote", build_promote)
        self.repo = shared_repo.copy(folder)
        self.addCleanup(shutil.rmtree, self.repo, True)
        self.work = self.repo / "work"

    def push(self, *branches):
        for b in branches:
            g(self.work, "push", "-q", "origin", "HEAD:refs/heads/" + b)

    def promote(self, e, frm, to):
        (e.d / "bin/git").unlink()  # git is real, gh is faked
        return subprocess.run([sys.executable, str(SCRIPT), "promote", frm, to], capture_output=True, text=True,
                              timeout=30, stdin=subprocess.DEVNULL, env=dict(e.env, **GITENV), cwd=self.work)

    def no_merge(self, e):
        self.assertEqual([c for c in e.journal() if c[0] == "gh" and ("merge" in c or "PUT" in c)], [])

    def test_opens_the_next_step(self):
        self.push("dev", "staging")
        e = self.env()
        r = self.promote(e, "dev", "staging")
        self.assertEqual((r.returncode, r.stdout.strip()), (0, f"PR #7 {URL} dev → staging: open, not merged"), r.stderr)
        c = e.calls("gh", "pr", "create")[0]
        self.assertEqual((c[c.index("--base") + 1], c[c.index("--head") + 1]), ("staging", "dev"))
        self.no_merge(e)

    def test_already_open_prints_the_same_url(self):
        e = self.env(list_json=[{"number": 42, "url": "https://github.com/o/r/pull/42"}])
        r = self.promote(e, "dev", "staging")
        self.assertEqual((r.returncode, r.stdout.strip()),
                         (0, "PR #42 https://github.com/o/r/pull/42 dev → staging: open, not merged"), r.stderr)
        lst = e.calls("gh", "pr", "list")[0]
        self.assertEqual((lst[lst.index("--head") + 1], lst[lst.index("--base") + 1]), ("dev", "staging"))
        self.assertEqual(e.calls("gh", "pr", "create"), [])
        self.no_merge(e)

    def test_release_pattern_takes_the_newest_version(self):
        self.push("staging", "release/1.9.0", "release/1.10.0", "release/1.2.0", "release/next", "releases/9.0.0",
                  "release/1.10.0-rc1")
        e = self.env()
        r = self.promote(e, "staging", "release/*")
        self.assertEqual(r.returncode, 0, r.stderr)
        c = e.calls("gh", "pr", "create")[0]
        self.assertEqual(c[c.index("--base") + 1], "release/1.10.0")
        self.no_merge(e)

    def test_option_like_names_refused(self):
        e = self.env()
        for frm, to in (("-x", "staging"), ("dev", "--upload-pack=x*")):
            r = e.run("promote", frm, to)  # fake git and gh: any call would show in the journal
            self.assertEqual(r.returncode, 1, (frm, to))
            self.assertIn("not a branch name", r.stderr)
        self.assertEqual(e.journal(), [])

    def test_refused_promotion_name(self):
        """Requirement Refused promotion name. Scenarios: An escape character, A long name."""
        for frm, want in (("x\x1by", "x\\x1by"), ("-" + "a" * 300, "-" + "a" * 199 + "...")):
            with self.subTest(want):
                e = self.env()
                r = e.run("promote", frm, "staging")
                self.assertEqual((r.returncode, r.stdout, r.stderr), (1, "", f"not a branch name: {want}\n"))
                self.assertEqual(e.journal(), [])

    def test_no_release_branch(self):
        self.push("staging")
        e = self.env()
        r = self.promote(e, "staging", "release/*")
        self.assertEqual(r.returncode, 1)
        self.assertIn("no branch matches release/* on origin", r.stderr)
        self.assertEqual(e.calls("gh", "pr"), [])

    def test_promotion_line_quotes_a_pattern(self):
        self.assertEqual(sp.promotion("staging", "release/*"),
                         "promotion: staging → release/*: sdd-pr.py promote staging 'release/*'")


LIST = "- [ ] amounts are in minor units\n- [x] refunds are idempotent\n* [ ] the charge is logged\nnot an item\n- [ ]   \n"
CONFIG = "checklist.money-safety.paths: billing/**\nchecklist.money-safety.file: docs/checklists/money-safety.md\n"
SECTION = "## Checklist: money-safety\n\n- [ ] amounts are in minor units\n- [ ] refunds are idempotent\n- [ ] the charge is logged\n"


TEXTS = ["amounts are in minor units", "refunds are idempotent", "the charge is logged", "keys are rotated",
         "limits are checked"]


def body(*ticks, head="Branch change/x, opened by sdd-pr.py\n\n"):
    """A body whose section holds the first len(ticks) items of TEXTS, ticked or not."""
    return head + "## Checklist: money-safety\n\n" + "".join("- [%s] %s\n" % ("x" if t else " ", TEXTS[i])
                                                             for i, t in enumerate(ticks))


def review(sha="abc123", login="person", state="APPROVED"):
    return {"login": login, "state": state, "commit_id": sha}


class PathChecklists(Base):
    """Requirement: Path checklists: open and ship add the section, merge and land gate on unticked items."""
    puts, no_merge = Merge.puts, Merge.no_merge

    def project(self, config=CONFIG, checklist=LIST, **files):
        files.setdefault("checks_json", GREEN)
        e = self.env(**files)
        (e.d / "main/solo-sdd").mkdir(parents=True)
        (e.d / "main/solo-sdd/config").write_text(config)
        if checklist is not None:
            (e.d / "main/docs/checklists").mkdir(parents=True)
            (e.d / "main/docs/checklists/money-safety.md").write_text(checklist)
        return e

    def edits(self, e):
        return e.calls("gh", "pr", "edit")

    def test_open_adds_the_section(self):  # Billing touched
        e = self.project(files_json=[frow("billing/charge.py")])
        r = e.run("open", str(e.d), "main", "T")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.splitlines(), [f"PR #7 checklist money-safety: 3 open items", f"PR #7 {URL}"])
        self.assertEqual(self.edits(e)[0][3:], [URL, "--body", SECTION])

    def test_open_by_another_spelling_and_a_folder_above(self):
        """Requirement: Owner check of other path spellings, scenario A checklist path in another letter case;
        Requirement: Owner check of folders above an owner path, scenario A folder above a checklist path; Requirement:
        Owner check of a folder in place of a protected file, scenario A path below a checklist path."""
        config = CONFIG.replace("checklist.money-safety", "checklist.db").replace("billing/**", "migrations/**, schema.sql")
        for path in ("Migrations/1.sql", "migrations", "schema.sql/x"):
            with self.subTest(path):
                e = self.project(config, files_json=[frow(path)])
                self.assertEqual(e.run("open", str(e.d), "main", "T").returncode, 0)
                self.assertIn("## Checklist: db\n", self.edits(e)[0][5])

    def test_short_list_edits_no_body(self):  # Whole list of changed files: Checklists of a new pull request
        e = self.project(files_json=[frow("README.md")], count_txt="2")
        r = e.run("open", str(e.d), "main", "T")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("checklist: PR files: 1 of 2", r.stderr)
        self.assertEqual(e.calls("gh", "pr", "edit"), [])

    def test_no_match_no_section(self):  # No checklist path
        e = self.project(files_json=[frow("README.md"), frow("docs/billing/x.md")])
        r = e.run("open", str(e.d), "main", "T")
        self.assertEqual((r.returncode, r.stdout.strip()), (0, f"PR #7 {URL}"), r.stderr)
        self.assertEqual(self.edits(e), [])
        r = e.run("merge", URL, "squash", "abc123")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_no_checklists_no_calls(self):  # a project without checklists: no extra gh calls
        e = self.env()
        e.run("open", str(e.d), "main", "T")
        self.assertEqual(e.calls("gh", "api"), [])
        self.assertEqual(e.calls("gh", "pr", "view"), [])

    def test_existing_body_kept_and_section_appended(self):
        e = self.project(files_json=[frow("billing/a.py")], view_json=[dict(OPEN, title="T", body="My notes\r\n")])
        e.run("open", str(e.d), "main", "T")
        self.assertEqual(self.edits(e)[0][5], "My notes\n\n" + SECTION)

    def test_repeated_ship_keeps_the_ticks(self):  # A repeated ship keeps the ticks
        e = self.project(files_json=[frow("billing/a.py")], view_json=[dict(OPEN, title="T", body=body(True, True, False))])
        r = e.run("open", str(e.d), "main", "T")
        self.assertEqual((r.returncode, r.stdout.strip()), (0, f"PR #7 {URL}"), r.stderr)
        self.assertEqual(self.edits(e), [])

    @marks.slow
    def test_own_file_is_a_path(self):  # The PR edits the checklist itself
        for f in ("docs/checklists/money-safety.md", "solo-sdd/config"):
            e = self.project(files_json=[frow(f)])
            e.run("open", str(e.d), "main", "T")
            self.assertEqual(self.edits(e)[0][5], SECTION, f)

    @marks.slow
    def test_broken_checklist_stops_before_the_push(self):  # A broken checklist
        for config, checklist, why in (
                ("checklist.money-safety.paths: billing/**\n", LIST, "set both checklist.money-safety.paths and checklist.money-safety.file"),
                (CONFIG, None, "docs/checklists/money-safety.md not readable"),
                (CONFIG, "# no items\n- [ ]\n", "docs/checklists/money-safety.md holds no `- [ ]` item")):
            e = self.project(config, checklist, files_json=[frow("billing/a.py")])
            for args in (("open", str(e.d), "main", "T"), ("merge", URL, "squash", "abc123")):
                r = e.run(*args)
                self.assertEqual(r.returncode, 1, (why, args))
                self.assertIn(f"checklist money-safety: {why}", r.stderr)
            self.assertEqual(e.calls("git", "-C", str(e.d), "push"), [])
            self.no_merge(e)

    def test_open_items_refuse(self):  # Open items: two of five unticked
        five = "".join("- [ ] %s\n" % x for x in TEXTS)
        e = self.project(checklist=five, files_json=[frow("billing/a.py")],
                         view_json=[dict(OPEN, title="T", body=body(True, False, True, False, True))])
        r = e.run("merge", URL, "squash", "abc123")
        self.assertEqual((r.returncode, r.stdout.strip()), (8, "PR #7 checklist money-safety: 2 open items"), r.stderr)
        self.no_merge(e)
        self.assertEqual(e.calls("gh", "pr", "checks"), [], "the gate goes before CI and the merge request")

    def test_all_ticked_merges(self):  # All ticked
        e = self.project(files_json=[frow("billing/a.py")], view_json=[dict(OPEN, title="T", body=body(True, True, True))],
                         reviews_json=[review()])
        r = e.run("merge", URL, "squash", "abc123")
        self.assertEqual((r.returncode, r.stdout.strip()), (0, f"PR #7 {URL} merged (squash)"), r.stderr)

    def test_section_edited_away(self):  # A section edited away
        e = self.project(files_json=[frow("billing/a.py")], view_json=[dict(OPEN, title="T", body="no section\n")])
        r = e.run("merge", URL, "squash", "abc123")
        self.assertEqual((r.returncode, r.stdout.strip()), (8, "PR #7 checklist money-safety: 3 open items"), r.stderr)
        self.no_merge(e)

    @marks.slow
    def test_the_file_items_count_not_the_marks(self):  # an emptied, cut or replaced section stays open
        for text, want in (("## Checklist: money-safety\n", 3),
                           ("## Checklist: money-safety\n- [x] fine\n", 3),
                           (body(True, True), 1),
                           (body(True, True, True) + "- [ ] one more check\n", 1),
                           (body(True, True, True).replace("refunds are", "refunds  are"), 0),
                           (body(True, True, True).replace("refunds are idempotent", "refunds are fine"), 1),
                           (body(True, True, True, head="## Checklist: money-safety\n- [ ] x\n"), 1),
                           (body(True, True, True), 0)):
            e = self.project(files_json=[frow("billing/a.py")], view_json=[dict(OPEN, title="T", body=text)],
                             reviews_json=[review()])
            r = e.run("merge", URL, "squash", "abc123")
            if want:
                self.assertEqual((r.returncode, r.stdout.strip()), (8, f"PR #7 checklist money-safety: {want} open items"), text)
                self.no_merge(e)
            else:
                self.assertEqual(r.returncode, 0, (text, r.stderr))

    def test_a_repeated_item_needs_each_tick(self):
        e = self.project(checklist="- [ ] check\n- [ ] check\n", files_json=[frow("billing/a.py")],
                         view_json=[dict(OPEN, title="T", body="## Checklist: money-safety\n- [x] check\n- [ ] check\n")])
        r = e.run("merge", URL, "squash", "abc123")
        self.assertEqual((r.returncode, r.stdout.strip()), (8, "PR #7 checklist money-safety: 1 open items"), r.stderr)

    def test_a_heading_without_a_name_is_no_section(self):
        e = self.env(checks_json=GREEN, view_json=[dict(OPEN, title="T", body="## Checklist:\n- [ ] template item\n")])
        self.assertEqual(e.run("merge", URL, "squash", "abc123").returncode, 0)

    def test_a_section_gates_without_settings(self):  # a person's section gates even when no checklist is set
        e = self.env(checks_json=GREEN, view_json=[dict(OPEN, title="T", body=body(False, head=""))])
        r = e.run("merge", URL, "squash", "abc123")
        self.assertEqual((r.returncode, r.stdout.strip()), (8, "PR #7 checklist money-safety: 1 open items"), r.stderr)

    def test_hostile_bodies(self):  # Hostile input: the body parser
        self.assertEqual(sp.sections(None), {})
        self.assertEqual(sp.sections(["## Checklist: a", "- [ ] x"]), {})
        self.assertEqual(sp.sections("## Checklist: a\r\n- [ ] x\r\n- [X] y\r\n- [x] z\r\n"), {"a": 1})
        self.assertEqual(sp.sections("## Checklist: a\n- [ ] x\n## Checklist: a\n- [ ] y\n"), {"a": 2})
        self.assertEqual(sp.sections("## Checklist: a\n- [ ] x\n### Notes\n- [ ] not an item of a\n"), {"a": 1})
        self.assertEqual(sp.sections("- [ ] before\n#hashtag line\n## Checklist: a\n#not-a-heading\n- [ ] x\n"), {"a": 1})
        start = cpu()
        self.assertEqual(sp.sections("## Checklist: big\n" + "- [ ] " + "a " * 20000 + "\n" + "- [ ] x\n" * 10000),
                         {"big": 10001})
        self.assertLess(cpu() - start, 2)


def first_section_only(body):
    """A mutant of sections: counts only the first section. The property must reject it."""
    found = sp.sections(body)
    return dict(list(found.items())[:1])


def check_sections(fn, blocks, eol):
    """Every section's count is exactly its unticked items, whatever the bullets, tick case, noise and line endings."""
    text, want = "", {}
    for name, items, noise in blocks:
        text += f"## Checklist: {name}" + eol + noise + eol
        for bullet, tick in items:
            text += f"{bullet} [{tick}] item" + eol
        want[name] = want.get(name, 0) + sum(t == " " for _, t in items)
        text += "## Other" + eol + "- [ ] outside" + eol
    assert fn(text) == want, (text, fn(text), want)


BLOCKS = st.lists(st.tuples(st.sampled_from(["money", "privacy", "a-1"]),
                            st.lists(st.tuples(st.sampled_from(["-", "*", "  -"]), st.sampled_from([" ", "x", "X"])), max_size=6),
                            st.sampled_from(["", "text", "    code", "#tag"])), max_size=5)


class ChecklistApproval(Base):
    """Requirement: Checklist approval: a ticked checklist also needs an approving review on the head commit by an
    account other than the PR author."""
    project, puts, no_merge = PathChecklists.project, Merge.puts, Merge.no_merge

    def merge(self, reviews=None, raw=None, ticks=(True, True, True), view=None, **files):
        if raw is not None:
            files["reviews_txt"] = raw
        elif reviews is not None:
            files["reviews_json"] = reviews
        e = self.project(files_json=[frow("billing/a.py")],
                         view_json=[view or dict(OPEN, title="T", body=body(*ticks))], **files)
        return e, e.run("merge", URL, "squash", "abc123")

    def refused(self, reviews=None, why="", **kw):
        e, r = self.merge(reviews, **kw)
        self.assertEqual((r.returncode, r.stdout.strip()), (8, "PR #7 checklist money-safety: no approval on abc123" + why),
                         (reviews, kw, r.stderr))
        self.no_merge(e)
        return e

    def test_ticked_not_approved(self):  # Ticked but not approved
        e = self.refused([])
        self.assertEqual(e.calls("gh", "pr", "checks"), [], "the gate goes before CI and the merge request")

    def test_approved_on_the_head_merges(self):  # Approved on the head commit
        e, r = self.merge([review()])
        self.assertEqual((r.returncode, r.stdout.strip()), (0, f"PR #7 {URL} merged (squash)"), r.stderr)
        c = e.calls("gh", "api", "repos/o/r/pulls/7/reviews")
        self.assertEqual(len(c), 1)
        self.assertIn("--paginate", c[0])

    def test_approval_before_a_new_commit(self):  # Approval before a new commit
        self.refused([review("old111")])

    @marks.slow
    def test_the_authors_own_review(self):  # The author's own review
        self.refused([review(login="owner")])
        self.refused([review(), review(state="CHANGES_REQUESTED")])
        self.refused([review(), review(state="COMMENTED")])
        self.refused([review(), review(state="DISMISSED")])
        e, r = self.merge([review(state="CHANGES_REQUESTED"), review(login="owner"), review()])
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_open_items_come_first(self):
        e, r = self.merge([], ticks=(True, False, True))
        self.assertEqual((r.returncode, r.stdout.strip()), (8, "PR #7 checklist money-safety: 1 open items"), r.stderr)
        self.assertEqual(e.calls("gh", "api", "repos/o/r/pulls/7/reviews"), [], "no review read while items are open")

    def test_reviews_cannot_be_read(self):  # Reviews cannot be read
        e = self.refused([review()], " (reviews not read: boom /reviews)", fail_json={"token": "/reviews", "code": 1})
        with mock.patch.object(sp, "sh", side_effect=subprocess.TimeoutExpired("gh", sp.REVIEWS_SEC)):
            ok, why = sp.read_reviews("o/r", "7")
        self.assertEqual((ok, why), (None, f"gh api: no answer in {sp.REVIEWS_SEC} s"))

    def test_author_not_read(self):
        self.refused([review()], " (reviews not read: no PR author)", view=dict(OPEN, title="T", body=body(True, True, True), author=None))

    @marks.slow
    def test_hostile_reviews(self):  # Hostile input: the reviews answer
        rows = json.dumps(review())
        for raw in (rows[:-5] + "\n", "not json\n", "[" + rows + "]\n", "5\n", "null\n", '"APPROVED"\n',
                    json.dumps({"state": "APPROVED", "commit_id": "abc123"}) + "\n",
                    json.dumps({"login": "person", "commit_id": "abc123"}) + "\n",
                    json.dumps({"login": "person", "state": "APPROVED"}) + "\n",
                    json.dumps({"login": "person", "state": ["APPROVED"], "commit_id": "abc123"}) + "\n",
                    json.dumps({"login": "person", "state": "APPROVED", "commit_id": 5}) + "\n",
                    rows + "\n" + json.dumps({"login": "x", "state": 1, "commit_id": "abc123"}) + "\n"):
            e, r = self.merge(raw=raw)
            self.assertEqual(r.returncode, 8, (raw, r.stdout, r.stderr))
            self.assertTrue(r.stdout.startswith("PR #7 checklist money-safety: no approval on abc123 (reviews not read: "),
                            (raw, r.stdout))
            self.no_merge(e)
        start = cpu()
        many = "".join(json.dumps(review(login="p%d" % i, state="COMMENTED")) + "\n" for i in range(10000))
        e, r = self.merge(raw=many)
        self.assertEqual((r.returncode, r.stdout.strip()), (8, "PR #7 checklist money-safety: no approval on abc123"))
        e, r = self.merge(raw=many + rows + "\n")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertLess(cpu() - start, 20)

    @marks.slow
    def test_null_login_or_commit(self):  # GitHub data: a deleted account (user null), a commit gone after a force-push
        for rows in ([{"login": None, "state": "CHANGES_REQUESTED", "commit_id": "abc123"}, review()],
                     [{"login": "ann", "state": "COMMENTED", "commit_id": None}, review()]):
            e, r = self.merge(rows)
            self.assertEqual(r.returncode, 0, (rows, r.stdout, r.stderr))
        self.refused([{"login": None, "state": "APPROVED", "commit_id": "abc123"}])
        self.refused([review(), {"login": "person", "state": "COMMENTED", "commit_id": None}])

    @marks.slow
    def test_a_settings_edit_waits_for_the_owner(self):
        # an edit of solo-sdd/config is a path of every checklist, and by the Owner-only paths gate (MODIFIED in
        # settings-delivery-items) it waits for the owner even with every item ticked and another account's approval
        e = self.project(files_json=[frow("solo-sdd/config")], view_json=[dict(OPEN, title="T")])
        r = e.run("merge", URL, "squash", "abc123")
        self.assertEqual((r.returncode, r.stdout.strip()), (8, "PR #7 waits for the owner: solo-sdd/config"), r.stderr)
        self.no_merge(e)
        for rows, want in (([], 8), ([review()], 8)):
            e = self.project(files_json=[frow("solo-sdd/config")], view_json=[dict(OPEN, title="T", body=body(True, True, True))],
                             reviews_json=rows)
            r = e.run("merge", URL, "squash", "abc123")
            self.assertEqual((r.returncode, r.stdout.strip()), (want, "PR #7 waits for the owner: solo-sdd/config"), rows)
            self.no_merge(e)

    def test_no_checklist_path_needs_no_review(self):  # No checklist path
        e = self.project(files_json=[frow("README.md")], view_json=[dict(OPEN, title="T")])
        r = e.run("merge", URL, "squash", "abc123")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(e.calls("gh", "api", "repos/o/r/pulls/7/reviews"), [])


def first_review_wins(reviews, author, sha):
    """A mutant of approved: takes the first review of each account instead of the latest. The property must reject it."""
    first = {}
    for r in reviews:
        first.setdefault(r["login"], r)
    return any(a != author and r["state"] == "APPROVED" and r["commit_id"] == sha for a, r in first.items())


def check_approval(fn, reviews, author, sha):
    """The gate opens exactly when some account other than the author has, as its latest review, an APPROVED one on sha."""
    want = False
    for i, r in enumerate(reviews):
        later = [x for x in reviews[i + 1:] if x["login"] == r["login"]]
        want = want or (not later and r["login"] != author and r["state"] == "APPROVED" and r["commit_id"] == sha)
    assert fn(reviews, author, sha) == want, (reviews, author, sha, want)


REVIEWS = st.lists(st.builds(lambda a, s, c: {"login": a, "state": s, "commit_id": c},
                             st.sampled_from(["owner", "ann", "bob"]),
                             st.sampled_from(["APPROVED", "CHANGES_REQUESTED", "COMMENTED", "DISMISSED", "PENDING"]),
                             st.sampled_from(["head", "old"])), max_size=8)


class ChecklistApprovalProperty(unittest.TestCase):
    """Requirement: Checklist approval (property): only the latest review of each non-author account counts."""

    @settings(max_examples=500, deadline=None)
    @given(REVIEWS, st.sampled_from(["owner", "ann"]))
    def test_checklist_approval_property(self, reviews, author):
        check_approval(sp.approved, reviews, author, "head")

    def test_first_review_mutant_fails(self):
        @settings(max_examples=500, deadline=None, database=None)
        @given(REVIEWS, st.sampled_from(["owner", "ann"]))
        def mutant(reviews, author):
            check_approval(first_review_wins, reviews, author, "head")
        with self.assertRaises(AssertionError):
            mutant()


class PathChecklistsProperty(unittest.TestCase):
    """Requirement: Path checklists (property): the gate counts exactly the unticked items of every section."""

    @settings(max_examples=300, deadline=None)
    @given(BLOCKS, st.sampled_from(["\n", "\r\n"]))
    def test_path_checklists_property(self, blocks, eol):
        check_sections(sp.sections, blocks, eol)

    def test_first_section_mutant_fails(self):
        @settings(max_examples=300, deadline=None, database=None)
        @given(BLOCKS, st.sampled_from(["\n", "\r\n"]))
        def mutant(blocks, eol):
            check_sections(first_section_only, blocks, eol)
        with self.assertRaises(AssertionError):
            mutant()


class LandChecklist(ShipLandRepo):
    """Requirement: Path checklists: land on real git stops at open items, then at no approval, and leaves the worktree."""

    @marks.slow
    def test_land_open_items_then_ticked(self):
        self.put(self.main, "solo-sdd/config", CONFIG)
        self.put(self.main, "docs/checklists/money-safety.md", LIST)
        e = self.mk(files_json=[frow("billing/charge.py")],
                    view_json=[dict(OPEN, headRefOid=self.head(), title="T", body=body(False, True, False))])
        r = self.land(e)
        self.assertEqual((r.returncode, r.stdout.strip()), (8, "PR #7 checklist money-safety: 2 open items"), r.stderr)
        self.assertEqual(e.calls("gh", "api", "-X", "PUT"), [])
        self.assertTrue(self.wt.is_dir())
        (e.d / "body.txt").write_text(body(True, True, True))  # a person ticked every item on GitHub
        r = self.land(e)  # Requirement: Checklist approval: ticked, not approved
        self.assertEqual((r.returncode, r.stdout.strip()), (8, f"PR #7 checklist money-safety: no approval on {self.head()}"),
                         r.stderr)
        self.assertTrue(self.wt.is_dir())
        (e.d / "reviews.json").write_text(json.dumps([review(self.head())]))  # another account approved the head
        r = self.land(e)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(e.calls("gh", "api", "-X", "PUT")), 1)


class StopProperty(unittest.TestCase):
    def run_one(self, cmd, fail_at):
        e = Env(view_json=[dict(OPEN, headRefOid="change/x", title="T")], checks_json=GREEN)
        try:
            copy = e.d / "sdd_pr.py"
            shutil.copy(SCRIPT, copy)
            (e.d / "sdd-worktree.py").write_text(WT_STUB)
            if fail_at is not None:
                step = TOKENS[cmd][fail_at]
                # ponytail: refresh with code 3 is a conflict (code 6), so the failing steps get codes 1 and 2
                (e.d / "fail.json").write_text(json.dumps({"token": step, "code": 1 + fail_at % 2}))
            args = ["ship", str(e.d), str(e.d), "main", "T"] if cmd == "ship" else ["land", str(e.d), str(e.d), URL, "squash"]
            p = subprocess.run([sys.executable, str(copy), *args], capture_output=True, text=True, timeout=60,
                               stdin=subprocess.DEVNULL, env=e.env)
            steps = SHIP_STEPS if cmd == "ship" else LAND_STEPS
            seen = []
            for c in e.journal():
                joined = " ".join(c[1:]) + " "
                if c[0] == "sdd-worktree":
                    joined = c[1]
                for i, (n, tok) in enumerate(steps):
                    if c[0] == n and tok in (" " + joined if n == "git" else joined):
                        seen.append(i)
            return p, seen
        finally:
            e.close()

    @marks.slow
    @settings(max_examples=marks.examples(25), deadline=None)
    @given(cmd=st.sampled_from(["ship", "land"]), fail_at=st.one_of(st.none(), st.integers(0, 5)))
    def test_ship_and_land_stop_property(self, cmd, fail_at):
        p, seen = self.run_one(cmd, fail_at)
        if fail_at is None:
            self.assertEqual((p.returncode, seen), (0, list(range(6))), p.stderr)
            return
        self.assertEqual(seen, list(range(fail_at + 1)), p.stderr)  # those before the failed one were called, those after were not
        want = 7 if cmd == "land" and fail_at > 0 else 1
        self.assertEqual(p.returncode, want, p.stderr)


def put_config(e, text, where="main"):
    """A solo-sdd/config in the fake main folder (the stub's --git-common-dir) or in another folder of the fake dir."""
    p = e.d / where / "solo-sdd" / "config"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


INFRA_LINE = f"PR #7 {URL} CI: infra"
NONE_LINE = f"PR #7 {URL} CI: none"
PLAN_403 = "gh: Upgrade to GitHub Pro or make this repository public to enable this feature. (HTTP 403)\n"


class CiWaitSettings(Base):
    """Requirement: CI wait settings and Required checks in CI wait: the limits from the main folder's settings."""

    def test_stuck_limit_above_the_timeout(self):  # A stuck limit above the timeout: no limit extends the whole wait
        e = self.env(rules_json=RULES, checks_json=[[DONE]])
        put_config(e, "delivery.ci-stuck: 900\n")
        r = e.run("wait", URL, "--timeout", "0.3", "--interval", "0.05")
        self.assertEqual((r.returncode, r.stdout.splitlines()), (4, [INFRA_LINE, STUCK_LINE]), r.stderr)
        self.assertEqual(r.stderr.splitlines(), ["limits: timeout 0.3 s (flag), stuck 900 s (file), no checks 180 s (default)"])

    def test_no_checks_limit_from_the_file(self):  # the 1200 s default timeout is not reached: the 1 s limit ends it
        e = self.env()
        put_config(e, "delivery.ci-no-checks: 1\n")
        r = e.run("wait", URL, "--interval", "0.05")
        self.assertEqual((r.returncode, r.stdout.splitlines()), (4, [INFRA_LINE, "no checks"]), r.stderr)


class MergeGateSettings(Base):
    """Requirement: Merge gate settings, PR merge, Required checks in CI wait, Rulesets not in the plan and Code scanning
    in CI wait."""

    def wait(self, e, *extra):
        return e.run("wait", URL, "--interval", "0.05", *extra)

    def test_ci_optional_with_a_required_check(self):  # none needs a base branch that requires no check
        e = self.env(rules_json=RULES)
        put_config(e, "delivery.require-ci: off\ndelivery.ci-no-checks: 1\n")
        r = self.wait(e, "--timeout", "5", "--stuck", "0.2")
        self.assertEqual((r.returncode, r.stdout.splitlines()), (4, [INFRA_LINE, STUCK_LINE]), r.stderr)
        r = e.run("merge", URL, "squash", "abc123")
        self.assertEqual(r.returncode, 1)
        self.assertIn("CI not green", r.stderr)
        self.assertEqual(e.calls("gh", "api", "-X", "PUT"), [])

    def test_ci_optional_with_unread_checks(self):  # a failed checks request is never "no checks"
        e = self.env(fail_json={"token": "checks", "code": 1})
        put_config(e, "delivery.require-ci: off\ndelivery.ci-no-checks: 1\n")
        r = self.wait(e, "--timeout", "3")
        self.assertEqual((r.returncode, r.stdout.splitlines()), (4, [INFRA_LINE, "checks not read: boom checks"]), r.stderr)
        r = e.run("merge", URL, "squash", "abc123")
        self.assertEqual(r.returncode, 1)
        self.assertIn("checks not read", r.stderr)
        self.assertEqual(e.calls("gh", "api", "-X", "PUT"), [])

    def test_unread_checks_with_a_required_check(self):  # a failed read never makes a required check "did not start"
        e = self.env(rules_json=RULES, fail_json={"token": "checks", "code": 1})
        r = self.wait(e, "--timeout", "0.5", "--stuck", "0.1")
        self.assertEqual((r.returncode, r.stdout.splitlines()), (4, [INFRA_LINE, "checks not read: boom checks"]), r.stderr)

    def test_ci_optional_with_unread_rules(self):  # rules not read: a required check may exist, so no none
        e = self.env(rulesfail_txt="x")
        put_config(e, "delivery.require-ci: off\ndelivery.ci-no-checks: 1\n")
        r = self.wait(e)
        self.assertEqual((r.returncode, r.stdout.splitlines()), (4, [INFRA_LINE, "no checks"]), r.stderr)
        r = e.run("merge", URL, "squash", "abc123")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(e.calls("gh", "api", "-X", "PUT"), [])

    def test_ci_optional_with_rulesets_not_in_the_plan(self):  # a free private repository: no rulesets, not unread
        for text, code in ((PLAN_403, 0), ("gh: Forbidden (HTTP 403)\n", 4),
                           ("gh: Resource not accessible by integration (HTTP 403)\n", 4),
                           ("gh: Upgrade to GitHub Pro or make this repository public (HTTP 500)\n", 4)):
            e = self.env(rulesfail_txt=text)
            put_config(e, "delivery.require-ci: off\ndelivery.ci-no-checks: 1\n")
            r = self.wait(e)
            want = (0, [NONE_LINE], False) if code == 0 else (4, [INFRA_LINE, "no checks"], True)
            self.assertEqual((r.returncode, r.stdout.splitlines(), WARNING in r.stderr), want, text)
            r = e.run("merge", URL, "squash", "abc123")
            self.assertEqual((r.returncode, len(e.calls("gh", "api", "-X", "PUT"))), (1, 0) if code else (0, 1), text)

    def test_rulesets_not_in_the_plan_keeps_classic(self):  # the classic protection is still read and counts
        e = self.env(rulesfail_txt=PLAN_403, branch_json={"protection": {"required_status_checks": {"contexts": [TITLE]}}})
        put_config(e, "delivery.require-ci: off\ndelivery.ci-no-checks: 1\n")
        r = self.wait(e, "--timeout", "5", "--stuck", "0.2")
        self.assertEqual((r.returncode, r.stdout.splitlines(), WARNING in r.stderr), (4, [INFRA_LINE, STUCK_LINE], False))
        e = self.env(rulesfail_txt=PLAN_403, branchfail_txt="1")  # a failed classic read still leaves the rules unread
        put_config(e, "delivery.require-ci: off\ndelivery.ci-no-checks: 1\n")
        r = self.wait(e)
        self.assertEqual((r.returncode, r.stdout.splitlines(), WARNING in r.stderr), (4, [INFRA_LINE, "no checks"], True))

    def test_scanning_off_sends_no_request(self):
        e = self.env(checks_json=[[DONE]], alerts_json=[alert(28)])
        put_config(e, "delivery.code-scanning: off\n")
        r = self.wait(e, "--timeout", "5")
        self.assertEqual((r.returncode, r.stdout.splitlines()), (0, [GREEN_LINE]), r.stderr)
        self.assertEqual([c for c in e.calls("gh", "api") if "/code-scanning/" in c[2]], [])


class PrShapeSettings(Base):
    """Requirement: PR shape settings: a draft PR kept by a gate or a failed ready request."""

    def test_a_gate_keeps_the_draft(self):  # a code 8 gate: no ready request
        e = self.env(checks_json=GREEN, view_json=[dict(OPEN, title="T", isDraft=True)],
                     files_json=[frow(".github/workflows/ci.yml")])
        put_config(e, "delivery.draft: on\n")
        r = e.run("merge", URL, "squash", "abc123")
        self.assertEqual(r.returncode, 8, r.stderr)
        self.assertEqual(e.calls("gh", "pr", "ready"), [])

    def test_a_failed_ready_request(self):
        e = self.env(checks_json=GREEN, view_json=[dict(OPEN, title="T", isDraft=True)],
                     fail_json={"token": "ready", "code": 1})
        put_config(e, "delivery.draft: on\n")
        r = e.run("merge", URL, "squash", "abc123")
        self.assertEqual(r.returncode, 1)
        self.assertIn("ready", r.stderr)
        self.assertEqual(e.calls("gh", "api", "-X", "PUT"), [])


class SettingsFromTheMainFolder(Base):
    """Requirement: Delivery settings from the main folder."""

    def test_a_pr_switches_ci_off_for_itself(self):
        e = self.env()
        put_config(e, "delivery.require-ci: off\ndelivery.ci-no-checks: 1\n", where="wt")
        r = e.run("wait", URL, "--timeout", "0.3", "--interval", "0.05")
        self.assertEqual((r.returncode, r.stdout.splitlines()), (4, [INFRA_LINE, "no checks"]), r.stderr)
        self.assertEqual(r.stderr, "", "the worktree's file is not read")
        r = e.run("merge", URL, "squash", "abc123")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(e.calls("gh", "api", "-X", "PUT"), [])

    def test_broken_settings_exit_1(self):
        e = self.env(checks_json=GREEN)
        put_config(e, "delivery.require-ci: maybe\n")
        r = e.run("wait", URL, "--timeout", "5", "--interval", "0.05")
        self.assertEqual((r.returncode, r.stdout), (1, ""))
        self.assertIn("delivery.require-ci takes on, off", r.stderr)
        r = e.run("merge", URL, "squash", "abc123")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(e.calls("gh", "api", "-X", "PUT"), [])


class ShipLandSettings(ShipLandRepo):
    """Requirement: CI wait settings, Ship and land, Land after green, PR shape settings on real git."""

    def test_ship_takes_the_limits_and_none(self):  # ship codes: 0 for none
        self.put(self.main, "solo-sdd/config", "delivery.require-ci: off\ndelivery.ci-no-checks: 1\n")
        r = self.ship(self.mk(checks_json=["none"]))
        self.assertEqual((r.returncode, r.stdout), (0, NONE_LINE + "\n"), r.stderr)
        self.assertIn("no checks 1 s (file)", r.stderr)

    def test_ship_opens_a_draft(self):
        self.put(self.main, "solo-sdd/config", "delivery.draft: on\n")
        e = self.mk()
        self.assertEqual(self.ship(e).returncode, 0)
        self.assertIn("--draft", e.calls("gh", "pr", "create")[0])

    def test_land_keeps_the_branch(self):  # Keep the branch
        self.put(self.main, "solo-sdd/config", "delivery.delete-branch: off\n")
        e = self.mk()
        r = self.land(e)
        self.assertEqual((r.returncode, r.stdout.splitlines()[-1]), (0, f"PR #7 {URL} land: done"), r.stderr)
        self.assertEqual(e.calls("gh", "api", "-X", "DELETE"), [])
        self.assertIn("change/x", g(self.main, "branch", "--list", "change/x"))
        self.assertEqual(len(self.worktrees()), 1)

    def test_land_deletes_a_team_prefix_branch(self):
        # Requirement: Branch and commit prefixes: land deletes the local <delivery.branch-prefix><id>, no other branch
        g(self.main, "branch", "-m", "change/x", "feat/x")
        head = self.head()
        for config, gone in (("", False), ("delivery.branch-prefix: feat/\n", True)):
            self.put(self.main, "solo-sdd/config", config)
            e = self.mk(view_json=[dict(OPEN, headRefOid=head, headRefName="feat/x", state="MERGED")])
            r = self.land(e)
            self.assertEqual((r.returncode, r.stdout.splitlines()[-1]), (0, f"PR #7 {URL} land: done"), r.stderr)
            self.assertEqual(g(self.main, "branch", "--list", "feat/x") == "", gone, config)

    def test_a_repeated_land_with_the_branch_kept(self):
        self.put(self.main, "solo-sdd/config", "delivery.delete-branch: off\n")
        head = self.head()
        self.assertEqual(worktree("remove", self.main, self.wt).returncode, 0)
        e = self.mk(view_json=[dict(OPEN, headRefOid=head, state="MERGED")])
        r = self.land(e)
        self.assertEqual((r.returncode, r.stdout.splitlines()[-1]), (0, f"PR #7 {URL} land: done"), r.stderr)
        self.assertIn("change/x", g(self.main, "branch", "--list", "change/x"))


TEAM = "delivery.base: dev\ndelivery.promote: staging, release/*, main\n"


class LineBranches(Base):
    """Requirement: Line branches stay after a merge (merge)."""

    def merge(self, config, head, base, **files):
        e = self.env(checks_json=GREEN, view_json=[dict(OPEN, headRefName=head, baseRefName=base, title="T")], **files)
        put_config(e, config)
        r = e.run("merge", URL, "merge", "abc123")
        lines = r.stdout.splitlines()
        self.assertEqual((r.returncode, lines[:1]), (0, [f"PR #7 {URL} merged (merge)"]), r.stderr)
        return lines[1:], [c[4] for c in e.calls("gh", "api", "-X", "DELETE")]

    def test_line_branches_stay_after_a_merge(self):
        for name, config, head, base, files in (
                ("A promotion PR", "delivery.base: dev\ndelivery.promote: main\n", "dev", "main", {}),
                ("A promotion between later stages", TEAM, "release/1.10.0", "main", {}),
                ("A promotion between later stages", TEAM, "staging", "release/1.10.0", {}),
                ("The default branch as the head", "", "main", "stable", {}),
                ("A setting names the branch, the default branch not read", TEAM, "dev", "main", {"default_json": "null"})):
            with self.subTest(name, head=head):
                self.assertEqual(self.merge(config, head, base, **files), ([f"branch {head} kept: a line branch"], []))

    def test_line_branches_stay_after_a_merge_default_not_read(self):  # The default branch not read
        for answer in ("null", '""'):
            lines, deleted = self.merge("delivery.base: dev\n", "main", "stable", default_json=answer)
            self.assertEqual((len(lines), deleted), (1, []), lines)
            self.assertTrue(lines[0].startswith("branch main not deleted: default branch not read"), lines)

    def test_line_branches_stay_after_a_merge_change_branch(self):  # A change branch in a team project
        self.assertEqual(self.merge(TEAM, "change/x", "dev"), ([], ["repos/o/r/git/refs/heads/change/x"]))


class LineBranchesLocal(ShipLandRepo):
    """Requirement: Line branches stay after a merge, on real git."""

    def line_repo(self):
        self.put(self.main, "solo-sdd/config", "delivery.branch-prefix: team/\ndelivery.base: team/dev\n")
        g(self.main, "branch", "-m", "change/x", "team/dev")

    def test_line_branches_stay_after_a_merge_land(self):  # A line branch under the branch prefix; Land of an open promotion PR
        self.line_repo()
        head = self.head()
        for state, first in (("OPEN", [f"PR #7 {URL} merged (squash)", "branch team/dev kept: a line branch"]), ("MERGED", [])):
            e = self.mk(view_json=[dict(OPEN, headRefOid=head, headRefName="team/dev", state=state, title="T")])
            r = self.land(e)
            lines = [x for x in r.stdout.splitlines() if "branch" in x or "PR #7" in x]
            self.assertEqual((r.returncode, lines), (0, first + [f"PR #7 {URL} land: done"]), r.stderr)
            self.assertEqual(e.calls("gh", "api", "-X", "DELETE"), [])
            self.assertIn("team/dev", g(self.main, "branch", "--list", "team/dev"))

    def test_line_branches_stay_after_a_merge_land_default_not_read(self):  # A change branch, the default branch not read
        e = self.mk(view_json=[dict(OPEN, headRefOid=self.head(), state="MERGED")], default_json="null")
        r = self.land(e)
        self.assertEqual((r.returncode, r.stdout.splitlines()[-1]), (0, f"PR #7 {URL} land: done"), r.stderr)
        self.assertIn("\nbranch change/x not deleted: default branch not read", "\n" + r.stdout)
        self.assertIn("change/x", g(self.main, "branch", "--list", "change/x"))

    def test_line_branches_stay_after_a_merge_main_folder_on_the_change_branch(self):  # The main folder on the change branch
        self.assertEqual(worktree("remove", self.main, self.wt).returncode, 0)
        g(self.main, "checkout", "-q", "change/x")
        self.assertEqual(g(self.main, "branch", "-r", "--list", "origin/HEAD"), "")
        e = self.mk(view_json=[dict(OPEN, headRefOid=g(self.main, "rev-parse", "HEAD"), title="T")])
        r = subprocess.run([sys.executable, str(SCRIPT), "merge", URL, "squash", g(self.main, "rev-parse", "HEAD")],
                           capture_output=True, text=True, timeout=30, stdin=subprocess.DEVNULL, env=e.env, cwd=self.main)
        self.assertEqual((r.returncode, r.stdout.splitlines()), (0, [f"PR #7 {URL} merged (squash)"]), r.stderr)
        self.assertEqual(len(e.calls("gh", "api", "-X", "DELETE")), 1)


NAMES = ("dev", "main", "staging", "release/1", "release/", "change/x")
STEMS = st.sampled_from(NAMES)


def check_line_branch(fn, base, promote, default, head):
    """merge's deletion under fn: none for a line branch or without GitHub's answer, one for any other branch."""
    sent = []

    def fake(*cmd, **kw):
        if "DELETE" in cmd:
            sent.append(cmd)
        out = {"repos/o/r": default or ""}.get(cmd[2], "0")
        return subprocess.CompletedProcess(cmd, 1 if cmd[2] == "repos/o/r" and default is None else 0, out, "")
    s = sp.effective(sp.parse_settings(f"delivery.base: {base}\ndelivery.promote: {', '.join(promote)}\n"))
    v = dict(OPEN, headRefName=head, title="T")
    with mock.patch.multiple(sp, sh=fake, view=lambda url: v, pr_settings=lambda root: s, owner_gate=lambda *a: [],
                             checklist_gate=lambda *a: {}, approval_gate=lambda *a: [], line_branch=fn,
                             checks=lambda url: ([chk("pass")], "")), mock.patch("sys.stdout", io.StringIO()):
        assert sp.cmd_merge(URL, "merge", "abc123", main=NO_SETTINGS) == 0
    line = head == base or head == default or head in promote or any(
        head[:len(x) - 1] == x[:-1] for x in promote if x[-1] == "*")
    assert len(sent) == (0 if line or default is None else 1), (base, promote, default, head, sent)


class LineBranchesProperty(unittest.TestCase):
    @given(STEMS, st.lists(st.one_of(STEMS, st.sampled_from(("release/*", "change/*", "*"))), min_size=1, max_size=3),
           st.one_of(st.none(), STEMS), STEMS, st.sampled_from(("", "", "2", "/x")))
    @example("dev", ["main"], "main", "dev", "")
    @example("dev", ["main"], "main", "dev", "2")
    @example("dev", ["release/*"], "main", "release/1", "")
    @example("dev", ["*"], "main", "change/x", "")
    @example("dev", ["staging"], None, "change/x", "")
    def test_line_branches_stay_after_a_merge_property(self, base, promote, default, stem, tail):
        check_line_branch(sp.line_branch, base, promote, default, stem.rstrip("/") + tail)

    def test_no_line_branch_check_mutant_fails(self):
        with self.assertRaises(AssertionError):
            check_line_branch(lambda s, url, branch: None, "dev", ["main"], "main", "dev")


class Args(Base):
    def test_usage(self):
        e = self.env()
        for a in ([], ["open", "x"], ["wait"], ["wait", URL, "--bogus", "1"], ["wait", URL, "--timeout", "x"], ["wait", URL, "--stuck", "x"],
                  ["merge", URL, "fast", "h"], ["nope"],
                  ["merge", URL, "squash", "h", "--title"], ["merge", URL, "squash", "h", "--bogus", "x"]):
            r = e.run(*a)
            self.assertEqual(r.returncode, 2, a)
            self.assertIn("usage", r.stderr)


if __name__ == "__main__":
    unittest.main()
