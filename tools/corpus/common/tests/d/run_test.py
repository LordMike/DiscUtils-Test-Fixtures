#!/usr/bin/env python3
"""Simulated run of driver.py: the fixed pipeline, folder locks, budgets, xref gating, fix scope, gates, reap, latency, questions.

Usage:  python tools/corpus/common/tests/d/run_test.py      (Python 3.9+; works in a temporary folder, removes it at the end)
Prints one line per check and `ALL PASSED`, or stops at the first failing check with exit 1.
"""
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
DRIVER = HERE.parents[1] / "driver.py"
GATE = HERE / "gate_ok.py"
W = Path(tempfile.mkdtemp(prefix="driver-test-"))


def drv(*args, ok=True):
    p = subprocess.run([sys.executable, str(DRIVER), "--fs", "t", "--work", str(W), *args], capture_output=True, text=True)
    if ok is not None and (p.returncode == 0) != ok:
        sys.exit(f"FAIL: driver {' '.join(args)} -> {p.returncode}\n{p.stdout}\n{p.stderr}")
    return p


def check(cond, what):
    if not cond:
        sys.exit(f"FAIL: {what}")
    print(f"ok  {what}")


def nxt():
    return [json.loads(l) for l in drv("next").stdout.splitlines() if l.strip()]


def write(uid, recs):
    f = W / uid / "out.jsonl"
    f.write_text("".join(json.dumps(r) + "\n" for r in recs), encoding="utf-8")


def state():
    return json.loads((W / "driver" / "state.json").read_text(encoding="utf-8"))


plan = {"concurrency": 4, "review_batches": 2,
        "gates": [f'"{sys.executable}" "{GATE}" {{out}}'],
        "steps": {"research": {"units": 6}}}
(W / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
drv("init", "--plan", str(W / "plan.json"))

# --- produce two outputs; locks
drv("add", "--kind", "produce", "--step", "research", "--area", "alloc", "--unit", "alloc")
drv("add", "--kind", "produce", "--step", "research", "--area", "dir", "--unit", "dir")
got = nxt()
check([u["id"] for u in got] == ["research/alloc", "research/dir"], "next hands out both produce units")
drv("start", "research/alloc")
check("folder has a writer" in drv("start", "research/alloc", ok=False).stderr, "a second writer is refused by the folder lock")
drv("start", "research/dir")
write("research/alloc", [{"id": "T-ALLOC-001", "name": "a", "interacts_with": ["ref:dir/htree leaf block"]}])
write("research/dir", [{"id": "T-DIR-001", "name": "d"}])
drv("done", "research/alloc")
check(not (W / "research/alloc/LOCK").exists(), "done releases the lock")
check(any(u["kind"] == "xref" and u["area"] == "dir" for u in state()["units"].values()),
      "a ref: placeholder became an xref unit of the owning area")
check("not merge-ready" in drv("merge-ready", ok=False).stderr, "merge-ready refuses while the xref unit is open")

# --- gates run before review; reviews; pipelined settle
got = nxt()
s = state()["units"]
check(s["research/alloc.gate1"]["status"] == "done", "gate ran on the produce output before review")
reviews = [u["id"] for u in got if u["kind"] == "review"]
check(reviews == ["research/alloc.review-1", "research/alloc.review-2"], "two review batches handed out after the gate")
check(len(got) <= 3, "next respects the concurrency (4, one running)")
for r in reviews:
    drv("start", r)
drv("done", reviews[0])
check("research/alloc.settle" not in state()["units"], "settle waits for all of its output's reviews")
drv("done", reviews[1])
check("research/dir.settle" not in state()["units"], "dir is still in production")
got = nxt()
check(any(u["id"] == "research/alloc.settle" for u in got), "alloc settle is ready while dir is still producing (pipelining)")
drv("start", "research/alloc.settle")
write("research/alloc.settle", [{"id": "T-ALLOC-001", "name": "a2"}])
(W / "changed.tsv").write_text("T-ALLOC-001\tname\n", encoding="utf-8")
drv("done", "research/alloc.settle", "--changed", str(W / "changed.tsv"))
got = nxt()
check(state()["units"]["research/alloc.gate2"]["status"] == "done", "gate ran again after the settle")
rr = [u for u in got if u["kind"] == "re-review"]
check(rr and rr[0]["changed"].endswith("changed.tsv"), "one re-review of the changed claims only")
drv("start", rr[0]["id"])
drv("done", rr[0]["id"], "--disputes", "2")
st = state()
check(st["incomplete"] and st["incomplete"][0]["disputes"] == 2, "remaining disputes are marked incomplete")
check("still disputed" in (W / "questions.md").read_text(encoding="utf-8"), "a question is raised at once")
check(not any(u["kind"] == "re-review" and u["status"] == "queued" for u in st["units"].values()), "no second re-review")
check(any(f["output"] == "research/alloc" for f in st["finished"]), "the output's pipeline is finished")

# --- gate failure stops the pipeline
write("research/dir", [{"id": "T-DIR-001", "name": "BAD"}])
drv("done", "research/dir")
nxt()
check(state()["units"]["research/dir.gate1"]["status"] == "failed", "a failing gate fails the unit")
check(not any(u["id"].startswith("research/dir.review") for u in state()["units"].values()), "no review after a failed gate")

# --- budget: step research has 6 units; 2 produce + 2 review + 1 settle + 1 re-review started = 6
drv("add", "--kind", "produce", "--step", "research", "--area", "inode", "--unit", "inode")
got = nxt()
check(not any(u["id"] == "research/inode" for u in got), "next hands out nothing past the step budget")
check("STOPPED at budget" in drv("status").stdout and "research/inode" in drv("status").stdout,
      "status reports the step stopped and what is left")
drv("budget", "--step", "research", "--units", "20")
check(any(u["id"] == "research/inode" for u in nxt()), "raising the budget releases the unit")

# --- xref unit closes; merge-ready
x = [u for u in state()["units"].values() if u["kind"] == "xref"][0]["id"]
nxt()
drv("start", x)
drv("done", x)
drv("fail", "research/inode", "--reason", "simulated")
check(drv("merge-ready").returncode == 0, "merge-ready once no xref unit is open")

# --- fix units: explicit list, scope checked
before = W / "before.jsonl"
before.write_text(json.dumps({"id": "A", "since": "v1"}) + "\n" + json.dumps({"id": "B", "since": "v1"}) + "\n", encoding="utf-8")
fl = W / "fix.txt"
fl.write_text("A\tsince\n", encoding="utf-8")
drv("add", "--kind", "fix", "--step", "fix", "--area", "alloc", "--unit", "fix-1", "--fix-list", str(fl), "--before", str(before))
check("explicit list" in drv("add", "--kind", "fix", "--step", "fix", "--area", "alloc", "--unit", "fix-x", ok=False).stderr,
      "a fix unit without a record list is refused")
nxt()
drv("start", "fix/fix-1")
write("fix/fix-1", [{"id": "A", "since": "v2"}, {"id": "B", "since": "v9"}])
check("outside the fix list" in drv("done", "fix/fix-1", ok=False).stderr, "a change outside the fix list fails the fix unit")
check(state()["units"]["fix/fix-1"]["status"] == "failed", "the failure is kept in the queue")
drv("add", "--kind", "fix", "--step", "fix", "--area", "alloc", "--unit", "fix-2", "--fix-list", str(fl), "--before", str(before))
nxt()
drv("start", "fix/fix-2")
write("fix/fix-2", [{"id": "A", "since": "v2"}, {"id": "B", "since": "v1"}])
drv("done", "fix/fix-2")
got = nxt()
rr = [u for u in got if u["id"] == "fix/fix-2.re-review"]
check(rr and Path(rr[0]["changed"]).read_text(encoding="utf-8") == "A\tsince\n", "an in-scope fix goes to gate and one re-review of A.since")

# --- reap: a process a unit started outlives it
proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"])
drv("start", "fix/fix-2.re-review", "--pid", str(proc.pid))
check("running" in drv("reap").stdout, "reap leaves a running unit's process alone")
drv("done", "fix/fix-2.re-review")
out = drv("reap", "--kill").stdout
time.sleep(1)
check("LEFTOVER" in out and proc.poll() is not None, "reap --kill kills a finished unit's leftover process")

# --- latency: tool calls slow down -> lower concurrency suggested
drv("add", "--kind", "produce", "--step", "late", "--area", "x", "--unit", "x")
nxt()
drv("start", "late/x")
now = time.time()
lines = [f"{now - 3000 + i}\t1.0\tRead" for i in range(30)] + [f"{now - 60 + i}\t6.0\tBash" for i in range(10)]
(W / "late/x/timings.tsv").write_text("\n".join(lines) + "\n", encoding="utf-8")
check("SUGGEST concurrency" in drv("status").stdout, "status suggests a lower concurrency when tool latency rises")

log = (W / "driver/log.jsonl").read_text(encoding="utf-8").splitlines()
check(len(log) > 20 and all(json.loads(l)["event"] for l in log), "every step is in the append-only log")
shutil.rmtree(W, ignore_errors=True)
print("ALL PASSED")
