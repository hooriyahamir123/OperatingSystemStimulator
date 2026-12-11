"""Module 1 - CPU Scheduling (simulation only).

Algorithms: FCFS, SJF (non-preemptive), Priority (non-preemptive), Round Robin.
Everything here is a pure-Python simulation: it never touches the real Linux scheduler.

Conventions (shown to the user in the dashboard):
  * integer time units; CPU idle time is shown as "Idle"
  * ties are broken by earlier arrival, then by input order
  * Priority: a smaller number means a higher priority
  * Round Robin: a process that arrives exactly when a quantum expires is queued
    before the pre-empted process
"""
from collections import deque

ALGORITHMS = ["FCFS", "SJF", "Priority", "Round Robin"]
MAX_PROCESSES = 10
IDLE = "Idle"


# ----------------------------------------------------------------- input validation
def parse_process_text(text, need_priority=False):
    """Parse 'PID arrival burst [priority]' lines. Returns (processes, errors)."""
    errors, procs, seen = [], [], set()
    lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
    if not lines:
        return [], ["Please enter at least one process (one per line: ID  Arrival  Burst  Priority)."]
    if len(lines) > MAX_PROCESSES:
        errors.append(f"A maximum of {MAX_PROCESSES} processes is supported (you entered {len(lines)}).")
    for n, line in enumerate(lines[:MAX_PROCESSES], start=1):
        parts = line.replace(",", " ").split()
        label = f"Line {n}"
        if len(parts) < 3:
            errors.append(f"{label}: expected 'ID Arrival Burst' (and Priority if required), got '{line}'.")
            continue
        pid = parts[0]
        if pid in seen:
            errors.append(f"{label}: process ID '{pid}' is used more than once.")
            continue
        try:
            at, bt = int(parts[1]), int(parts[2])
        except ValueError:
            errors.append(f"{label} ({pid}): arrival and burst time must be whole numbers.")
            continue
        pr = None
        if len(parts) >= 4:
            try:
                pr = int(parts[3])
            except ValueError:
                errors.append(f"{label} ({pid}): priority must be a whole number.")
                continue
        elif need_priority:
            errors.append(f"{label} ({pid}): a priority value is required for Priority scheduling.")
            continue
        if at < 0:
            errors.append(f"{label} ({pid}): arrival time cannot be negative.")
            continue
        if bt < 1:
            errors.append(f"{label} ({pid}): burst time must be at least 1.")
            continue
        if pr is not None and pr < 0:
            errors.append(f"{label} ({pid}): priority cannot be negative.")
            continue
        seen.add(pid)
        procs.append({"pid": pid, "at": at, "bt": bt, "pr": pr})
    return (procs if not errors else []), errors


def validate_quantum(q):
    if isinstance(q, bool) or not isinstance(q, int) or q < 1:
        return ["Time quantum must be a whole number of at least 1."]
    return []


# ----------------------------------------------------------------- scheduling core
def _merge(gantt):
    out = []
    for label, s, e in gantt:
        if out and out[-1][0] == label and out[-1][2] == s:
            out[-1] = (label, out[-1][1], e)
        else:
            out.append((label, s, e))
    return out


def _nonpreemptive(procs, key):
    remaining = list(enumerate(procs))
    t, gantt, ct = 0, [], {}
    while remaining:
        ready = [(i, p) for i, p in remaining if p["at"] <= t]
        if not ready:
            nxt = min(p["at"] for _, p in remaining)
            gantt.append((IDLE, t, nxt))
            t = nxt
            continue
        i, p = min(ready, key=lambda ip: (key(ip[1]), ip[1]["at"], ip[0]))
        remaining.remove((i, p))
        gantt.append((p["pid"], t, t + p["bt"]))
        t += p["bt"]
        ct[p["pid"]] = t
    return gantt, ct


def _round_robin(procs, quantum):
    order = sorted(enumerate(procs), key=lambda ip: (ip[1]["at"], ip[0]))
    rem = {p["pid"]: p["bt"] for p in procs}
    queue, gantt, ct = deque(), [], {}
    i, t = 0, 0
    while i < len(order) or queue:
        if not queue:
            if t < order[i][1]["at"]:
                gantt.append((IDLE, t, order[i][1]["at"]))
                t = order[i][1]["at"]
        while i < len(order) and order[i][1]["at"] <= t:
            queue.append(order[i][1]["pid"]); i += 1
        pid = queue.popleft()
        run = min(quantum, rem[pid])
        gantt.append((pid, t, t + run))
        t += run
        rem[pid] -= run
        while i < len(order) and order[i][1]["at"] <= t:
            queue.append(order[i][1]["pid"]); i += 1
        if rem[pid] > 0:
            queue.append(pid)
        else:
            ct[pid] = t
    return gantt, ct


def simulate(algorithm, procs, quantum=None):
    """Run one algorithm. Returns a result dictionary (see keys below)."""
    if not procs:
        raise ValueError("No processes to schedule.")
    if algorithm == "FCFS":
        gantt, ct = _nonpreemptive(procs, lambda p: 0)
    elif algorithm == "SJF":
        gantt, ct = _nonpreemptive(procs, lambda p: p["bt"])
    elif algorithm == "Priority":
        if any(p["pr"] is None for p in procs):
            raise ValueError("Priority scheduling needs a priority for every process.")
        gantt, ct = _nonpreemptive(procs, lambda p: p["pr"])
    elif algorithm == "Round Robin":
        errs = validate_quantum(quantum)
        if errs:
            raise ValueError(errs[0])
        gantt, ct = _round_robin(procs, quantum)
    else:
        raise ValueError(f"Unknown algorithm: {algorithm}")
    gantt = _merge(gantt)
    rows = []
    for p in procs:
        c = ct[p["pid"]]
        tat = c - p["at"]
        rows.append({"pid": p["pid"], "at": p["at"], "bt": p["bt"], "pr": p["pr"],
                     "ct": c, "tat": tat, "wt": tat - p["bt"]})
    n = len(rows)
    total = gantt[-1][2]
    busy = sum(e - s for l, s, e in gantt if l != IDLE)
    return {"algorithm": algorithm, "quantum": quantum if algorithm == "Round Robin" else None,
            "gantt": gantt, "rows": rows,
            "avg_wt": sum(r["wt"] for r in rows) / n,
            "avg_tat": sum(r["tat"] for r in rows) / n,
            "total_time": total, "cpu_util": busy / total * 100 if total else 0.0}


def compare_all(procs, quantum=2):
    """Run every algorithm on the same data (Priority only if priorities exist)."""
    out = {}
    for a in ALGORITHMS:
        if a == "Priority" and any(p["pr"] is None for p in procs):
            continue
        out[a] = simulate(a, procs, quantum)
    return out


# ----------------------------------------------------------------- simulated process states
STATES = ["Not arrived", "Ready", "Running", "Terminated"]


def states_at(result, t):
    """Simulated process state of each process at time t (Waiting/blocked is not
    modelled because the inputs contain no I/O bursts)."""
    running = next((l for l, s, e in result["gantt"] if s <= t < e and l != IDLE), None)
    out = {}
    for r in result["rows"]:
        if t >= r["ct"]:
            out[r["pid"]] = "Terminated"
        elif r["pid"] == running:
            out[r["pid"]] = "Running"
        elif t >= r["at"]:
            out[r["pid"]] = "Ready"
        else:
            out[r["pid"]] = "Not arrived"
    return out
