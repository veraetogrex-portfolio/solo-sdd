#!/usr/bin/env node
// npm wrapper: runs the solo_sdd module from the package root with the same arguments, streams and exit code.
"use strict";
const { spawnSync } = require("child_process");
const path = require("path");

const root = path.resolve(__dirname, "..");
const candidates = [process.env.SOLO_SDD_PYTHON, "python3", "python"].filter(Boolean);
const found = [];
let python = null;
for (const cmd of candidates) {
  // -V runs no code, so nothing of the current folder; Python 2 answers on stderr.
  const r = spawnSync(cmd, ["-V"], { encoding: "utf8" });
  const m = r.status === 0 && /\d+\.\d+/.exec(r.stdout + r.stderr);
  if (!m) continue;
  const version = m[0];
  found.push(version);
  const [major, minor] = version.split(".").map(Number);
  if (major > 3 || (major === 3 && minor >= 9)) {
    python = cmd;
    break;
  }
}
if (!python) {
  console.log(`solo-sdd: Python 3.9+ needed (found: ${found.length ? found.join(", ") : "none"})`);
  process.exit(1);
}
const env = { ...process.env };
env.PYTHONPATH = env.PYTHONPATH ? root + path.delimiter + env.PYTHONPATH : root;
// Like python -m solo_sdd, but isolated (-I): neither the current folder nor PYTHONPATH is on the module path. Taking the folder
// away inside the code is too late: Python 3.13+ imports linecache for -c before it runs. PYTHONPATH is for child processes.
const run = "import runpy, sys; sys.path.insert(0, sys.argv.pop(1)); runpy.run_module('solo_sdd', run_name='__main__', alter_sys=True)";
const r = spawnSync(python, ["-Ic", run, root, ...process.argv.slice(2)], { stdio: "inherit", env });
if (r.error) {
  console.error(`solo-sdd: ${r.error.message}`);
  process.exit(1);
}
if (r.signal) process.kill(process.pid, r.signal);
process.exit(r.status === null ? 1 : r.status);
