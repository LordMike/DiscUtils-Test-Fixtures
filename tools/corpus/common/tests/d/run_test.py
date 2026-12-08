#!/usr/bin/env python3
"""Simulated run of driver.py: pipeline with per-step gates and review batches, locks, budgets, xref gating, settle and fix scope,
disputes into a dispute unit, retry-gate, script units, auto-reap, unit-time concurrency suggestion.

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
    (W / uid / "out.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs), encoding="utf-8")


def state():
    return json.loads((W / "driver" / "state.json").read_text(encoding="utf-8"))


def units():
    return state()["units"]


def run_through(uid):
    drv("start", uid)
    drv("done", uid)


gate = f'"{sys.executable}" "{GATE}" {{out}}'
plan = {"concurrency": 4, "steps": {"research": {"units": 7, "gates": [gate], "review_batches": 2},
                                    "fix": {"gates": [gate]}}}
check("no run plan" in drv("init", ok=False).stderr, "init refuses without <work>/run-plan.json")
(W / "run-plan.json").write_text(json.dumps(plan), encoding="utf-8")
drv("init")
check("has no `gates`" in drv("add", "--kind", "produce", "--step", "other", "--area", "a", "--unit", "a", ok=False).stderr,
      "a produce unit of a step without gates in the run plan is refused")

# --- produce two outputs; locks; xref
drv("add", "--kind", "produce", "--step", "research", "--area", "alloc", "--unit", "alloc")
drv("add", "--kind", "produce", "--step", "research", "--area", "dir", "--unit", "dir")
check([u["id"] for u in nxt()] == ["research/alloc", "research/dir"], "next hands out both produce units")
drv("start", "research/alloc")
check("folder has a writer" in drv("start", "research/alloc", ok=False).stderr, "a second writer is refused by the folder lock")
drv("start", "research/dir")
write("research/alloc", [{"id": "T-ALLOC-001", "scenario": "a", "interacts_with": ["ref:dir/htree leaf block"]},
                         {"id": "T-ALLOC-002", "scenario": "b"}])
drv("done", "research/alloc")
check(not (W / "research/alloc/LOCK").exists(), "done releases the lock")
x = [u for u in units().values() if u["kind"] == "xref"]
check(len(x) == 1 and x[0]["area"] == "dir" and x[0]["ref"] == "ref:dir/htree leaf block", "a ref: placeholder became an xref unit")
check("not merge-ready" in drv("merge-ready", ok=False).stderr, "merge-ready refuses while the xref unit is open")

# --- per-step gate and review batches; pipelined settle
got = nxt()
check(units()["research/alloc.gate-produce"]["status"] == "done", "the step's gate ran on the produce output before review")
reviews = [u["id"] for u in got if u["kind"] == "review"]
check(reviews == ["research/alloc.review-1", "research/alloc.review-2"], "review_batches of the step: two review units")
check(len(got) <= 3, "next respects the concurrency (4, one running)")
for r in reviews:
    drv("start", r)
drv("done", reviews[0])
check("research/alloc.settle" not in units(), "settle waits for all of its output's reviews")
check("belongs to a re-review" in drv("done", reviews[1], "--disputes-file", __file__, ok=False).stderr,
      "--disputes-file is taken only from a re-review")
drv("done", reviews[1])
got = nxt()
st = [u for u in got if u["id"] == "research/alloc.settle"]
check(st and "research/dir" not in [u["id"] for u in got], "alloc settle is ready while dir is still producing (pipelining)")
check(Path(st[0]["fix_list"]).read_text().split() == ["T-ALLOC-001", "T-ALLOC-002"] and Path(st[0]["before"]).is_file(),
      "the settle is given the output's records and their IDs")

# --- settle out of scope, then a good settle
drv("start", "research/alloc.settle")
write("research/alloc.settle", [{"id": "T-ALLOC-001", "scenario": "a"}])
check("outside the fix list" in drv("done", "research/alloc.settle", ok=False).stderr,
      "a settle that drops a record it was given fails check-fix-scope")
check(units()["research/alloc.settle"]["status"] == "failed", "the failed settle is kept in the queue")
before = W / "alloc-records.jsonl"
shutil.copyfile(W / "research/alloc/out.jsonl", before)
drv("add", "--kind", "settle", "--step", "research", "--area", "alloc", "--unit", "alloc.settle-2", "--before", str(before))
nxt()
drv("start", "research/alloc.settle-2")
write("research/alloc.settle-2", [{"id": "T-ALLOC-001", "scenario": "a2"}, {"id": "T-ALLOC-002", "scenario": "b"},
                                  {"id": "T-ALLOC-003", "scenario": "stub from review"}])
drv("done", "research/alloc.settle-2")
got = nxt()
check(units()["research/alloc.settle-2.gate-settle"]["status"] == "done", "the gate ran again after the settle")
rr = [u for u in got if u["kind"] == "re-review"]
check(rr and Path(rr[0]["changed"]).read_text().split() == ["T-ALLOC-001", "T-ALLOC-003"],
      "one re-review of the changed and added records only")

# --- disputes after the re-review -> dispute unit with set-open; no second settle
drv("start", rr[0]["id"])
(W / "disputes.tsv").write_text("T-ALLOC-001\tIs the stub a separate form?\n", encoding="utf-8")
drv("done", rr[0]["id"], "--disputes-file", str(W / "disputes.tsv"))
s = state()
check(s["open"] and s["open"][0]["ids"] == ["T-ALLOC-001"], "remaining disputes are recorded under `open`")
check(not any(u["kind"] == "settle" and u["status"] == "queued" for u in s["units"].values()), "no second settle")
dp = [u for u in nxt() if u["id"].endswith(".disputes")]
check(dp and "set-open.py" in dp[0]["run"], "a dispute unit is handed out with its set-open.py command")
drv("start", dp[0]["id"])
subprocess.run(dp[0]["run"], shell=True, check=True, capture_output=True)
rec = json.loads((W / dp[0]["id"] / "out.jsonl").read_text(encoding="utf-8").splitlines()[0])
check(rec["open"] == [{"question": "Is the stub a separate form?", "kind": "dispute", "unit": rr[0]["id"]}],
      "set-open appends the dispute as an open entry")
drv("done", dp[0]["id"])
check(any(f["output"] == "research/alloc.settle-2" for f in state()["finished"]), "the dispute unit ends the output")

# --- a dispute unit may only add open entries
drv("add", "--kind", "produce", "--step", "fix", "--area", "x", "--unit", "p")
nxt()
drv("start", "fix/p")
write("fix/p", [{"id": "T-X-001", "scenario": "x"}])
drv("done", "fix/p")
for u in nxt():
    run_through(u["id"])
for u in nxt():
    drv("start", u["id"])
    write(u["id"], [{"id": "T-X-001", "scenario": "x2"}])
    drv("done", u["id"])
rr = [u for u in nxt() if u["kind"] == "re-review"][0]
drv("start", rr["id"])
(W / "d2.tsv").write_text("T-X-001\tq\n", encoding="utf-8")
drv("done", rr["id"], "--disputes-file", str(W / "d2.tsv"))
dp = [u for u in nxt() if u["id"].endswith(".disputes")][0]
drv("start", dp["id"])
write(dp["id"], [{"id": "T-X-001", "scenario": "changed", "open": [{"question": "q", "kind": "dispute", "unit": "u"}]}])
check("outside the fix list" in drv("done", dp["id"], ok=False).stderr, "a dispute unit that changes more than `open` fails")

# --- gate failure stops the pipeline; retry-gate after the fix
write("research/dir", [{"id": "T-DIR-001", "scenario": "BAD"}])
drv("done", "research/dir")
nxt()
check(units()["research/dir.gate-produce"]["status"] == "failed", "a failing gate fails the gate unit")
check(not any(u.startswith("research/dir.review") for u in units()), "no review after a failed gate")
check("failed again" in drv("retry-gate", "research/dir", ok=False).stderr, "retry-gate on an unfixed output fails again")
write("research/dir", [{"id": "T-DIR-001", "scenario": "fixed"}])
drv("retry-gate", "research/dir")
check("research/dir.review-1" in units(), "retry-gate after the fix passes and the pipeline goes on, without a new unit")

# --- budget: research has 7 units; started so far: alloc, dir, 2 reviews, 2 settles, 1 re-review
drv("add", "--kind", "produce", "--step", "research", "--area", "inode", "--unit", "inode")
check(not any(u["id"] == "research/inode" for u in nxt()), "next hands out nothing past the step budget")
check("STOPPED at budget" in drv("status").stdout and "research/inode" in drv("status").stdout,
      "status reports the step stopped and what is left")
drv("budget", "--step", "research", "--units", "40")
check(any(u["id"] == "research/inode" for u in nxt()), "raising the budget releases the unit")

# --- xref unit needs resolved.tsv; merge-ready
xid = x[0]["id"]
drv("start", xid)
check("resolved.tsv" in drv("done", xid, ok=False).stderr, "an xref unit is not done without its resolved.tsv line")
(W / xid / "resolved.tsv").write_text("ref:dir/htree leaf block\tT-DIR-001\n", encoding="utf-8")
drv("done", xid)
drv("fail", "research/inode", "--reason", "simulated")
check(drv("merge-ready").returncode == 0, "merge-ready once no xref unit is open")

# --- fix unit: record list only, scope checked
fl = W / "fix.txt"
before.write_text(json.dumps({"id": "A", "v": 1}) + "\n" + json.dumps({"id": "B", "v": 1}) + "\n", encoding="utf-8")
check("explicit list" in drv("add", "--kind", "fix", "--step", "fix", "--area", "a", "--unit", "fix-x", ok=False).stderr,
      "a fix unit without a record list is refused")
fl.write_text("A\tsince\n", encoding="utf-8")
drv("add", "--kind", "fix", "--step", "fix", "--area", "a", "--unit", "fix-0", "--fix-list", str(fl), "--before", str(before))
nxt()
drv("start", "fix/fix-0")
write("fix/fix-0", [{"id": "A", "v": 2}, {"id": "B", "v": 1}])
check("one record ID per line" in drv("done", "fix/fix-0", ok=False).stderr, "a claim-path fix list is refused (record IDs only)")
fl.write_text("A\n", encoding="utf-8")
drv("add", "--kind", "fix", "--step", "fix", "--area", "a", "--unit", "fix-1", "--fix-list", str(fl), "--before", str(before))
nxt()
drv("start", "fix/fix-1")
write("fix/fix-1", [{"id": "A", "v": 2}, {"id": "B", "v": 9}])
check("outside the fix list" in drv("done", "fix/fix-1", ok=False).stderr, "a change outside the fix list fails the fix unit")
drv("add", "--kind", "fix", "--step", "fix", "--area", "a", "--unit", "fix-2", "--fix-list", str(fl), "--before", str(before))
nxt()
proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"])
drv("start", "fix/fix-2", "--pid", str(proc.pid))
write("fix/fix-2", [{"id": "A", "v": 2}, {"id": "B", "v": 1}])
p = drv("done", "fix/fix-2")
time.sleep(1)
check("reaped" in p.stderr and proc.poll() is not None, "done kills the unit's recorded leftover process")
rr = [u for u in nxt() if u["id"] == "fix/fix-2.re-review"]
check(rr and Path(rr[0]["changed"]).read_text() == "A\n", "an in-scope fix goes to its gate and one re-review of A")

# --- script units: no gate, no review
drv("add", "--kind", "script", "--step", "anchors", "--area", "x", "--unit", "extract")
check(any(u["id"] == "anchors/extract" for u in nxt()), "a script unit is handed out")
run_through("anchors/extract")
check(not any(k.startswith("anchors/extract.") for k in units()), "a script unit gets no gate and no review")

# --- concurrency from unit wall time measured by the driver
st = state()
now = time.time()
for i in range(10):
    uid = f"late/u{i}"
    st["units"][uid] = dict(id=uid, kind="produce", step="late", area="x", unit=f"u{i}", status="done", deps=[], created=now,
                            started=now - 1000 + i * 10, ended=now - 1000 + i * 10 + (10 if i < 5 else 60), root=uid,
                            root_unit=f"u{i}")
(W / "driver" / "state.json").write_text(json.dumps(st), encoding="utf-8")
check("SUGGEST concurrency" in drv("status").stdout, "status suggests a lower concurrency when units take longer")

log = (W / "driver/log.jsonl").read_text(encoding="utf-8").splitlines()
check(len(log) > 20 and all(json.loads(l)["event"] for l in log), "every step is in the append-only log")
shutil.rmtree(W, ignore_errors=True)
print("ALL PASSED")
