#!/usr/bin/env python3
"""Queue driver for a corpus run (SI-068, SI-069, SI-082, SI-044, SI-056). The orchestrator calls it; it never calls a model.

Usage (from the repository root; every command takes --work <dir>, default .corpus-work/<fs>, and --fs <fs>):
    driver.py init     --fs F [--plan plan.json] [--concurrency 15]
    driver.py add      --kind produce|fix|xref --step S --area A --unit U [--brief B] [--model M] [--fix-list L --before X]
    driver.py next     [--max N]                 ready units up to the concurrency, one JSON object per line; runs gate units itself
    driver.py start    ID [--pid P ...]          lock the unit folder (a second writer is refused), record the PIDs it starts
    driver.py done     ID [--changed FILE] [--disputes N] [--after FILE]
    driver.py fail     ID --reason TEXT
    driver.py question ID TEXT                   raise a question for the user now (questions.md + log)
    driver.py status                             one table per step: counts, budget use, open xrefs, latency, what is left
    driver.py merge-ready [--step S]             exit 1 while a unit of the step or any xref unit is open
    driver.py reap     [--kill]                  leftover processes units started (PIDs recorded at start), killed with --kill
    driver.py budget   --step S [--units N] [--hours H]

Files, all under --work: driver/state.json (the queue; rewritten atomically under driver/driver.lock), driver/log.jsonl (append-only,
one event per line), questions.md (questions, appended when raised), <step>/<unit>/LOCK (the folder's one writer), <step>/<unit>/pids
(PIDs a unit started), <step>/<unit>/timings.tsv (workers append `epoch<TAB>seconds<TAB>tool` per tool call).

Pipeline per output (fixed passes, SI-082): produce -> gate -> review -> settle -> gate -> re-review (changed claims only, once) ->
end. Disputes left after the re-review are recorded as incomplete and raised as a question; there is never a second re-review. A
fix unit (SI-056) carries an explicit list (--fix-list, check-fix-scope.py format) and the records before the fix (--before); its
`done` runs check-fix-scope.py on --after (default <unit>/out.jsonl) and fails the unit on any change outside the list; then gate ->
re-review of the changed claims -> end. Settle is per area and ready as soon as that output's reviews are back (pipelining, SI-069).
Gate units run the plan's gate commands (plan "gates": list of command strings with {out}, {unit}, {fs}, {work}); a gate that fails
fails the unit and the pipeline stops there for the orchestrator to decide.
Cross-area references (SI-044): every `ref:<area>/<description>` in a finished unit's out.jsonl becomes an xref unit of the owning
area; merge-ready refuses while any xref unit is open.
Budgets (SI-082): plan "steps": {step: {"units": N, "hours": H}}; `next` hands out no unit of a step whose started units or summed
hours (model units; gate units are scripts and do not count) reached its budget, and `status` reports the step as stopped with what is left.
Latency (SI-069): from timings.tsv of running units; when the median of the last 10 minutes is above 1.5x the baseline (median of
the first 30 samples of the run), status suggests a lower concurrency (concurrency x baseline / median).
Exit codes: 0 ok, 1 refused (lock held, gate or scope failure, not merge-ready), 2 bad input. Python 3.9+, stdlib only.
"""
import argparse
import json
import os
import re
import shlex
import signal
import statistics
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
OPEN = ("queued", "ready", "running")
REF = re.compile(r"ref:([A-Za-z0-9_-]+)/([^\"\\,;\]]+)")


class Refused(Exception):
    pass


class Driver:
    def __init__(self, work):
        self.work = Path(work)
        self.dir = self.work / "driver"
        self.state_file = self.dir / "state.json"

    # ---- state, log, lock
    def __enter__(self):
        self.dir.mkdir(parents=True, exist_ok=True)
        lock = self.dir / "driver.lock"
        for _ in range(200):
            try:
                fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, str(os.getpid()).encode())
                os.close(fd)
                break
            except FileExistsError:
                if time.time() - lock.stat().st_mtime > 120:
                    lock.unlink(missing_ok=True)       # a driver that died holding it
                time.sleep(0.1)
        else:
            raise Refused("driver.lock is held by another driver call")
        self.s = json.loads(self.state_file.read_text(encoding="utf-8")) if self.state_file.is_file() else None
        return self

    def __exit__(self, *exc):
        if self.s is not None and (exc[0] is None or exc[0] is Refused):
            tmp = self.state_file.with_suffix(".new")
            tmp.write_text(json.dumps(self.s, indent=1, sort_keys=True), encoding="utf-8")
            for i in range(50):
                try:
                    os.replace(tmp, self.state_file)
                    break
                except PermissionError:
                    time.sleep(0.1)
        (self.dir / "driver.lock").unlink(missing_ok=True)

    def log(self, event, **kw):
        kw.update(t=round(time.time(), 1), event=event)
        with open(self.dir / "log.jsonl", "a", encoding="utf-8") as fh:
            fh.write(json.dumps(kw, sort_keys=True) + "\n")

    def need(self):
        if self.s is None:
            raise Refused("no queue: run `driver.py init` first")
        return self.s

    # ---- units
    def folder(self, u):
        return self.work / u["step"] / u["unit"]

    def new(self, kind, step, area, unit, parent=None, **extra):
        s = self.need()
        uid = f"{step}/{unit}"
        if uid in s["units"]:
            raise Refused(f"unit {uid} exists")
        u = dict(id=uid, kind=kind, step=step, area=area, unit=unit, status="queued", parent=parent, deps=[],
                 created=time.time(), started=None, ended=None, model=extra.pop("model", None), **extra)
        s["units"][uid] = u
        self.folder(u).mkdir(parents=True, exist_ok=True)
        self.log("add", id=uid, kind=kind, area=area, parent=parent)
        return u

    def budget_left(self, step):
        b = self.s["plan"].get("steps", {}).get(step, {})
        us = [u for u in self.s["units"].values() if u["step"] == step and u["kind"] != "gate"]   # gates are scripts
        started = sum(1 for u in us if u["started"])
        hours = sum(((u["ended"] or time.time()) - u["started"]) / 3600 for u in us if u["started"])
        over = (b.get("units") is not None and started >= b["units"]) or (b.get("hours") is not None and hours >= b["hours"])
        return not over, started, hours, b

    def ready(self, u):
        units = self.s["units"]
        return u["status"] == "queued" and all(units[d]["status"] == "done" for d in u["deps"])

    # ---- pipeline
    def advance(self, u, changed=None, disputes=0):
        """queue what follows u in its output's fixed pipeline"""
        k, root = u["kind"], u.get("root") or u["id"]
        base = dict(root=root, model=None)
        name = u["unit"]
        if k in ("produce", "fix"):
            self.add_gate(u, "gate1" if k == "produce" else "gate2", then="review" if k == "produce" else "re-review",
                          changed=changed)
        elif k == "gate":
            nxt = u["then"]
            if nxt == "review":
                n = max(1, int(self.s["plan"].get("review_batches", 1)))
                for i in range(1, n + 1):
                    r = self.new("review", u["step"], u["area"], f"{u['root_unit']}.review-{i}", parent=u["id"],
                                 root=root, root_unit=u["root_unit"], batch=i, of=n)
                    r["deps"] = [u["id"]]
            elif nxt == "settle-wait":
                pass
            elif nxt == "re-review":
                if u.get("changed") and Path(u["changed"]).is_file() and Path(u["changed"]).stat().st_size == 0:
                    self.finish_output(u, "no changed claims to re-review")
                    return
                r = self.new("re-review", u["step"], u["area"], f"{u['root_unit']}.re-review", parent=u["id"], root=root,
                             root_unit=u["root_unit"], changed=u.get("changed"))
                r["deps"] = [u["id"]]
        elif k == "review":
            sibs = [x for x in self.s["units"].values() if x["kind"] == "review" and x.get("root") == root]
            if all(x["status"] == "done" for x in sibs):
                st = self.new("settle", u["step"], u["area"], f"{u['root_unit']}.settle", parent=u["id"], root=root,
                              root_unit=u["root_unit"], reviews=[x["id"] for x in sibs])
                st["deps"] = [x["id"] for x in sibs]
        elif k == "settle":
            self.add_gate(u, "gate2", then="re-review", changed=changed)
        elif k == "re-review":
            if disputes:
                self.s["incomplete"].append(dict(output=root, unit=u["id"], disputes=disputes))
                self.question(u["id"], f"{disputes} claim(s) of {root} are still disputed after the one re-review; they are "
                                       f"marked incomplete with the dispute (see {self.folder(u)}). Decide or leave incomplete.")
            self.finish_output(u, f"{disputes} dispute(s) left")
        elif k == "xref":
            pass

    def add_gate(self, u, label, then, changed=None):
        root_unit = u.get("root_unit") or u["unit"]
        g = self.new("gate", u["step"], u["area"], f"{root_unit}.{label}", parent=u["id"], root=u.get("root") or u["id"],
                     root_unit=root_unit, then=then, out=str(self.folder(u) / "out.jsonl"), changed=changed)
        g["deps"] = [u["id"]]

    def finish_output(self, u, why):
        self.s["finished"].append(dict(output=u.get("root") or u["id"], why=why, t=time.time()))
        self.log("output-finished", id=u.get("root") or u["id"], why=why)

    def run_gate(self, g):
        cmds = self.s["plan"].get("gates", [])
        g["status"], g["started"] = "running", time.time()
        res = []
        for c in cmds:
            cmd = c.format(out=g["out"], unit=str(self.folder(g)), fs=self.s["fs"], work=str(self.work))
            t0 = time.time()
            p = subprocess.run(cmd if os.name == "nt" else shlex.split(cmd), capture_output=True, text=True,
                               encoding="utf-8", errors="replace")
            res.append(dict(cmd=cmd, rc=p.returncode, s=round(time.time() - t0, 1)))
            (self.folder(g) / "gates.log").open("a", encoding="utf-8").write(
                f"$ {cmd}\nexit {p.returncode}\n{p.stdout[-4000:]}{p.stderr[-4000:]}\n")
        g["ended"], g["gates"] = time.time(), res
        if any(r["rc"] for r in res):
            g["status"] = "failed"
            self.log("gate-failed", id=g["id"], results=res)
            return False
        g["status"] = "done"
        self.log("gate-passed", id=g["id"], results=res)
        self.advance(g)
        return True

    def xrefs(self, u):
        out = self.folder(u) / "out.jsonl"
        if not out.is_file():
            return
        have = {(x["area"], x["ref"]) for x in self.s["units"].values() if x["kind"] == "xref"}
        for m in REF.finditer(out.read_text(encoding="utf-8", errors="replace")):
            area, desc = m.group(1), m.group(2).strip()
            if (area, desc) in have:
                continue
            have.add((area, desc))
            n = sum(1 for x in self.s["units"].values() if x["kind"] == "xref" and x["area"] == area) + 1
            self.new("xref", "xref", area, f"{area}-{n:03d}", parent=u["id"], ref=desc, from_unit=u["id"])

    def question(self, uid, text):
        q = dict(id=len(self.s["questions"]) + 1, unit=uid, text=text, t=time.time())
        self.s["questions"].append(q)
        with open(self.work / "questions.md", "a", encoding="utf-8") as fh:
            fh.write(f"- Q{q['id']} ({time.strftime('%Y-%m-%d %H:%M')}, {uid}): {text}\n")
        self.log("question", **q)

    # ---- latency
    def latency(self):
        samples, recent, now = [], [], time.time()
        for u in self.s["units"].values():
            f = self.folder(u) / "timings.tsv"
            if not f.is_file():
                continue
            for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
                p = line.split("\t")
                try:
                    t, d = float(p[0]), float(p[1])
                except (ValueError, IndexError):
                    continue
                samples.append((t, d))
                if u["status"] == "running" and now - t < 600:
                    recent.append(d)
        samples.sort()
        base = self.s.get("latency_baseline")
        if base is None and len(samples) >= 30:
            base = self.s["latency_baseline"] = statistics.median(d for _, d in samples[:30])
        med = statistics.median(recent) if len(recent) >= 5 else None
        conc = self.s["concurrency"]
        suggest = conc
        if base and med and med > 1.5 * base:
            suggest = max(1, int(conc * base / med))
        return base, med, len(recent), suggest


# ------------------------------------------------------------------------------------------------------------------ commands
def pid_alive(pid):
    if os.name == "nt":
        p = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True)
        return str(pid) in p.stdout
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def cmd_init(d, a):
    if d.s is not None and not a.force:
        raise Refused(f"{d.state_file} exists (use --force to start a new queue)")
    plan = json.loads(Path(a.plan).read_text(encoding="utf-8")) if a.plan else {}
    d.s = dict(fs=a.fs, concurrency=a.concurrency or plan.get("concurrency", 15), plan=plan, units={}, questions=[],
               incomplete=[], finished=[], latency_baseline=None, created=time.time())
    d.log("init", fs=a.fs, plan=plan)
    print(f"queue initialised in {d.dir}")


def cmd_add(d, a):
    d.need()
    extra = {}
    if a.kind == "fix":
        if not (a.fix_list and a.before):
            raise Refused("a fix unit needs --fix-list and --before (SI-056: an explicit list of records or claims)")
        extra.update(fix_list=str(Path(a.fix_list).resolve()), before=str(Path(a.before).resolve()))
    if a.kind == "xref":
        extra.update(ref=a.ref or a.unit)
    u = d.new(a.kind, a.step, a.area, a.unit, brief=a.brief, model=a.model, root=None, root_unit=a.unit, **extra)
    for dep in a.after or []:
        if dep not in d.s["units"]:
            raise Refused(f"--after {dep}: no such unit")
        u["deps"].append(dep)
    print(u["id"])


def cmd_next(d, a):
    s = d.need()
    running = sum(1 for u in s["units"].values() if u["status"] in ("running", "ready") and u["kind"] != "gate")
    slots = max(0, min(a.max or s["concurrency"], s["concurrency"] - running))
    handed = 0
    progress = True
    while progress:                    # gate units are scripts: run them here, which may make more units ready
        progress = False
        for u in sorted(s["units"].values(), key=lambda x: x["created"]):
            if u["kind"] == "gate" and d.ready(u):
                d.run_gate(u)
                progress = True
    for u in sorted(s["units"].values(), key=lambda x: (x["kind"] not in ("settle", "re-review"), x["created"])):
        if handed >= slots:
            break
        if u["kind"] == "gate" or not d.ready(u):
            continue
        ok, *_ = d.budget_left(u["step"])
        if not ok:
            continue
        u["status"] = "ready"
        handed += 1
        print(json.dumps(dict(id=u["id"], kind=u["kind"], area=u["area"], folder=str(d.folder(u)), model=u.get("model"),
                              brief=u.get("brief"), changed=u.get("changed"), fix_list=u.get("fix_list"), ref=u.get("ref"),
                              reviews=u.get("reviews"), batch=u.get("batch"))))
        d.log("handed-out", id=u["id"])


def cmd_start(d, a):
    u = d.need()["units"].get(a.id)
    if u is None:
        raise Refused(f"no unit {a.id}")
    lock = d.folder(u) / "LOCK"
    try:                               # the folder lock is the one-writer rule, checked first
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise Refused(f"{lock} exists: the folder has a writer ({lock.read_text(encoding='utf-8', errors='replace').strip()})")
    os.write(fd, json.dumps(dict(unit=a.id, t=time.time(), pid=os.getppid())).encode())
    os.close(fd)
    why = None
    if u["status"] not in ("queued", "ready"):
        why = f"{a.id} is {u['status']}, not ready to start"
    elif u["status"] != "ready" and not d.ready(u):
        why = f"{a.id} waits on {[x for x in u['deps'] if d.s['units'][x]['status'] != 'done']}"
    elif not d.budget_left(u["step"])[0]:
        why = f"step {u['step']} is at its budget"
    if why:
        lock.unlink(missing_ok=True)
        raise Refused(why)
    u["status"], u["started"] = "running", time.time()
    if a.pid:
        with open(d.folder(u) / "pids", "a", encoding="utf-8") as fh:
            fh.write("".join(f"{p}\n" for p in a.pid))
    d.log("start", id=a.id, pids=a.pid or [])
    print(f"{a.id} started; folder {d.folder(u)}")


def end_unit(d, u, status):
    u["status"], u["ended"] = status, time.time()
    (d.folder(u) / "LOCK").unlink(missing_ok=True)


def cmd_done(d, a):
    u = d.need()["units"].get(a.id)
    if not u or u["status"] != "running":
        raise Refused(f"{a.id} is not running")
    changed = a.changed
    if u["kind"] == "fix":
        after = a.after or str(d.folder(u) / "out.jsonl")
        changed = str(d.folder(u) / "changed.tsv")
        p = subprocess.run([sys.executable, str(HERE / "check-fix-scope.py"), "--fix-list", u["fix_list"], "--before",
                            u["before"], "--after", after, "--changed-out", changed], capture_output=True, text=True)
        (d.folder(u) / "fix-scope.log").write_text(p.stdout + p.stderr, encoding="utf-8")
        if p.returncode:
            end_unit(d, u, "failed")
            u["reason"] = "changes outside the fix list (check-fix-scope.py)"
            d.log("fail", id=a.id, reason=u["reason"])
            raise Refused(f"{a.id}: changes outside the fix list:\n{p.stdout.strip()[:2000]}")
    end_unit(d, u, "done")
    u["disputes"] = a.disputes
    d.log("done", id=a.id, changed=changed, disputes=a.disputes)
    if u["kind"] in ("produce", "settle", "fix"):
        d.xrefs(u)
    d.advance(u, changed=changed, disputes=a.disputes)
    print(f"{a.id} done")


def cmd_fail(d, a):
    u = d.need()["units"].get(a.id)
    if not u or u["status"] not in OPEN:
        raise Refused(f"{a.id} is not open")
    end_unit(d, u, "failed")
    u["reason"] = a.reason
    d.log("fail", id=a.id, reason=a.reason)
    print(f"{a.id} failed: {a.reason}")


def cmd_question(d, a):
    d.need()
    d.question(a.id, a.text)
    print(f"Q{len(d.s['questions'])} raised in {d.work / 'questions.md'}")


def cmd_status(d, a):
    s = d.need()
    steps = sorted({u["step"] for u in s["units"].values()})
    print(f"concurrency {s['concurrency']}; questions {len(s['questions'])}; outputs finished {len(s['finished'])}; "
          f"incomplete {len(s['incomplete'])}")
    print("step\tqueued\tready\trunning\tdone\tfailed\tunits/budget\thours/budget\tstate")
    for st in steps:
        us = [u for u in s["units"].values() if u["step"] == st]
        c = {k: sum(1 for u in us if u["status"] == k) for k in ("queued", "ready", "running", "done", "failed")}
        ok, started, hours, b = d.budget_left(st)
        state = "open" if ok else "STOPPED at budget"
        print(f"{st}\t{c['queued']}\t{c['ready']}\t{c['running']}\t{c['done']}\t{c['failed']}\t{started}/{b.get('units', '-')}\t"
              f"{hours:.2f}/{b.get('hours', '-')}\t{state}")
        if not ok:
            left = [u["id"] for u in us if u["status"] in ("queued", "ready")]
            print(f"  left in {st} ({len(left)}): {', '.join(left[:20])}{' ...' if len(left) > 20 else ''}")
    xo = [u["id"] for u in s["units"].values() if u["kind"] == "xref" and u["status"] in OPEN]
    print(f"open xref units: {len(xo)}" + (f" ({', '.join(xo[:10])})" if xo else ""))
    for u in s["units"].values():
        if u["status"] == "failed":
            print(f"failed: {u['id']}: {u.get('reason') or 'gate failed, see gates.log'}")
    base, med, n, suggest = d.latency()
    if base:
        line = f"tool latency: baseline {base:.1f}s, last 10 min median {med if med is None else round(med, 1)}s over {n} calls"
        if suggest < s["concurrency"]:
            line += f"; SUGGEST concurrency {suggest} (latency is up)"
        print(line)


def cmd_merge_ready(d, a):
    s = d.need()
    blockers = [u["id"] for u in s["units"].values() if u["kind"] == "xref" and u["status"] in OPEN]
    if a.step:
        blockers += [u["id"] for u in s["units"].values() if u["step"] == a.step and u["status"] in OPEN]
    if blockers:
        raise Refused(f"not merge-ready: {len(blockers)} open unit(s): {', '.join(sorted(set(blockers))[:20])}")
    print("merge-ready")


def cmd_reap(d, a):
    s = d.need()
    found = []
    for u in s["units"].values():
        f = d.folder(u) / "pids"
        if not f.is_file():
            continue
        for line in f.read_text(encoding="utf-8").split():
            if line.isdigit() and pid_alive(int(line)):
                found.append((u["id"], u["status"], int(line)))
    for uid, st, pid in found:
        keep = st == "running" and not a.all
        print(f"{'running' if keep else 'LEFTOVER'}\t{uid}\t{st}\tpid {pid}")
        if a.kill and not keep:
            if os.name == "nt":
                subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
            else:
                os.kill(pid, signal.SIGTERM)
            d.log("reap", id=uid, pid=pid)
    print(f"{sum(1 for x in found if x[1] != 'running' or a.all)} leftover process(es)", file=sys.stderr)


def cmd_budget(d, a):
    s = d.need()
    b = s["plan"].setdefault("steps", {}).setdefault(a.step, {})
    if a.units is not None:
        b["units"] = a.units
    if a.hours is not None:
        b["hours"] = a.hours
    d.log("budget", step=a.step, budget=b)
    print(f"{a.step}: {b}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fs", default=os.environ.get("CORPUS_FS"))
    ap.add_argument("--work")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init")
    p.add_argument("--plan")
    p.add_argument("--concurrency", type=int)
    p.add_argument("--force", action="store_true")
    p = sub.add_parser("add")
    p.add_argument("--kind", required=True, choices=["produce", "fix", "xref"])
    p.add_argument("--step", required=True)
    p.add_argument("--area", required=True)
    p.add_argument("--unit", required=True)
    for o in ("--brief", "--model", "--fix-list", "--before", "--ref"):
        p.add_argument(o)
    p.add_argument("--after", nargs="*")
    p = sub.add_parser("next")
    p.add_argument("--max", type=int)
    p = sub.add_parser("start")
    p.add_argument("id")
    p.add_argument("--pid", nargs="*", type=int)
    p = sub.add_parser("done")
    p.add_argument("id")
    p.add_argument("--changed")
    p.add_argument("--after")
    p.add_argument("--disputes", type=int, default=0)
    p = sub.add_parser("fail")
    p.add_argument("id")
    p.add_argument("--reason", required=True)
    p = sub.add_parser("question")
    p.add_argument("id")
    p.add_argument("text")
    sub.add_parser("status")
    p = sub.add_parser("merge-ready")
    p.add_argument("--step")
    p = sub.add_parser("reap")
    p.add_argument("--kill", action="store_true")
    p.add_argument("--all", action="store_true", help="count running units' processes too")
    p = sub.add_parser("budget")
    p.add_argument("--step", required=True)
    p.add_argument("--units", type=int)
    p.add_argument("--hours", type=float)
    a = ap.parse_args(argv)
    if not a.work and not a.fs:
        print("error: --fs or --work is required", file=sys.stderr)
        return 2
    work = a.work or f".corpus-work/{a.fs}"
    try:
        with Driver(work) as d:
            globals()["cmd_" + a.cmd.replace("-", "_")](d, a)
    except Refused as e:
        print(f"refused: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
