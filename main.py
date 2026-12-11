"""OSLab - Interactive Operating System Simulator (gamified edition).

Run with:  streamlit run main.py

Modules 1-4 are SIMULATIONS written in pure Python. Module 5 reads LIVE information from
the Linux system with the read-only commands ps, free and df. OSLab is an educational,
user-space simulator - it is not an operating system and never controls the real one.
"""
import math
import time

import matplotlib.pyplot as plt
import streamlit as st

import cpu_scheduling as cpu
import deadlock as dl
import disk_scheduling as disk
import game_engine as game
import memory_management as mem
import process_monitoring as mon
import ui

st.set_page_config(page_title="OSLab - Interactive OS Simulator", page_icon="\U0001F5A5", layout="wide",
                   initial_sidebar_state="expanded")

NAV = ["Mission Control", "1 \u00b7 CPU Scheduling", "2 \u00b7 Memory Management", "3 \u00b7 Deadlock Avoidance",
       "4 \u00b7 Disk Scheduling", "5 \u00b7 Linux Monitoring", "Progress & Achievements", "Help & About"]
MODULE_NAV = dict(zip(["cpu", "mem", "dead", "disk", "mon"], NAV[1:6]))
SPEEDS = {"Slow": 1.0, "Normal": 0.55, "Fast": 0.22}


# ============================================================================ helpers
def md(markup, where=st):
    where.markdown(markup, unsafe_allow_html=True)


def show_fig(fig):
    st.pyplot(fig)
    plt.close(fig)


def init_state():
    ss = st.session_state
    ss.setdefault("profile", game.new_profile())
    ss.setdefault("nav", NAV[0])
    ss.setdefault("seeds", {})
    ss.setdefault("results", {})
    ss.setdefault("rid", 0)
    ss.setdefault("bank_games", {})
    ss.setdefault("mon_games", {})


def next_rid():
    st.session_state["rid"] += 1
    return st.session_state["rid"]


def goto(page):
    st.session_state["nav"] = page


def profile():
    return st.session_state["profile"]


def notify(rec, result=None):
    for aid in rec.get("new", []):
        st.toast(f"Achievement unlocked: {game.ACH_INDEX[aid][1]}")
    if rec.get("level_up"):
        st.toast("Level up! New rank reached.")
    if result is not None and result.get("stars") == 3:
        st.balloons()


def show_errors(errors):
    for e in errors:
        md(ui.callout("bad", "Check your input", e))


def get_seed(mod, diff):
    return st.session_state["seeds"].get(f"{mod}|{diff}", 1)


def new_scenario(mod, diff):
    k = f"{mod}|{diff}"
    st.session_state["seeds"][k] = st.session_state["seeds"].get(k, 1) + 1


def module_header(key, pills):
    info = game.MODULES[key]
    md(ui.compact(f'<div class="hero" style="padding:1.1rem 1.5rem"><div style="display:flex;align-items:center;gap:1rem;position:relative">'
                  f'<div class="ic" style="width:58px;height:58px;border-radius:16px;display:flex;align-items:center;justify-content:center;'
                  f'background:rgba(255,255,255,.05);border:1px solid {ui.ACCENT[key]}66">{ui.module_icon(key)}</div>'
                  f'<div><div style="color:{ui.ACCENT[key]};font-size:.75rem;letter-spacing:2px;font-weight:700">{ui.esc(info["mission"].upper())} &middot; {ui.esc(info["codename"].upper())}</div>'
                  f'<div style="font-family:Orbitron,sans-serif;font-weight:800;font-size:1.7rem">{ui.esc(info["title"])}</div></div></div>'
                  f'<div style="margin-top:.6rem;position:relative">{"".join(f"<span class=\"pill {k}\">{ui.esc(t)}</span>" for k, t in pills)}</div></div>'))


def step_viewer(key, token, frames, render, label="Step"):
    """Slider + Play button that steps through `frames`, calling render(frame)."""
    n = len(frames)
    idx = n - 1
    play = False
    c1, c2 = st.columns([5, 1])
    if n > 1:
        idx = c1.slider(label, 0, n - 1, n - 1, key=f"{key}_slider_{token}")
        play = c2.button("\u25B6 Play", key=f"{key}_play_{token}")
    holder = st.empty()
    if play:
        delay = SPEEDS[st.session_state.get("speed", "Normal")]
        for f in frames:
            with holder.container():
                render(f)
            time.sleep(delay)
    else:
        with holder.container():
            render(frames[idx])


def sampled(values, limit=45):
    """Thin out a long list of frames so the animation stays short (always keeps the last one)."""
    if len(values) <= limit:
        return list(values)
    stride = math.ceil(len(values) / limit)
    out = values[::stride]
    if out[-1] != values[-1]:
        out.append(values[-1])
    return out


def difficulty_picker(mod):
    c1, c2 = st.columns([2, 3])
    diff = c1.radio("Difficulty", game.DIFFICULTIES, horizontal=True, key=f"{mod}_diff")
    note = {"Easy": "Small scenario, generous scoring x1.0", "Medium": "Bigger scenario, scoring x1.5",
            "Hard": "Tricky scenario with ties and gaps, scoring x2.0"}[diff]
    md(f'<span class="pill {diff.lower()}">{diff}</span> <span class="kv">{note}</span>', c2)
    return diff


def challenge_footer(mod, diff, sid):
    best = profile()["scenario_best"].get(sid)
    c1, c2 = st.columns([3, 1])
    md(f'<span class="kv">Best score on this scenario: <b>{best if best is not None else "-"}</b> &middot; '
       f'XP is only paid for beating your own best, so replaying is fine but farming is not.</span>', c1)
    c2.button("New scenario", key=f"{mod}_new_{diff}", on_click=new_scenario, args=(mod, diff))


def learn_card(title, bullets):
    items = "".join(f"<li style='margin:.25rem 0'>{ui.esc(b)}</li>" for b in bullets)
    md(ui.compact(f'<div class="stat"><div class="l">{ui.esc(title)}</div><ul style="margin:.4rem 0 0 1rem;color:{ui.TEXT};font-size:.9rem;line-height:1.45">{items}</ul></div>'))


# ============================================================================ sidebar
def sidebar():
    with st.sidebar:
        md(ui.compact(f'<div style="display:flex;align-items:center;gap:.6rem;margin:.2rem 0 .8rem">'
                      f'<div style="width:42px;height:42px;border-radius:12px;display:flex;align-items:center;justify-content:center;'
                      f'background:linear-gradient(135deg,rgba(34,211,238,.25),rgba(139,92,246,.3));border:1px solid rgba(34,211,238,.5)">{ui.module_icon("cpu", "#e6edf7")}</div>'
                      f'<div><div style="font-family:Orbitron,sans-serif;font-weight:800;font-size:1.3rem;line-height:1">OSLab</div>'
                      f'<div class="kv">Interactive OS Simulator</div></div></div>'))
        md(ui.player_card(profile()))
        st.radio("Navigate", NAV, key="nav", label_visibility="collapsed")
        st.select_slider("Animation speed", options=list(SPEEDS), value="Normal", key="speed")
        md('<div class="kv" style="margin-top:.8rem">Modules 1-4 are <b>simulations</b>. Module 5 reads <b>live</b> system data, read-only. '
           'OSLab is a user-space educational tool, not an operating system.</div>')


# ============================================================================ Mission Control
def page_home():
    p = profile()
    md(ui.hero("OSLab", "Interactive Operating System Simulator - learn by playing missions.",
               [("sim", "Educational simulator"), ("game", "Missions & rewards"), ("live", "Live Linux monitor")]))
    md("<div style='height:.6rem'></div>")
    c = st.columns(4)
    md(ui.stat_card("Rank", game.rank_of(p["xp"]), f"Level {game.level_of(p['xp'])}", ui.AMBER), c[0])
    md(ui.stat_card("Experience", f"{p['xp']} XP", f"{p['xp'] % game.XP_PER_LEVEL}/{game.XP_PER_LEVEL} to next level", ui.CYAN), c[1])
    md(ui.stat_card("Stars earned", game.total_stars(p), "best result per mission level", ui.PINK), c[2])
    md(ui.stat_card("Missions cleared", f"{game.completed_missions(p)}/15", "5 missions x 3 levels", ui.GREEN), c[3])
    md(ui.section("Select your mission"))
    keys = list(game.MODULES)
    rows = [keys[:3], keys[3:]]
    for r_i, row in enumerate(rows):
        cols = st.columns(3)
        for col, key in zip(cols, row):
            with col:
                md(ui.module_card(key, p))
                st.button("Enter mission", key=f"go_{key}", on_click=goto, args=(MODULE_NAV[key],), type="primary")
        if r_i == 1:
            with cols[2]:
                md(ui.compact(f'<div class="stat" style="min-height:236px"><div class="l">How scoring works</div>'
                              f'<div style="margin-top:.5rem;font-size:.88rem;line-height:1.5;color:{ui.TEXT}">'
                              f'Every mission has a <b>Simulator</b> (free play) and a <b>Challenge</b>. In a challenge you pick the best strategy '
                              f'using the <b>existing</b> algorithms; the closer you get to the best possible result, the more stars and XP you earn.'
                              f'<br><br>{ui.stars_html(3, True)} optimal &nbsp; {ui.stars_html(2, True)} close &nbsp; {ui.stars_html(1, True)} solved</div></div>'))
    md(ui.section("Recommended next mission"))
    nxt = next((k for k in keys if all(p["stars"].get(f"{k}|{d}", 0) == 0 for d in game.DIFFICULTIES)), None)
    if nxt:
        md(ui.callout("info", f"{game.MODULES[nxt]['mission']}: {game.MODULES[nxt]['title']}",
                      "You have not tried this mission yet. Run the simulator first, then take the Easy challenge."))
    else:
        md(ui.callout("ok", "Great progress!", "Every mission has at least one result. Push for 3 stars on Medium and Hard."))
    md(ui.callout("warn", "Simulated vs live", "Missions 1-4 simulate OS algorithms inside Python. Mission 5 only READS the real Linux system "
                  "(ps, free, df). OSLab never changes the kernel, processes, memory or disk."))


# ============================================================================ Mission 1: CPU
CPU_PRESETS = {
    "Textbook example": "P1 0 5 2\nP2 1 3 4\nP3 2 8 1\nP4 3 6 3",
    "Equal arrival and burst (ties)": "A 0 4 2\nB 0 4 1\nC 0 4 3",
    "Single process": "P1 0 6 1",
    "CPU idle gap": "P1 2 3 2\nP2 10 4 1",
}


def apply_cpu_preset():
    st.session_state["cpu_text"] = CPU_PRESETS[st.session_state["cpu_preset"]]


def page_cpu():
    module_header("cpu", [("sim", "Simulation"), ("game", "Challenge mode")])
    t_sim, t_ch, t_learn = st.tabs(["Simulator", "Challenge mode", "How it works"])
    with t_sim:
        cpu_simulator()
    with t_ch:
        cpu_challenge()
    with t_learn:
        learn_card("CPU scheduling in OSLab", [
            "The scheduler decides which ready process gets the CPU next. Turnaround time TAT = CT - AT and waiting time WT = TAT - BT.",
            "FCFS runs in arrival order. SJF picks the shortest burst. Priority picks the smallest priority number. Round Robin gives each process a time quantum in turn.",
            "FCFS, SJF and Priority are non-preemptive; only Round Robin pre-empts (after one quantum).",
            "Ties: earlier arrival first, then input order. If nobody has arrived yet the CPU shows Idle.",
            "States shown: Not arrived, Ready, Running, Terminated. The blocked 'Waiting' state is not used because there are no I/O bursts. (Waiting TIME means time in the ready queue.)",
            "This is a simulation: it does not touch the real Linux scheduler.",
        ])


def cpu_simulator():
    st.selectbox("Example data", list(CPU_PRESETS), key="cpu_preset", on_change=apply_cpu_preset)
    left, right = st.columns([1.15, 1])
    with left:
        text = st.text_area("Processes - one per line: ID  Arrival  Burst  Priority", value=CPU_PRESETS["Textbook example"],
                            height=165, key="cpu_text")
    with right:
        algo = st.radio("Algorithm", cpu.ALGORITHMS, horizontal=True, key="cpu_algo")
        quantum = st.number_input("Time quantum (Round Robin only)", min_value=1, max_value=50, value=3, step=1,
                                  key="cpu_q", disabled=(algo != "Round Robin"))
        b1, b2 = st.columns(2)
        run = b1.button("Launch simulation", key="cpu_run", type="primary")
        cmp_ = b2.button("Compare all algorithms", key="cpu_cmp")
    if run or cmp_:
        procs, errs = cpu.parse_process_text(text, need_priority=(algo == "Priority" and not cmp_))
        if errs:
            show_errors(errs)
            st.session_state.pop("cpu_out", None)
        else:
            q = int(quantum)
            out = {"rid": next_rid(), "procs": procs}
            if run:
                out["res"] = cpu.simulate(algo, procs, q)
            if cmp_:
                out["cmp"] = cpu.compare_all(procs, q)
                out["res"] = out["cmp"].get(algo) or next(iter(out["cmp"].values()))
            st.session_state["cpu_out"] = out
            rec = game.record_simulation(profile(), "cpu", compared=bool(cmp_))
            notify(rec)
    out = st.session_state.get("cpu_out")
    if not out:
        md(ui.callout("info", "Ready for launch", "Enter processes (or pick an example), choose an algorithm and press Launch simulation."))
        return
    res = out["res"]
    c = st.columns(4)
    md(ui.stat_card("Average waiting time", f"{res['avg_wt']:.2f}", "time units", ui.CYAN), c[0])
    md(ui.stat_card("Average turnaround", f"{res['avg_tat']:.2f}", "time units", ui.VIOLET), c[1])
    md(ui.stat_card("Total time", res["total_time"], "until last process ends", ui.AMBER), c[2])
    md(ui.stat_card("CPU utilisation", f"{res['cpu_util']:.0f}%", "busy / total time", ui.GREEN), c[3])
    md(ui.section(f"{res['algorithm']} results"))
    md(ui.table_html(["Process", "Arrival", "Burst", "Priority", "Completion (CT)", "Turnaround (TAT)", "Waiting (WT)"],
                     [[r["pid"], r["at"], r["bt"], "-" if r["pr"] is None else r["pr"], r["ct"], r["tat"], r["wt"]] for r in res["rows"]]))
    md(ui.section("Watch it run"))
    times = sampled(list(range(res["total_time"] + 1)))

    def render(t):
        show_fig(ui.gantt_fig(res, upto=t))
        st.caption(f"Time = {t}")
        md(ui.state_chips(cpu.states_at(res, t)))
    step_viewer("cpu", out["rid"], times, render, "Time")
    if out.get("cmp"):
        md(ui.section("Algorithm comparison (same process data)"))
        cmp_res = out["cmp"]
        names = list(cmp_res)
        show_fig(ui.bars_fig(names, {"Avg waiting": [cmp_res[n]["avg_wt"] for n in names],
                                     "Avg turnaround": [cmp_res[n]["avg_tat"] for n in names]},
                             "time units", "Lower is better (green = best average waiting time)"))
        best = min(names, key=lambda n: cmp_res[n]["avg_wt"])
        md(ui.table_html(["Algorithm", "Avg waiting", "Avg turnaround", "Total time"],
                         [[n, f"{cmp_res[n]['avg_wt']:.2f}", f"{cmp_res[n]['avg_tat']:.2f}", cmp_res[n]["total_time"]] for n in names],
                         highlight=names.index(best)))
        if "Priority" not in cmp_res:
            md(ui.callout("info", "Priority skipped", "Add a priority to every process to include Priority scheduling."))


def cpu_challenge():
    diff = difficulty_picker("cpu")
    seed = get_seed("cpu", diff)
    sid = game.scenario_id("cpu", diff, seed)
    scn = game.cpu_scenario(diff, seed)
    md(ui.callout("info", "Mission brief", "Pick the algorithm (and a time quantum for Round Robin) that gives the LOWEST average waiting time "
                  "for these processes. Priority: smaller number = higher priority."))
    md(ui.table_html(["Process", "Arrival", "Burst", "Priority"], [[p["pid"], p["at"], p["bt"], p["pr"]] for p in scn["procs"]]))
    c1, c2 = st.columns([3, 2])
    algo = c1.radio("Your strategy", cpu.ALGORITHMS, horizontal=True, key=f"cpu_ch_algo_{diff}")
    q = c2.slider("Quantum (Round Robin)", 1, 8, 2, key=f"cpu_ch_q_{diff}", disabled=(algo != "Round Robin"))
    with st.expander("Need a hint?"):
        st.write("Waiting time grows when short jobs queue behind long ones. Which algorithm favours short bursts? "
                 "Round Robin results depend on the quantum you choose.")
    if st.button("Submit strategy", key=f"cpu_submit_{diff}", type="primary"):
        result = game.cpu_evaluate(scn, diff, algo, q if algo == "Round Robin" else None)
        rec = game.record_challenge(profile(), "cpu", diff, sid, result["points"], result["stars"])
        st.session_state["results"][sid] = {"result": result, "rec": rec}
        notify(rec, result)
    saved = st.session_state["results"].get(sid)
    if saved:
        r, rec = saved["result"], saved["rec"]
        md(ui.reward_card(r, rec))
        kind = "ok" if r["stars"] == 3 else "warn"
        md(ui.callout(kind, f"You chose {r['picked']}: average waiting time {r['achieved']:.2f}",
                      f"Best possible: {r['best']:.2f} using {' or '.join(r['best_choices'])}."))
        show_fig(ui.gantt_fig(r["result"]))
    challenge_footer("cpu", diff, sid)


# ============================================================================ Mission 2: Memory
def page_mem():
    module_header("mem", [("sim", "Simulation"), ("game", "Challenge mode")])
    t_sim, t_ch, t_learn = st.tabs(["Simulator", "Challenge mode", "How it works"])
    with t_sim:
        mem_simulator()
    with t_ch:
        mem_challenge()
    with t_learn:
        learn_card("Page replacement in OSLab", [
            "A page fault happens when the referenced page is not in any frame. If all frames are full, a replacement algorithm picks a victim page.",
            "FIFO evicts the page loaded first. LRU evicts the page unused for the longest time. Optimal evicts the page used farthest in the future.",
            "Optimal needs the future reference string, so a real OS cannot use it; it is the benchmark the others are compared with.",
            "Frames start empty and are filled in order. Optimal ties go to the page loaded earliest.",
            "This is a simulation: it does not manage real physical memory.",
        ])


def mem_simulator():
    left, right = st.columns([1.4, 1])
    with left:
        text = st.text_area("Page reference string (numbers separated by spaces or commas)",
                            value="7 0 1 2 0 3 0 4 2 3 0 3 2 1 2 0 1 7 0 1", height=100, key="mem_text")
    with right:
        frames = st.number_input("Number of frames", min_value=1, max_value=mem.MAX_FRAMES, value=3, step=1, key="mem_frames")
        algo = st.radio("Algorithm", mem.ALGORITHMS, horizontal=True, key="mem_algo")
    b1, b2, _ = st.columns([1, 1, 2])
    run = b1.button("Launch simulation", key="mem_run", type="primary")
    cmp_ = b2.button("Compare all algorithms", key="mem_cmp")
    if run or cmp_:
        refs, errs = mem.parse_reference_string(text)
        errs = errs + mem.validate_frames(int(frames))
        if errs:
            show_errors(errs)
            st.session_state.pop("mem_out", None)
        else:
            out = {"rid": next_rid(), "frames": int(frames), "refs": refs}
            out["cmp"] = mem.compare_all(refs, int(frames)) if cmp_ else None
            out["res"] = out["cmp"][algo] if cmp_ else mem.simulate(algo, refs, int(frames))
            st.session_state["mem_out"] = out
            notify(game.record_simulation(profile(), "mem", compared=bool(cmp_)))
    out = st.session_state.get("mem_out")
    if not out:
        md(ui.callout("info", "Ready for launch", "Enter a reference string and the number of frames, then press Launch simulation."))
        return
    res = out["res"]
    c = st.columns(4)
    md(ui.stat_card("Page faults", res["faults"], f"{res['fault_ratio']:.0f}% of references", ui.RED), c[0])
    md(ui.stat_card("Page hits", res["hits"], f"{res['hit_ratio']:.0f}% hit ratio", ui.GREEN), c[1])
    md(ui.stat_card("References", len(res["steps"]), "pages requested", ui.CYAN), c[2])
    md(ui.stat_card("Frames", res["frames"], res["algorithm"], ui.VIOLET), c[3])
    md(ui.section(f"{res['algorithm']} - frame by frame"))
    md(ui.legend([("page fault", ui.RED), ("hit", ui.GREEN)]))

    def render(i):
        md(ui.frames_now_html(res["steps"][i], res["frames"]))
        md(ui.frames_trace_html(res["steps"], res["frames"], i))
        st.caption(f"Faults so far: {res['steps'][i]['faults_so_far']}")
    step_viewer("mem", out["rid"], list(range(len(res["steps"]))), render, "Reference")
    if out.get("cmp"):
        md(ui.section("Algorithm comparison (same reference string and frames)"))
        names = list(out["cmp"])
        show_fig(ui.bars_fig(names, {"Page faults": [out["cmp"][n]["faults"] for n in names]}, "faults",
                             "Fewer faults is better (green = best)"))
        show_fig(ui.faults_fig(out["cmp"]))
        best = min(names, key=lambda n: out["cmp"][n]["faults"])
        md(ui.table_html(["Algorithm", "Faults", "Hits", "Hit ratio"],
                         [[n, out["cmp"][n]["faults"], out["cmp"][n]["hits"], f"{out['cmp'][n]['hit_ratio']:.0f}%"] for n in names],
                         highlight=names.index(best)))


def mem_challenge():
    diff = difficulty_picker("mem")
    seed = get_seed("mem", diff)
    sid = game.scenario_id("mem", diff, seed)
    scn = game.mem_scenario(diff, seed)
    md(ui.callout("info", "Mission brief", f"Keep page faults at or below {scn['target']} using as FEW frames as possible "
                  f"(1-{scn['max_frames']} frames available). Reference string below."))
    md(ui.chips_html([(str(p), "") for p in scn["refs"]]))
    c1, c2 = st.columns([3, 2])
    algo = c1.radio("Your strategy", mem.ALGORITHMS, horizontal=True, key=f"mem_ch_algo_{diff}")
    frames = c2.slider("Frames", 1, scn["max_frames"], 3, key=f"mem_ch_frames_{diff}")
    with st.expander("Need a hint?"):
        st.write("More frames means fewer faults, but the score rewards using fewer frames. Compare the algorithms in the Simulator "
                 "to see how many frames each needs. Remember Optimal is only a benchmark in real systems.")
    if st.button("Submit strategy", key=f"mem_submit_{diff}", type="primary"):
        result = game.mem_evaluate(scn, diff, algo, frames)
        rec = game.record_challenge(profile(), "mem", diff, sid, result["points"], result["stars"])
        st.session_state["results"][sid] = {"result": result, "rec": rec}
        notify(rec, result)
    saved = st.session_state["results"].get(sid)
    if saved:
        r, rec = saved["result"], saved["rec"]
        md(ui.reward_card(r, rec))
        if r["met"]:
            md(ui.callout("ok" if r["stars"] == 3 else "warn", f"Target met: {r['faults']} faults (limit {r['target']}) with {r['frames']} frame(s)",
                          f"The fewest frames that can reach the target is {r['best_frames']}."))
        else:
            md(ui.callout("bad", f"Target missed: {r['faults']} faults (limit {r['target']})", "Try more frames or a better replacement algorithm."))
        md(ui.frames_trace_html(r["result"]["steps"], r["frames"], len(r["result"]["steps"]) - 1))
    challenge_footer("mem", diff, sid)


# ============================================================================ Mission 3: Deadlock
BANK_PRESETS = {
    "Textbook safe example": ("0 1 0\n2 0 0\n3 0 2\n2 1 1\n0 0 2", "7 5 3\n3 2 2\n9 0 2\n2 2 2\n4 3 3", "3 3 2"),
    "Unsafe variant (Available 0 1 1)": ("0 1 0\n2 0 0\n3 0 2\n2 1 1\n0 0 2", "7 5 3\n3 2 2\n9 0 2\n2 2 2\n4 3 3", "0 1 1"),
    "Single process": ("1", "3", "2"),
}


def apply_bank_preset():
    a, m, v = BANK_PRESETS[st.session_state["bank_preset"]]
    st.session_state["bank_alloc"], st.session_state["bank_max"], st.session_state["bank_avail"] = a, m, v


def page_dead():
    module_header("dead", [("sim", "Simulation"), ("game", "Challenge mode")])
    t_sim, t_ch, t_learn = st.tabs(["Simulator", "Challenge mode", "How it works"])
    with t_sim:
        dead_simulator()
    with t_ch:
        dead_challenge()
    with t_learn:
        learn_card("Deadlock AVOIDANCE in OSLab", [
            "Banker's Algorithm is a deadlock-avoidance technique. It checks whether a system state is SAFE using Need = Maximum - Allocation.",
            "A state is safe if some order of the processes (a safe sequence) lets every process finish. Safe states cannot lead to deadlock.",
            "An unsafe state is NOT a deadlock - it only means a deadlock is possible. OSLab does not detect deadlocks.",
            "The safety algorithm starts with Work = Available and repeatedly picks a process whose Need fits in Work; it then adds that process's Allocation to Work.",
            "OSLab scans P0, P1, ... in repeated passes, so other valid safe sequences may exist.",
            "In the challenge you build the safe sequence yourself: any process whose Need fits in Work can run. Wrong picks cost points.",
        ])


def dead_simulator():
    st.selectbox("Example data", list(BANK_PRESETS), key="bank_preset", on_change=apply_bank_preset)
    c1, c2, c3 = st.columns(3)
    a, m, v = BANK_PRESETS["Textbook safe example"]
    alloc_t = c1.text_area("Allocation matrix (one process per row)", value=a, height=150, key="bank_alloc")
    max_t = c2.text_area("Maximum matrix", value=m, height=150, key="bank_max")
    av_t = c3.text_area("Available resources (one row)", value=v, height=150, key="bank_avail")
    if st.button("Run safety analysis", key="bank_run", type="primary"):
        alloc, e1 = dl.parse_matrix(alloc_t, "Allocation")
        maxm, e2 = dl.parse_matrix(max_t, "Maximum")
        avail, e3 = dl.parse_vector(av_t, "Available")
        errs = e1 + e2 + e3
        if not errs:
            errs = dl.validate_system(alloc, maxm, avail)
        if errs:
            show_errors(errs)
            st.session_state.pop("bank_out", None)
        else:
            res = dl.safety_analysis(alloc, maxm, avail)
            st.session_state["bank_out"] = {"rid": next_rid(), "res": res, "alloc": alloc, "avail": avail}
            notify(game.record_simulation(profile(), "dead"))
    out = st.session_state.get("bank_out")
    if not out:
        md(ui.callout("info", "Ready", "Enter Allocation, Maximum and Available (or choose an example) and press Run safety analysis."))
        return
    res, m_ = out["res"], len(out["avail"])
    names = [dl.resource_name(j) for j in range(m_)]
    if res["safe"]:
        md(ui.callout("ok", "SAFE state", "A safe sequence exists, so the system can avoid deadlock by granting requests in this order."))
        md(ui.chips_html([(f"P{i}", "ok") for i in res["sequence"]]))
    else:
        md(ui.callout("bad", "UNSAFE state", f"No safe sequence exists. Processes that cannot finish: {', '.join('P' + str(i) for i in res['stuck'])}. "
                      "Unsafe means deadlock is possible, not that it has already happened."))
        md(ui.chips_html([(f"P{i}", "bad") for i in res["stuck"]]))
    md(ui.section("Need matrix (Maximum - Allocation)"))
    md(ui.table_html(["Process"] + names, [[f"P{i}"] + row for i, row in enumerate(res["need"])]))
    md(ui.section("Step-by-step analysis"))

    def render(i):
        s = res["steps"][i]
        need, wb = tuple(s["need"]), tuple(s["work_before"])
        if s["can_finish"]:
            md(ui.callout("ok", f"Step {s['step']}: P{s['process']} can finish", f"Need {need} fits in Work {wb}. It releases its resources."))
        else:
            md(ui.callout("warn", f"Step {s['step']}: P{s['process']} must wait", f"Need {need} does not fit in Work {wb}."))
        md(ui.vector_html("Work after this step", s["work_after"] or s["work_before"], names))
        done = [f"P{st_['process']}" for st_ in res["steps"][:i + 1] if st_["can_finish"]]
        md(ui.chips_html([(d, "ok") for d in done]) if done else '<span class="kv">No process has finished yet.</span>')
    step_viewer("bank", out["rid"], list(range(len(res["steps"]))), render, "Step")
    md(ui.table_html(["Step", "Process", "Need", "Work before", "Fits?", "Work after"],
                     [[s["step"], f"P{s['process']}", " ".join(map(str, s["need"])), " ".join(map(str, s["work_before"])),
                       "Yes" if s["can_finish"] else "No", " ".join(map(str, s["work_after"])) if s["work_after"] else "-"] for s in res["steps"]]))


def bank_pick(sid, idx):
    g = st.session_state["bank_games"][sid]
    ok, msg = game.banker_pick(g, idx)
    g["flash"] = ("ok" if ok else "bad", msg)


def bank_declare(sid):
    g = st.session_state["bank_games"][sid]
    ok, msg = game.banker_declare_unsafe(g)
    g["flash"] = ("ok" if ok else "bad", msg)


def dead_challenge():
    diff = difficulty_picker("dead")
    seed = get_seed("dead", diff)
    sid = game.scenario_id("dead", diff, seed)
    games = st.session_state["bank_games"]
    if sid not in games:
        games[sid] = game.banker_new_game(game.banker_scenario(diff, seed))
        games[sid]["flash"] = None
    g = games[sid]
    n, m_ = len(g["need"]), len(g["work"])
    names = [dl.resource_name(j) for j in range(m_)]
    md(ui.callout("info", "Mission brief", "Build a safe sequence. Press Run on a process whose Need fits in the current Work. "
                  "If no process can run any more, press Declare UNSAFE. Each wrong move costs points."))
    md(ui.table_html(["Process", "Allocation", "Maximum", "Need", "Status"],
                     [[f"P{i}", " ".join(map(str, g["alloc"][i])), " ".join(map(str, g["max"][i])), " ".join(map(str, g["need"][i])),
                       "Finished" if g["done"][i] else "Waiting"] for i in range(n)],
                     highlight=None, num_from=1))
    md(ui.vector_html("Work (available resources right now)", g["work"], names))
    if g["seq"]:
        md('<span class="kv">Sequence so far</span>')
        md(ui.chips_html([(f"P{i}", "ok") for i in g["seq"]]))
    cols = st.columns(n + 1)
    for i in range(n):
        cols[i].button(f"Run P{i}", key=f"bank_pick_{sid}_{i}", disabled=g["done"][i] or g["finished"], on_click=bank_pick, args=(sid, i))
    cols[n].button("Declare UNSAFE", key=f"bank_unsafe_{sid}", disabled=g["finished"], on_click=bank_declare, args=(sid,))
    if g.get("flash"):
        md(ui.callout(g["flash"][0], "Result of your last move", g["flash"][1]))
    md(f'<span class="kv">Mistakes: <b>{g["mistakes"]}</b></span>')
    if g["finished"]:
        result = game.banker_result(g, diff)
        if "rec" not in g:
            g["rec"] = game.record_challenge(profile(), "dead", diff, sid, result["points"], result["stars"])
            notify(g["rec"], result)
        md(ui.reward_card(result, g["rec"]))
        truth = "SAFE" if g["truth_safe"] else "UNSAFE"
        md(ui.callout("ok", f"This state is {truth}", "Replay with a new scenario to earn more XP."))
    challenge_footer("dead", diff, sid)


# ============================================================================ Mission 4: Disk
def page_disk():
    module_header("disk", [("sim", "Simulation"), ("game", "Challenge mode")])
    t_sim, t_ch, t_learn = st.tabs(["Simulator", "Challenge mode", "How it works"])
    with t_sim:
        disk_simulator()
    with t_ch:
        disk_challenge()
    with t_learn:
        learn_card("Disk scheduling in OSLab", [
            "Disk requests are slow mostly because the head must move to the right cylinder, so schedulers try to reduce total head movement.",
            "FCFS serves requests in order. SSTF serves the nearest request. SCAN sweeps one way to the END of the disk, then reverses. C-SCAN sweeps one way, jumps back, and sweeps again.",
            "Movement is counted in cylinders. The C-SCAN return jump IS counted in the total (and shown separately).",
            "SSTF ties go to the lower cylinder. A request at the head position costs zero movement.",
            "Direction only matters for SCAN and C-SCAN.",
            "This is a simulation: it does not control a real disk or its controller.",
        ])


def disk_simulator():
    c1, c2 = st.columns([1.3, 1])
    with c1:
        reqs_t = st.text_area("Request queue (cylinder numbers)", value="98 183 37 122 14 124 65 67", height=90, key="disk_reqs")
        r1, r2, r3 = st.columns(3)
        head = r1.number_input("Head position", min_value=0, max_value=disk.MAX_CYLINDER, value=53, step=1, key="disk_head")
        low = r2.number_input("Lowest cylinder", min_value=0, max_value=disk.MAX_CYLINDER, value=0, step=1, key="disk_low")
        high = r3.number_input("Highest cylinder", min_value=0, max_value=disk.MAX_CYLINDER, value=199, step=1, key="disk_high")
    with c2:
        algo = st.radio("Algorithm", disk.ALGORITHMS, horizontal=True, key="disk_algo")
        dirn = st.radio("Direction (SCAN / C-SCAN)", disk.DIRECTIONS, key="disk_dir", disabled=algo not in ("SCAN", "C-SCAN"))
    b1, b2, _ = st.columns([1, 1, 2])
    run = b1.button("Launch simulation", key="disk_run", type="primary")
    cmp_ = b2.button("Compare all algorithms", key="disk_cmp")
    if run or cmp_:
        lo, hi, hd = int(low), int(high), int(head)
        errs = disk.validate_range(lo, hi)
        reqs = []
        if not errs:
            errs += disk.validate_head(hd, lo, hi)
            reqs, e2 = disk.parse_requests(reqs_t, lo, hi)
            errs += e2
        if errs:
            show_errors(errs)
            st.session_state.pop("disk_out", None)
        else:
            d = "up" if dirn.startswith("Up") else "down"
            out = {"rid": next_rid()}
            out["cmp"] = disk.compare_all(hd, reqs, lo, hi, d) if cmp_ else None
            out["res"] = out["cmp"][algo] if cmp_ else disk.simulate(algo, hd, reqs, lo, hi, d)
            st.session_state["disk_out"] = out
            notify(game.record_simulation(profile(), "disk", compared=bool(cmp_)))
    out = st.session_state.get("disk_out")
    if not out:
        md(ui.callout("info", "Ready for launch", "Enter the head position, range and requests, then press Launch simulation."))
        return
    res = out["res"]
    c = st.columns(4)
    md(ui.stat_card("Total head movement", res["total"], "cylinders", ui.AMBER), c[0])
    md(ui.stat_card("Requests serviced", len(res["order"]), res["algorithm"], ui.CYAN), c[1])
    md(ui.stat_card("Return seek (C-SCAN)", res["return_seek"], "included in total", ui.PINK), c[2])
    md(ui.stat_card("Total without return", res["total_without_return"], "cylinders", ui.VIOLET), c[3])
    md(ui.section("Service order"))
    md(ui.chips_html([(str(r), "run") for r in res["order"]]))
    md(ui.section("Watch the head move"))

    def render(i):
        show_fig(ui.disk_fig(res, upto=i))
        if i:
            st.caption(f"Head moved {res['path'][i - 1]} to {res['path'][i]} ({res['moves'][i - 1]} cylinders). Total so far: {sum(res['moves'][:i])}")
        else:
            st.caption(f"Head starts at cylinder {res['path'][0]}")
    step_viewer("disk", out["rid"], list(range(len(res["path"]))), render, "Move")
    md(ui.table_html(["Move", "From", "To", "Distance"],
                     [[i + 1, res["path"][i], res["path"][i + 1], res["moves"][i]] for i in range(len(res["moves"]))]))
    if out.get("cmp"):
        md(ui.section("Algorithm comparison (same requests)"))
        names = list(out["cmp"])
        show_fig(ui.bars_fig(names, {"Total head movement": [out["cmp"][n]["total"] for n in names]}, "cylinders",
                             "Less movement is better (green = best)"))
        best = min(names, key=lambda n: out["cmp"][n]["total"])
        md(ui.table_html(["Algorithm", "Total movement"], [[n, out["cmp"][n]["total"]] for n in names], highlight=names.index(best)))


def disk_challenge():
    diff = difficulty_picker("disk")
    seed = get_seed("disk", diff)
    sid = game.scenario_id("disk", diff, seed)
    scn = game.disk_scenario(diff, seed)
    md(ui.callout("info", "Mission brief", f"The head is at cylinder {scn['head']} on a disk with cylinders {scn['low']}-{scn['high']}. "
                  "Choose the algorithm (and direction for SCAN / C-SCAN) that minimises total head movement."))
    md(ui.chips_html([(str(r), "") for r in scn["requests"]]))
    c1, c2 = st.columns([3, 2])
    algo = c1.radio("Your strategy", disk.ALGORITHMS, horizontal=True, key=f"disk_ch_algo_{diff}")
    dirn = c2.radio("Direction", ["up", "down"], horizontal=True, key=f"disk_ch_dir_{diff}", disabled=algo not in ("SCAN", "C-SCAN"))
    with st.expander("Need a hint?"):
        st.write("SSTF always chases the nearest request, SCAN/C-SCAN sweep to the end of the disk. Direction can change the total a lot.")
    if st.button("Submit strategy", key=f"disk_submit_{diff}", type="primary"):
        result = game.disk_evaluate(scn, diff, algo, dirn)
        rec = game.record_challenge(profile(), "disk", diff, sid, result["points"], result["stars"])
        st.session_state["results"][sid] = {"result": result, "rec": rec}
        notify(rec, result)
    saved = st.session_state["results"].get(sid)
    if saved:
        r, rec = saved["result"], saved["rec"]
        md(ui.reward_card(r, rec))
        md(ui.callout("ok" if r["stars"] == 3 else "warn", f"You chose {r['picked']}: total head movement {r['achieved']} cylinders",
                      f"Best possible: {r['best']} cylinders using {' or '.join(r['best_choices'])}."))
        show_fig(ui.disk_fig(r["result"]))
    challenge_footer("disk", diff, sid)


# ============================================================================ Mission 5: Monitoring
def take_snapshot():
    snap, errs = mon.get_snapshot()
    st.session_state["mon_snap"] = {"snap": snap, "errors": errs, "time": time.strftime("%H:%M:%S")}
    notify(game.record_simulation(profile(), "mon"))


def page_mon():
    module_header("mon", [("live", "Live read-only data"), ("game", "Challenge mode")])
    t_live, t_ch, t_learn = st.tabs(["Live monitor", "Challenge mode", "How it works"])
    with t_live:
        mon_live()
    with t_ch:
        mon_challenge()
    with t_learn:
        learn_card("Linux process and system monitoring in OSLab", [
            "This module shows REAL information about the machine OSLab is running on. It is not a simulation.",
            "It only runs three read-only commands: ps (processes), free -m (memory) and df -hP (disk usage). No shell, no sudo.",
            "OSLab cannot terminate processes, change priorities or modify the system. Sorting and limiting rows happen in Python.",
            "The STAT column shows the Linux process state (for example R running, S sleeping, Z zombie). These are reported by the Linux kernel, not produced by OSLab.",
            "Values are a snapshot taken when you press Refresh and differ from machine to machine.",
        ])


def mon_live():
    c1, c2 = st.columns([1, 4])
    if c1.button("Refresh snapshot", key="mon_refresh", type="primary") or "mon_snap" not in st.session_state:
        take_snapshot()
    data = st.session_state["mon_snap"]
    snap = data["snap"]
    md(f'<span class="kv">Snapshot taken at {ui.esc(data["time"])} &middot; read-only</span>', c2)
    for e in data["errors"]:
        md(ui.callout("warn", "Some information is unavailable", e))
    if not snap:
        md(ui.callout("bad", "No system information", "The ps, free and df commands could not be read. Run OSLab on Linux (Kali) to use this module."))
        return
    cols = st.columns(4)
    procs, memi, disks = snap.get("procs"), snap.get("mem"), snap.get("disks")
    if procs:
        md(ui.stat_card("Processes", len(procs), "from ps", ui.CYAN), cols[0])
    if memi:
        md(ui.stat_card("Memory used", f"{memi['mem']['used_pct']:.0f}%", f"{memi['mem']['used']} of {memi['mem']['total']} MiB", ui.VIOLET), cols[1])
        sw = memi["swap"]
        md(ui.stat_card("Swap used", f"{sw['used']} MiB", f"of {sw['total']} MiB", ui.PINK), cols[2])
    if disks:
        root = next((d for d in disks if d["mount"] == "/"), disks[0])
        md(ui.stat_card("Disk usage", f"{root['use_pct']}%", f"{root['mount']} ({root['size']})", ui.AMBER), cols[3])
    if memi:
        md(ui.section("Memory"))
        md(ui.progress_bar(memi["mem"]["used_pct"], ui.VIOLET))
        md(f'<span class="kv">Used {memi["mem"]["used"]} MiB &middot; available {memi["mem"]["available"]} MiB &middot; total {memi["mem"]["total"]} MiB</span>')
    if procs:
        md(ui.section("Running processes"))
        f1, f2, _ = st.columns([1, 1, 3])
        sort_by = f1.selectbox("Sort by", list(mon.SORT_OPTIONS), key="mon_sort")
        limit = f2.selectbox("Rows", [10, 15, 25, 50], index=1, key="mon_limit")
        top = mon.sort_processes(procs, sort_by, limit)
        md(ui.table_html(["PID", "PPID", "User", "State", "CPU %", "MEM %", "Command"],
                         [[p["pid"], p["ppid"], p["user"], f"{p['stat']} ({mon.STATE_MEANING.get(p['stat'][:1], 'other')})", p["cpu"], p["mem"], p["name"]] for p in top],
                         num_from=4))
        show_fig(ui.memory_bars_fig(mon.sort_processes(procs, "Memory %", 8)))
        md(ui.section("Process states (from the Linux STAT column)"))
        md(ui.chips_html([(f"{c} \u00b7 {mon.STATE_MEANING.get(c, 'other')} \u00b7 {n}", "run") for c, n in mon.state_counts(procs).items()]))
    if disks:
        md(ui.section("Filesystems"))
        rows = ""
        for d in disks:
            color = ui.RED if d["use_pct"] >= 90 else ui.AMBER if d["use_pct"] >= 70 else ui.GREEN
            rows += (f'<div style="margin:.5rem 0"><div style="display:flex;justify-content:space-between"><span>{ui.esc(d["mount"])} '
                     f'<span class="kv">{ui.esc(d["filesystem"])}</span></span><span class="kv">{ui.esc(d["used"])} used of {ui.esc(d["size"])} '
                     f'&middot; <b style="color:{color}">{d["use_pct"]}%</b></span></div>{ui.progress_bar(d["use_pct"], color)}</div>')
        md(ui.compact(f'<div class="stat">{rows}</div>'))


def mon_challenge():
    diff = difficulty_picker("mon")
    seed = get_seed("mon", diff)
    sid = game.scenario_id("mon", diff, seed)
    md(ui.callout("info", "Mission brief", "Scan the system, then answer questions about what the live ps / df data shows. "
                  "Use the snapshot tables below to find the answers."))
    games = st.session_state["mon_games"]
    if st.button("Start scan mission", key=f"mon_start_{diff}", type="primary"):
        snap, errs = mon.get_snapshot()
        games[sid] = {"snap": snap, "errors": errs, "questions": game.monitor_questions(snap, diff, seed)}
        st.session_state["results"].pop(sid, None)
        for k in [k for k in st.session_state if str(k).startswith(f"mon_q_{sid}")]:
            del st.session_state[k]
    g = games.get(sid)
    if not g:
        md(ui.callout("info", "Waiting for scan", "Press Start scan mission to take a fresh read-only snapshot and get your questions."))
        challenge_footer("mon", diff, sid)
        return
    if not g["questions"]:
        md(ui.callout("warn", "No questions available", "The system information could not be read, so this mission cannot run on this machine."))
        challenge_footer("mon", diff, sid)
        return
    snap = g["snap"]
    with st.expander("Snapshot data for this mission", expanded=True):
        if snap.get("procs"):
            top = mon.sort_processes(snap["procs"], "Memory %", 8)
            md(ui.table_html(["PID", "State", "MEM %", "Command"], [[p["pid"], p["stat"], p["mem"], p["name"]] for p in top], num_from=2))
            md("<span class='kv'>Process states in snapshot:</span>")
            md(ui.chips_html([(f"{c}: {n}", "") for c, n in mon.state_counts(snap["procs"]).items()]))
        if snap.get("disks") and diff == "Hard":
            md(ui.table_html(["Mount", "Use %"], [[d["mount"], d["use_pct"]] for d in snap["disks"]]))
    answers = {}
    for q in g["questions"]:
        answers[q["id"]] = st.radio(q["text"], q["options"], index=None, key=f"mon_q_{sid}_{q['id']}")
    if st.button("Submit answers", key=f"mon_submit_{diff}", type="primary"):
        if any(v is None for v in answers.values()):
            md(ui.callout("warn", "Answer every question first", "Select one option for each question."))
        else:
            result = game.monitor_evaluate(g["questions"], answers, diff)
            rec = game.record_challenge(profile(), "mon", diff, sid, result["points"], result["stars"])
            st.session_state["results"][sid] = {"result": result, "rec": rec}
            notify(rec, result)
    saved = st.session_state["results"].get(sid)
    if saved:
        r, rec = saved["result"], saved["rec"]
        md(ui.reward_card(r, rec))
        for text, given, answer, why in r["details"]:
            md(ui.callout("ok" if given == answer else "bad", f"{text}", f"Your answer: {given}. Correct: {answer}. {why}"))
    challenge_footer("mon", diff, sid)


# ============================================================================ Progress & Help
def page_progress():
    p = profile()
    md(ui.hero("Progress & Achievements", "Track your missions, stars and badges.", [("game", "Player stats")]))
    c = st.columns(5)
    md(ui.stat_card("Level", game.level_of(p["xp"]), game.rank_of(p["xp"]), ui.AMBER), c[0])
    md(ui.stat_card("XP", p["xp"], f"{game.XP_PER_LEVEL - p['xp'] % game.XP_PER_LEVEL} XP to next level", ui.CYAN), c[1])
    md(ui.stat_card("Stars", game.total_stars(p), "best per mission level", ui.PINK), c[2])
    md(ui.stat_card("Missions cleared", f"{game.completed_missions(p)}/15", "levels with 1+ star", ui.GREEN), c[3])
    md(ui.stat_card("Attempts", p["attempts"], f"best streak {p['best_streak']}", ui.VIOLET), c[4])
    md(ui.section("Mission board"))
    md(ui.mission_board(p))
    md(ui.section(f"Achievements ({len(p['achievements'])}/{len(game.ACHIEVEMENTS)})"))
    md(ui.achievements_grid(p))
    md(ui.section("Reset"))
    r1, r2 = st.columns([3, 1])
    sure = r1.checkbox("I understand this erases all progress for this session", key="reset_confirm")
    if r2.button("Reset progress", key="reset_btn", disabled=not sure):
        st.session_state["profile"] = game.new_profile()
        st.session_state["results"] = {}
        st.session_state["bank_games"] = {}
        st.session_state["mon_games"] = {}
        st.session_state["reset_confirm"] = False
        st.rerun()
    md('<span class="kv">Progress is kept for the current browser session only; refreshing the page starts a new session.</span>')


def page_help():
    md(ui.hero("Help & About", "What OSLab is, what it is not, and how the game works.", [("sim", "Simulator"), ("live", "Live monitor")]))
    md(ui.section("What OSLab is"))
    md(ui.callout("info", "An educational, user-space simulator", "OSLab teaches Operating Systems algorithms with visual simulations and game-style challenges. "
                  "It is NOT an operating system: it has no kernel, bootloader or drivers, and it never modifies the Linux kernel."))
    md(ui.table_html(["", "Simulated (Missions 1-4)", "Live (Mission 5)"],
                     [["Data", "Your inputs / generated scenarios", "Real output of ps, free, df"],
                      ["Algorithms", "Written in Python inside OSLab", "Managed by Linux, not controlled by OSLab"],
                      ["Effect on system", "None", "None (read-only)"]], num_from=1))
    md(ui.section("Game rules"))
    learn_card("Scoring", [
        "Each mission has three levels (Easy, Medium, Hard) with seeded scenarios; 'New scenario' gives a fresh one.",
        "Challenges are solved with the existing algorithms - no extra algorithms are added.",
        "Stars: 3 = optimal choice, 2 = close, 1 = solved/acceptable, 0 = missed. Points = closeness x level multiplier (1.0 / 1.5 / 2.0).",
        "XP is awarded for improving your best score on a scenario. 120 XP per level. Achievements unlock automatically.",
    ])
    md(ui.section("Technology"))
    md('<span class="kv">Python 3 &middot; Streamlit (dashboard) &middot; Matplotlib (charts) &middot; Linux commands ps, free, df. '
       'Run with <code>streamlit run main.py</code> on Kali Linux.</span>')


# ============================================================================ router
PAGES = {NAV[0]: page_home, NAV[1]: page_cpu, NAV[2]: page_mem, NAV[3]: page_dead, NAV[4]: page_disk,
         NAV[5]: page_mon, NAV[6]: page_progress, NAV[7]: page_help}


def main():
    init_state()
    st.markdown(f"<style>{ui.CSS}</style>", unsafe_allow_html=True)
    sidebar()
    try:
        PAGES[st.session_state["nav"]]()
    except Exception as exc:  # last-resort safety net: never show a raw traceback to the user
        if type(exc).__name__ in ("RerunException", "StopException", "RerunData"):
            raise
        md(ui.callout("bad", "Something went wrong", f"{type(exc).__name__}: {exc}. Please press the Mission Control menu item and try again."))


main()
