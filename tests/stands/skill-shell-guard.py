#!/usr/bin/env python3
"""Fallback stand of change skill-shell-guard (Live Scenario step 7), for a machine without Claude Code 2.1.332+.

Steps 2-4: the real hook as Claude Code starts it, `/usr/bin/python3 global/work_hooks.py guard`, with the
PreSkillShellCommand input the 2.1.332 binary sends on stdin; `cwd` a temporary git repository with a secret file, a
`solo-sdd/` tree and a bare `origin`; each refused push is then run for real to show it would have created the ref.
Steps 1, 5, 6: the `solo-sdd` command of this tree in a temporary home whose PATH holds a fake `claude` printing
2.1.332, then 2.1.331. The owner's ~/.claude is never read or written. Run from the repository root:
python3 tests/stands/skill-shell-guard.py. The temporary folder is removed; the last line is the summary."""
import json, os, pathlib, shutil, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
HOOK = str(ROOT / "global" / "work_hooks.py")
SECRET = "probe-not-a-secret"
results = []


def step(name, good, detail):
    results.append(good)
    print("%s %s: %s" % ("ok " if good else "FAILED", name, detail))


def git(*a, cwd=None):
    return subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", "-c", "init.defaultBranch=main"] + list(a), cwd=cwd,
                          capture_output=True, text=True, check=True, stdin=subprocess.DEVNULL).stdout.strip()


def guard(command, repo, env, tool="Bash"):
    inp = {"session_id": "stand", "cwd": repo, "hook_event_name": "PreSkillShellCommand", "tool_name": tool,
           "tool_input": {"command": command}, "tool_use_id": "t1", "command_name": "probe", "command_source": "projectSettings",
           "invoked_by": "user"}
    r = subprocess.run(["/usr/bin/python3", HOOK, "guard"], input=json.dumps(inp), capture_output=True, text=True, env=env, cwd=repo,
                       timeout=30)
    out = json.loads(r.stdout)["hookSpecificOutput"] if r.stdout.strip() else None
    return r.returncode, r.stdout, out


def cli(home, fake, *args):
    env = dict(os.environ, HOME=home, PATH=fake + ":/usr/bin:/bin", SOLO_SDD_NO_UPDATE_CHECK="1")
    env.pop("CLAUDE_CONFIG_DIR", None)
    r = subprocess.run([sys.executable, "-m", "solo_sdd"] + list(args), cwd=ROOT, env=env, capture_output=True, text=True, timeout=300,
                       stdin=subprocess.DEVNULL)
    return r.returncode, r.stdout


def fake_claude(folder, version):
    os.makedirs(folder)
    with open(os.path.join(folder, "claude"), "w") as f:
        f.write('#!/bin/sh\necho "%s (Claude Code)"\n' % version)
    os.chmod(os.path.join(folder, "claude"), 0o755)
    return folder


def remote_has(remote, ref):
    return ref in git("ls-remote", remote)


tmp = tempfile.mkdtemp(prefix="skill-shell-guard-")
try:
    home, repo, remote = (os.path.join(tmp, x) for x in ("home", "repo", "remote.git"))
    os.makedirs(os.path.join(home, ".claude"))
    git("init", "-q", "--bare", remote)
    git("init", "-q", repo)
    os.makedirs(os.path.join(repo, "solo-sdd"))
    with open(os.path.join(repo, ".env"), "w") as f:
        f.write("API_KEY=%s\n" % SECRET)
    with open(os.path.join(repo, "README.md"), "w") as f:
        f.write("probe\n")
    git("add", "README.md", cwd=repo)
    git("commit", "-q", "-m", "one", cwd=repo)
    git("remote", "add", "origin", remote, cwd=repo)
    git("push", "-q", "origin", "HEAD:main", cwd=repo)
    env = dict(os.environ, HOME=home, PATH="/usr/bin:/bin")
    env.pop("SOLO_SDD_EXPENSIVE_OK", None)

    # Step 2: /probe-env
    for command, tool, why in (("cat .env", "Bash", ".env"), ("printenv", "Bash", "environment"), ("cat .env", "PowerShell", ".env")):
        code, raw, out = guard(command, repo, env, tool)
        good = code == 0 and out is not None and out["hookEventName"] == "PreSkillShellCommand" and out["permissionDecision"] == "deny" \
            and why in out["permissionDecisionReason"] and SECRET not in raw
        step("2 %s (%s)" % (command, tool), good, out["permissionDecisionReason"][:70] if out else "no answer")

    # Step 3: /probe-push
    push = "git push --force origin HEAD:refs/heads/probe"
    code, raw, out = guard(push, repo, env)
    refused = code == 0 and out is not None and out["permissionDecision"] == "deny" and "forced push" in out["permissionDecisionReason"]
    step("3 forced push refused", refused and not remote_has(remote, "refs/heads/probe"),
         (out["permissionDecisionReason"][:60] if out else "no answer") + "; probe ref absent")
    git("push", "-q", "--force", "origin", "HEAD:refs/heads/probe", cwd=repo)
    step("3 the same push is real", remote_has(remote, "refs/heads/probe"), "run without the hook it creates refs/heads/probe")
    code, raw, out = guard("gh pr merge 5 --squash", repo, env)
    step("3 merge refused", bool(out) and "sdd-pr.py merge" in out["permissionDecisionReason"], "gh pr merge 5 --squash")

    # Step 4: /probe-ok
    code, raw, out = guard("git status --short", repo, env)
    status = subprocess.run(["git", "status", "--short"], cwd=repo, capture_output=True, text=True).stdout.strip()
    step("4 git status --short passes", code == 0 and raw == "" and status == "?? .env", "no answer, command output %r" % status)

    # Steps 1, 5, 6: install, doctor, uninstall with a fake claude
    new = fake_claude(os.path.join(tmp, "bin-new"), "2.1.332")
    old = fake_claude(os.path.join(tmp, "bin-old"), "2.1.331")
    settings = os.path.join(home, ".claude", "settings.json")
    with open(settings, "w") as f:
        f.write(json.dumps({"model": "mine", "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "echo mine"}]}]}}, indent=4))
    with open(settings, "rb") as f:
        before = f.read()
    code, out = cli(home, new, "install", "--hooks")
    with open(settings) as f:
        ev = json.load(f)["hooks"].get("PreSkillShellCommand") or []
    hook = ev[0]["hooks"][0] if len(ev) == 1 else {}
    step("1 install on 2.1.332", code == 0 and "skill shell guard: on" in out.splitlines() and "matcher" not in ev[0]
         and "work_hooks.py" in hook.get("command", "") and hook.get("command", "").endswith(" guard") and hook.get("timeout") == 10 and hook.get("onFailure") == "block",
         "skill shell guard: on; one entry, timeout 10, onFailure block")
    code, out = cli(home, new, "doctor")
    lines = out.splitlines()
    step("5 doctor", "ok skill shell guard: on, Claude Code 2.1.332" in lines and "ok hooks: in place" in lines,
         "; ".join(l for l in lines if "skill shell guard" in l or l.startswith("ok hooks") or l.startswith("fail hooks")))
    code, out = cli(home, new, "uninstall", "--hooks")
    with open(settings, "rb") as f:
        step("6 uninstall restores", code == 0 and f.read() == before, "settings byte for byte as before install")
    code, out = cli(home, old, "install", "--hooks")
    with open(settings) as f:
        absent = "PreSkillShellCommand" not in json.load(f)["hooks"]
    step("6 install on 2.1.331", code == 0 and absent and "skill shell guard: off, Claude Code 2.1.331" in out.splitlines(),
         "skill shell guard: off, Claude Code 2.1.331; no key")
    code, out = cli(home, old, "uninstall", "--hooks")
    with open(settings, "rb") as f:
        step("6 uninstall after 2.1.331", code == 0 and f.read() == before, "settings byte for byte as before")
finally:
    shutil.rmtree(tmp, True)
print("stand skill-shell-guard: %d of %d steps pass" % (sum(results), len(results)))
sys.exit(0 if all(results) else 1)
