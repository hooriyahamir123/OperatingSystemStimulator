"""Game layer for OSLab: missions, challenge scenarios, scoring, XP, levels, achievements.

The game NEVER adds algorithms. Every challenge is solved by choosing among, or checking
against, the five modules' existing algorithms. Scenario generation is seeded, so the same
(module, difficulty, seed) always gives the same scenario.
"""
import random

import cpu_scheduling as cpu
import deadlock as dl
import disk_scheduling as disk
import memory_management as mem
import process_monitoring as mon

DIFFICULTIES = ["Easy", "Medium", "Hard"]
MULTIPLIER = {"Easy": 1.0, "Medium": 1.5, "Hard": 2.0}
XP_PER_LEVEL = 120
RANKS = ["Rookie", "Operator", "Engineer", "Architect", "Kernel Master", "Legend"]

MODULES = {
    "cpu": {"title": "CPU Scheduling", "mission": "Mission 1", "codename": "Scheduler Rush"},
    "mem": {"title": "Memory Management", "mission": "Mission 2", "codename": "Page Fault Hunt"},
    "dead": {"title": "Deadlock Avoidance", "mission": "Mission 3", "codename": "Safe Cracker"},
    "disk": {"title": "Disk Scheduling", "mission": "Mission 4", "codename": "Head Hunter"},
    "mon": {"title": "Linux Monitoring", "mission": "Mission 5", "codename": "System Scout"},
}


def rng_for(module, difficulty, seed):
    return random.Random(f"oslab|{module}|{difficulty}|{seed}")


def scenario_id(module, difficulty, seed):
    return f"{module}|{difficulty}|{seed}"


def stars_from_ratio(achieved_best, ratio, t2, t1):
    if achieved_best:
        return 3
    return 2 if ratio >= t2 else 1 if ratio >= t1 else 0


# =============================================================== CPU challenge
def cpu_scenario(difficulty, seed):
    r = rng_for("cpu", difficulty, seed)
    n = {"Easy": 4, "Medium": 5, "Hard": 6}[difficulty]
    at_max = {"Easy": 4, "Medium": 6, "Hard": 9}[difficulty]
    bt_max = {"Easy": 8, "Medium": 10, "Hard": 12}[difficulty]
    prios = list(range(1, n + 1))
    r.shuffle(prios)
    procs = [{"pid": f"P{i + 1}", "at": r.randint(0, at_max), "bt": r.randint(1, bt_max), "pr": prios[i]} for i in range(n)]
    procs[r.randrange(n)]["at"] = 0 if difficulty != "Hard" else procs[0]["at"]
    return {"procs": procs, "quantum_range": list(range(1, 9))}


def cpu_options():
    opts = [("FCFS", None), ("SJF", None), ("Priority", None)] + [("Round Robin", q) for q in range(1, 9)]
    return opts


def cpu_best(procs):
    best, choices = None, []
    for a, q in cpu_options():
        wt = cpu.simulate(a, procs, q)["avg_wt"]
        if best is None or wt < best - 1e-9:
            best, choices = wt, [(a, q)]
        elif abs(wt - best) <= 1e-9:
            choices.append((a, q))
    return best, choices


def choice_label(a, q):
    return f"Round Robin (q={q})" if a == "Round Robin" else a


def cpu_evaluate(scn, difficulty, algorithm, quantum):
    res = cpu.simulate(algorithm, scn["procs"], quantum)
    best, choices = cpu_best(scn["procs"])
    achieved = res["avg_wt"]
    ratio = 1.0 if achieved <= best + 1e-9 else (best / achieved if achieved else 1.0)
    stars = stars_from_ratio(achieved <= best + 1e-9, ratio, 0.85, 0.65)
    return {"module": "cpu", "stars": stars, "points": round(ratio * 100 * MULTIPLIER[difficulty]),
            "achieved": achieved, "best": best, "best_choices": [choice_label(a, q) for a, q in choices],
            "result": res, "metric": "average waiting time", "unit": "time units",
            "picked": choice_label(algorithm, quantum)}


# =============================================================== Memory challenge
def mem_scenario(difficulty, seed):
    r = rng_for("mem", difficulty, seed)
    length = {"Easy": 14, "Medium": 20, "Hard": 28}[difficulty]
    pages = {"Easy": 5, "Medium": 7, "Hard": 9}[difficulty]
    refs = []
    for _ in range(length):
        if refs and r.random() < 0.45:
            refs.append(r.choice(refs[-4:]))
        else:
            refs.append(r.randrange(pages))
    k = {"Easy": 3, "Medium": 3, "Hard": 4}[difficulty]
    slack = {"Easy": 3, "Medium": 2, "Hard": 1}[difficulty]
    target = mem.simulate("Optimal", refs, k)["faults"] + slack
    max_frames = 6

    def frames_needed(t):
        for f in range(1, max_frames + 1):
            if min(mem.simulate(a, refs, f)["faults"] for a in mem.ALGORITHMS) <= t:
                return f
        return None

    floor = min(mem.simulate(a, refs, max_frames)["faults"] for a in mem.ALGORITHMS)
    while frames_needed(target) == 1 and target - 1 >= floor:
        target -= 1                      # keep the challenge meaningful: one frame must not be enough
    best_frames = frames_needed(target)
    return {"refs": refs, "target": target, "max_frames": max_frames, "best_frames": best_frames}


def mem_evaluate(scn, difficulty, algorithm, frames):
    res = mem.simulate(algorithm, scn["refs"], frames)
    met = res["faults"] <= scn["target"]
    if met:
        eff = scn["best_frames"] / frames
        score = 60 + 40 * eff
        stars = 3 if frames == scn["best_frames"] else 2 if frames == scn["best_frames"] + 1 else 1
    else:
        score = min(40.0, 40 * scn["target"] / res["faults"])
        stars = 0
    return {"module": "mem", "stars": stars, "points": round(score * MULTIPLIER[difficulty]), "met": met,
            "faults": res["faults"], "target": scn["target"], "best_frames": scn["best_frames"],
            "frames": frames, "result": res, "picked": f"{algorithm}, {frames} frame(s)"}


# =============================================================== Deadlock challenge (Safe Cracker)
_FALLBACK_BANKER = {"alloc": [[0, 1, 0], [2, 0, 0], [3, 0, 2], [2, 1, 1], [0, 0, 2]],
                    "max": [[7, 5, 3], [3, 2, 2], [9, 0, 2], [2, 2, 2], [4, 3, 3]], "avail": [3, 3, 2]}


def banker_scenario(difficulty, seed):
    r = rng_for("dead", difficulty, seed)
    n, m, top = {"Easy": (3, 2, 5), "Medium": (4, 3, 6), "Hard": (5, 3, 8)}[difficulty]
    want_safe = r.random() < 0.6
    for _ in range(4000):
        mx = [[r.randint(1, top) for _ in range(m)] for _ in range(n)]
        al = [[r.randint(0, mx[i][j]) for j in range(m)] for i in range(n)]
        av = [r.randint(0, 3) for _ in range(m)]
        res = dl.safety_analysis(al, mx, av)
        if res["safe"] != want_safe:
            continue
        if difficulty != "Easy" and res["safe"] and res["sequence"] == sorted(res["sequence"]):
            continue
        if not res["safe"] and len(res["stuck"]) == n:
            continue                     # nobody can move: too trivial
        return {"alloc": al, "max": mx, "avail": av}
    return dict(_FALLBACK_BANKER)


def banker_new_game(scn):
    need = dl.compute_need(scn["alloc"], scn["max"])
    truth = dl.safety_analysis(scn["alloc"], scn["max"], scn["avail"])
    return {"alloc": scn["alloc"], "max": scn["max"], "avail": list(scn["avail"]), "need": need,
            "work": list(scn["avail"]), "done": [False] * len(need), "seq": [], "mistakes": 0,
            "finished": False, "outcome": None, "truth_safe": truth["safe"], "log": []}


def banker_pick(game, idx):
    """Player chooses process idx to run next. Returns (ok, message)."""
    if game["finished"]:
        return False, "This mission is already finished."
    if game["done"][idx]:
        return False, f"P{idx} has already finished."
    if dl.fits(game["need"][idx], game["work"]):
        game["work"] = [game["work"][j] + game["alloc"][idx][j] for j in range(len(game["work"]))]
        game["done"][idx] = True
        game["seq"].append(idx)
        msg = f"P{idx} can finish and releases its resources. Work is now {tuple(game['work'])}."
        if all(game["done"]):
            game["finished"], game["outcome"] = True, "safe"
            msg += " All processes finished: the state is SAFE."
        game["log"].append(("ok", msg))
        return True, msg
    short = [dl.resource_name(j) for j in range(len(game["work"])) if game["need"][idx][j] > game["work"][j]]
    game["mistakes"] += 1
    msg = f"P{idx} cannot run yet: its Need exceeds Work for resource {', '.join(short)}."
    game["log"].append(("bad", msg))
    return False, msg


def banker_runnable(game):
    return [i for i in range(len(game["need"])) if not game["done"][i] and dl.fits(game["need"][i], game["work"])]


def banker_declare_unsafe(game):
    if game["finished"]:
        return False, "This mission is already finished."
    can = banker_runnable(game)
    if can:
        game["mistakes"] += 1
        msg = f"Not yet: P{can[0]} can still finish, so you cannot declare the state unsafe."
        game["log"].append(("bad", msg))
        return False, msg
    game["finished"], game["outcome"] = True, "unsafe"
    msg = "No remaining process can finish: the state is UNSAFE."
    game["log"].append(("ok", msg))
    return True, msg


def banker_result(game, difficulty):
    m = game["mistakes"]
    score = max(20, 100 - 20 * m)
    stars = 3 if m == 0 else 2 if m == 1 else 1
    return {"module": "dead", "stars": stars, "points": round(score * MULTIPLIER[difficulty]), "mistakes": m,
            "outcome": game["outcome"], "sequence": list(game["seq"])}


# =============================================================== Disk challenge
def disk_scenario(difficulty, seed):
    r = rng_for("disk", difficulty, seed)
    n = {"Easy": 6, "Medium": 8, "Hard": 10}[difficulty]
    high = 199
    reqs = [r.randint(0, high) for _ in range(n)]
    head = r.randint(10, 189)
    return {"head": head, "requests": reqs, "low": 0, "high": high}


def disk_options():
    return [("FCFS", "up"), ("SSTF", "up"), ("SCAN", "up"), ("SCAN", "down"), ("C-SCAN", "up"), ("C-SCAN", "down")]


def disk_choice_label(a, d):
    return f"{a} ({d})" if a in ("SCAN", "C-SCAN") else a


def disk_best(scn):
    best, choices = None, []
    for a, d in disk_options():
        t = disk.simulate(a, scn["head"], scn["requests"], scn["low"], scn["high"], d)["total"]
        if best is None or t < best:
            best, choices = t, [(a, d)]
        elif t == best:
            choices.append((a, d))
    return best, choices


def disk_evaluate(scn, difficulty, algorithm, direction):
    res = disk.simulate(algorithm, scn["head"], scn["requests"], scn["low"], scn["high"], direction)
    best, choices = disk_best(scn)
    achieved = res["total"]
    ratio = 1.0 if achieved <= best else (best / achieved if achieved else 1.0)
    stars = stars_from_ratio(achieved <= best, ratio, 0.8, 0.6)
    return {"module": "disk", "stars": stars, "points": round(ratio * 100 * MULTIPLIER[difficulty]),
            "achieved": achieved, "best": best, "best_choices": [disk_choice_label(a, d) for a, d in choices],
            "result": res, "metric": "total head movement", "unit": "cylinders",
            "picked": disk_choice_label(algorithm, direction)}


# =============================================================== Monitoring challenge (System Scout)
def monitor_questions(snapshot, difficulty, seed):
    """Build questions from a live snapshot. The answers come from the same snapshot."""
    r = rng_for("mon", difficulty, seed)
    qs = []
    procs = snapshot.get("procs") or []
    if procs:
        top = max(p["mem"] for p in procs)
        winners = sorted({p["name"] for p in procs if p["mem"] == top})
        others = sorted({p["name"] for p in procs} - set(winners))
        r.shuffle(others)
        opts = [winners[0]] + others[:3]
        if len(opts) >= 2:
            r.shuffle(opts)
            qs.append({"id": "top_mem", "text": "Which process is using the most memory (%MEM) right now?",
                       "options": opts, "answer": winners[0],
                       "explain": f"{winners[0]} has the highest %MEM ({top}) in the ps snapshot."})
    if procs and difficulty in ("Medium", "Hard"):
        counts = mon.state_counts(procs)
        topc = max(counts.values())
        winners = [c for c, v in counts.items() if v == topc]
        pool = [c for c in ["R", "S", "D", "T", "Z", "I"] if c not in winners]
        r.shuffle(pool)
        opts = [winners[0]] + [c for c in counts if c not in winners][:3]
        for c in pool:
            if len(opts) >= 4:
                break
            if c not in opts:
                opts.append(c)
        r.shuffle(opts)
        qs.append({"id": "top_state", "text": "Which process state code (first letter of STAT) is the most common?",
                   "options": opts, "answer": winners[0],
                   "explain": f"{topc} processes have state {winners[0]} ({mon.STATE_MEANING.get(winners[0], 'other')})."})
    disks = snapshot.get("disks") or []
    if disks and difficulty == "Hard":
        topu = max(d["use_pct"] for d in disks)
        winners = sorted({d["mount"] for d in disks if d["use_pct"] == topu})
        others = sorted({d["mount"] for d in disks} - set(winners))
        r.shuffle(others)
        opts = [winners[0]] + others[:3]
        if len(opts) >= 2:
            r.shuffle(opts)
            qs.append({"id": "top_disk", "text": "Which mount point has the highest disk usage (Use%)?",
                       "options": opts, "answer": winners[0],
                       "explain": f"{winners[0]} is {topu}% full according to df."})
    return qs


def monitor_evaluate(questions, answers, difficulty):
    correct = sum(1 for q in questions if answers.get(q["id"]) == q["answer"])
    total = len(questions)
    ratio = correct / total if total else 0
    stars = 3 if correct == total and total else (2 if total == 3 and correct == 2 else 1 if correct else 0)
    return {"module": "mon", "stars": stars, "points": round(ratio * 100 * MULTIPLIER[difficulty]),
            "correct": correct, "total": total,
            "details": [(q["text"], answers.get(q["id"]), q["answer"], q["explain"]) for q in questions]}


# =============================================================== Player profile, XP, achievements
def new_profile():
    return {"xp": 0, "scenario_best": {}, "stars": {}, "attempts": 0, "streak": 0, "best_streak": 0,
            "sims": {}, "compares": 0, "achievements": []}


def level_of(xp):
    return 1 + xp // XP_PER_LEVEL


def rank_of(xp):
    return RANKS[min(level_of(xp) - 1, len(RANKS) - 1)]


def level_progress(xp):
    return (xp % XP_PER_LEVEL) / XP_PER_LEVEL


def _stars_by_module(profile):
    out = {m: 0 for m in MODULES}
    for key, s in profile["stars"].items():
        out[key.split("|")[0]] = max(out[key.split("|")[0]], s)
    return out


def _three_star_scenarios(profile):
    return sum(1 for k, v in profile.get("scenario_stars", {}).items() if v == 3)


ACHIEVEMENTS = [
    ("first_boot", "First Boot", "Run any simulator.", lambda p: sum(p["sims"].values()) >= 1),
    ("full_tour", "Full Tour", "Run the simulator in all five missions.", lambda p: all(p["sims"].get(m, 0) > 0 for m in MODULES)),
    ("analyst", "Analyst", "Compare algorithms side by side.", lambda p: p["compares"] >= 1),
    ("scheduler_ace", "Scheduler Ace", "Earn 3 stars in the CPU challenge.", lambda p: _stars_by_module(p)["cpu"] == 3),
    ("fault_finder", "Fault Finder", "Earn 3 stars in the Memory challenge.", lambda p: _stars_by_module(p)["mem"] == 3),
    ("safe_cracker", "Safe Cracker", "Earn 3 stars in the Deadlock challenge.", lambda p: _stars_by_module(p)["dead"] == 3),
    ("head_hunter", "Head Hunter", "Earn 3 stars in the Disk challenge.", lambda p: _stars_by_module(p)["disk"] == 3),
    ("system_scout", "System Scout", "Earn 3 stars in the Monitoring challenge.", lambda p: _stars_by_module(p)["mon"] == 3),
    ("hard_mode", "Hard Mode Hero", "Complete any Hard challenge.", lambda p: any(k.endswith("|Hard") and v >= 1 for k, v in p["stars"].items())),
    ("hot_streak", "Hot Streak", "Get 2+ stars three challenges in a row.", lambda p: p["best_streak"] >= 3),
    ("perfectionist", "Perfectionist", "Earn 3 stars on five different scenarios.", lambda p: _three_star_scenarios(p) >= 5),
    ("rising_star", "Rising Star", "Reach level 3.", lambda p: level_of(p["xp"]) >= 3),
    ("grand_master", "Grand Master", "Earn 3 stars in all five missions.", lambda p: all(v == 3 for v in _stars_by_module(p).values())),
]
ACH_INDEX = {a[0]: a for a in ACHIEVEMENTS}


def _unlock(profile):
    new = []
    for aid, title, desc, check in ACHIEVEMENTS:
        if aid not in profile["achievements"] and check(profile):
            profile["achievements"].append(aid)
            new.append(aid)
    return new


def record_simulation(profile, module, compared=False):
    """Call when the user runs a free-play simulation. Returns {'xp_gain', 'new'}."""
    first = profile["sims"].get(module, 0) == 0
    profile["sims"][module] = profile["sims"].get(module, 0) + 1
    if compared:
        profile["compares"] += 1
    gain = 10 if first else 0
    old_level = level_of(profile["xp"])
    profile["xp"] += gain
    new = _unlock(profile)
    return {"xp_gain": gain, "new": new, "level_up": level_of(profile["xp"]) > old_level}


def record_challenge(profile, module, difficulty, scn_id, points, stars):
    """Register a challenge attempt. XP only rewards improvement on that scenario."""
    profile["attempts"] += 1
    prev = profile["scenario_best"].get(scn_id, 0)
    gain = max(0, points - prev)
    profile["scenario_best"][scn_id] = max(prev, points)
    ss = profile.setdefault("scenario_stars", {})
    ss[scn_id] = max(ss.get(scn_id, 0), stars)
    key = f"{module}|{difficulty}"
    profile["stars"][key] = max(profile["stars"].get(key, 0), stars)
    if stars >= 2:
        profile["streak"] += 1
        profile["best_streak"] = max(profile["best_streak"], profile["streak"])
    else:
        profile["streak"] = 0
    old_level = level_of(profile["xp"])
    profile["xp"] += gain
    new = _unlock(profile)
    return {"xp_gain": gain, "new": new, "level_up": level_of(profile["xp"]) > old_level,
            "level": level_of(profile["xp"]), "improved": points > prev}


def total_stars(profile):
    return sum(profile["stars"].values())


def completed_missions(profile):
    return sum(1 for v in profile["stars"].values() if v >= 1)
