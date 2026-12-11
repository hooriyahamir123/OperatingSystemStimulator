"""Presentation helpers for OSLab: theme (CSS), HTML components and Matplotlib charts.

Only HTML strings and Matplotlib figures are produced here, so the functions can be tested
without a running Streamlit server.
"""
import html as _html

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.patheffects as pe  # noqa: E402

import game_engine as game  # noqa: E402

BG, PANEL, CYAN, VIOLET, PINK, GREEN, RED, AMBER = "#070b17", "#0f1730", "#22d3ee", "#8b5cf6", "#f472b6", "#34d399", "#fb7185", "#fbbf24"
TEXT, MUTED = "#e6edf7", "#8b9bb8"
PALETTE = [CYAN, VIOLET, PINK, GREEN, AMBER, "#60a5fa", "#fb923c", "#a3e635", "#f87171", "#c084fc"]


matplotlib.rcParams.update({"text.color": "#e6edf7", "axes.titlecolor": "#e6edf7", "axes.labelcolor": "#8b9bb8",
                          "xtick.color": "#8b9bb8", "ytick.color": "#8b9bb8", "axes.edgecolor": "#2a3558"})


def esc(x):
    return _html.escape(str(x))


def compact(markup):
    """Streamlit's Markdown treats indented / blank-line separated HTML as code, so flatten it."""
    return "".join(line.strip() for line in markup.splitlines())


# ============================================================================= CSS
CSS = """
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@600;800&family=Inter:wght@400;500;600&display=swap');
:root{--bg:#070b17;--panel:#0f1730;--panel2:#141f3f;--cyan:#22d3ee;--violet:#8b5cf6;--pink:#f472b6;--green:#34d399;--red:#fb7185;--amber:#fbbf24;--text:#e6edf7;--muted:#8b9bb8;--line:rgba(139,155,184,.18)}
.stApp{background:radial-gradient(1200px 600px at 8% -10%,rgba(139,92,246,.22),transparent 60%),radial-gradient(900px 500px at 100% 0%,rgba(34,211,238,.16),transparent 55%),#070b17;color:var(--text);font-family:'Inter',system-ui,-apple-system,'Segoe UI',sans-serif}
[data-testid="stHeader"]{background:transparent}
.stDeployButton,[data-testid="stDeployButton"],[data-testid="stAppDeployButton"]{display:none!important}
.block-container{padding-top:1.4rem;padding-bottom:3rem;max-width:1240px}
h1,h2,h3,h4{font-family:'Orbitron','Inter',sans-serif!important;letter-spacing:.5px;color:var(--text)!important}
p,li,label,span{color:inherit}
[data-testid="stSidebar"]{background:linear-gradient(180deg,#0b1226 0%,#0a0f20 100%);border-right:1px solid var(--line)}
[data-testid="stSidebar"] label[data-baseweb="radio"]>div:first-child{display:none}
[data-testid="stSidebar"] div[role="radiogroup"]{gap:.25rem}
[data-testid="stSidebar"] div[role="radiogroup"] label{padding:.55rem .8rem;border-radius:10px;border:1px solid transparent;transition:all .18s ease;width:100%;cursor:pointer}
[data-testid="stSidebar"] div[role="radiogroup"] label:hover{background:rgba(34,211,238,.08);border-color:rgba(34,211,238,.25);transform:translateX(3px)}
[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked){background:linear-gradient(90deg,rgba(34,211,238,.18),rgba(139,92,246,.18));border-color:rgba(34,211,238,.45);box-shadow:0 0 18px rgba(34,211,238,.12)}
.stButton>button{width:100%;border-radius:12px;border:1px solid var(--line);background:rgba(20,31,63,.8);color:var(--text);font-weight:600;transition:all .18s ease;padding:.55rem 1rem}
.stButton>button:hover{transform:translateY(-2px);border-color:var(--cyan);color:#fff;box-shadow:0 8px 22px rgba(34,211,238,.18)}
.stButton>button[kind="primary"]{background:linear-gradient(135deg,#22d3ee,#8b5cf6);border:0;color:#04101f;font-weight:700;box-shadow:0 6px 24px rgba(139,92,246,.35)}
.stButton>button[kind="primary"]:hover{filter:brightness(1.1);color:#04101f;box-shadow:0 10px 30px rgba(34,211,238,.4)}
.stTabs [data-baseweb="tab-list"]{gap:.4rem;border-bottom:1px solid var(--line)}
.stTabs [data-baseweb="tab"]{background:transparent;border-radius:10px 10px 0 0;padding:.55rem 1.1rem;color:var(--muted);font-weight:600}
.stTabs [aria-selected="true"]{color:var(--cyan)!important;background:rgba(34,211,238,.08)}
.stTextArea textarea,.stTextInput input,.stNumberInput input{background:#0b1226!important;color:var(--text)!important;border:1px solid var(--line)!important;border-radius:10px!important;font-family:'Courier New',monospace}
.stTextArea textarea:focus,.stTextInput input:focus,.stNumberInput input:focus{border-color:var(--cyan)!important;box-shadow:0 0 0 2px rgba(34,211,238,.2)!important}
div[data-baseweb="select"]>div{background:#0b1226!important;border-color:var(--line)!important;border-radius:10px!important}
div[role="radiogroup"][aria-orientation="horizontal"] label,.stRadio>div[role="radiogroup"]:not([aria-orientation="vertical"]) label{background:rgba(20,31,63,.6);border:1px solid var(--line);border-radius:999px;padding:.25rem .9rem;margin-right:.3rem}
[data-testid="stExpander"]{border:1px solid var(--line);border-radius:12px;background:rgba(15,23,48,.6)}
@keyframes fadeUp{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}
@keyframes glow{0%,100%{box-shadow:0 0 0 rgba(34,211,238,0)}50%{box-shadow:0 0 28px rgba(34,211,238,.35)}}
@keyframes floaty{0%,100%{transform:translateY(0)}50%{transform:translateY(-6px)}}
@keyframes popIn{0%{transform:scale(.3) rotate(-25deg);opacity:0}70%{transform:scale(1.25) rotate(6deg)}100%{transform:scale(1) rotate(0);opacity:1}}
@keyframes shimmer{0%{background-position:0% 50%}100%{background-position:200% 50%}}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.45}}
@keyframes slideIn{from{opacity:0;transform:translateX(-18px)}to{opacity:1;transform:none}}
.hero{position:relative;padding:1.6rem 1.8rem;border-radius:22px;border:1px solid rgba(34,211,238,.28);background:linear-gradient(135deg,rgba(20,31,63,.92),rgba(15,23,48,.7));overflow:hidden;animation:fadeUp .6s ease both}
.hero:before{content:"";position:absolute;inset:-40% -10% auto auto;width:420px;height:420px;background:radial-gradient(circle,rgba(139,92,246,.35),transparent 65%);animation:floaty 6s ease-in-out infinite}
.hero .brand{font-family:'Orbitron',sans-serif;font-weight:800;font-size:2.6rem;line-height:1.1;background:linear-gradient(90deg,#22d3ee,#8b5cf6,#f472b6,#22d3ee);background-size:200% auto;-webkit-background-clip:text;background-clip:text;color:transparent;animation:shimmer 6s linear infinite}
.hero .tag{color:var(--muted);margin-top:.3rem;font-size:1.02rem;position:relative}
.pill{display:inline-block;padding:.18rem .7rem;border-radius:999px;font-size:.72rem;font-weight:700;letter-spacing:.8px;text-transform:uppercase;margin:.15rem .3rem .15rem 0;border:1px solid}
.pill.sim{color:var(--cyan);border-color:rgba(34,211,238,.5);background:rgba(34,211,238,.08)}
.pill.live{color:var(--green);border-color:rgba(52,211,153,.55);background:rgba(52,211,153,.1);animation:pulse 2s ease-in-out infinite}
.pill.game{color:var(--pink);border-color:rgba(244,114,182,.5);background:rgba(244,114,182,.08)}
.pill.easy{color:var(--green);border-color:rgba(52,211,153,.5)}.pill.medium{color:var(--amber);border-color:rgba(251,191,36,.5)}.pill.hard{color:var(--red);border-color:rgba(251,113,133,.5)}
.stat{background:linear-gradient(160deg,rgba(20,31,63,.9),rgba(15,23,48,.8));border:1px solid var(--line);border-radius:16px;padding:.9rem 1.1rem;animation:fadeUp .5s ease both;height:100%}
.stat .l{color:var(--muted);font-size:.74rem;text-transform:uppercase;letter-spacing:1px}
.stat .v{font-family:'Orbitron',sans-serif;font-size:1.65rem;font-weight:800;margin-top:.15rem}
.stat .s{color:var(--muted);font-size:.78rem;margin-top:.1rem}
.mcard{position:relative;border-radius:20px;padding:1.2rem 1.2rem 1rem;border:1px solid var(--line);background:linear-gradient(160deg,rgba(20,31,63,.95),rgba(11,18,38,.9));transition:all .25s ease;animation:fadeUp .6s ease both;min-height:236px;overflow:hidden}
.mcard:hover{transform:translateY(-6px);border-color:var(--accent);box-shadow:0 16px 40px rgba(0,0,0,.45),0 0 30px color-mix(in srgb,var(--accent) 30%,transparent)}
.mcard .ic{width:52px;height:52px;border-radius:14px;display:flex;align-items:center;justify-content:center;background:color-mix(in srgb,var(--accent) 16%,transparent);border:1px solid color-mix(in srgb,var(--accent) 45%,transparent);margin-bottom:.7rem}
.mcard .mt{font-size:.72rem;letter-spacing:1.6px;color:var(--accent);font-weight:700;text-transform:uppercase}
.mcard .tt{font-family:'Orbitron',sans-serif;font-size:1.12rem;font-weight:700;margin:.15rem 0 .35rem}
.mcard .ds{color:var(--muted);font-size:.86rem;line-height:1.4;min-height:58px}
.mcard .dr{display:flex;gap:.5rem;margin-top:.6rem;flex-wrap:wrap}
.mcard .dr span{font-size:.72rem;color:var(--muted)}
.star{display:inline-block;font-size:1.2rem;color:#2a3558}.star.on{color:var(--amber);text-shadow:0 0 12px rgba(251,191,36,.7);animation:popIn .55s ease both}
.star.sm{font-size:.85rem}
.ot{width:100%;border-collapse:separate;border-spacing:0;font-size:.88rem;border:1px solid var(--line);border-radius:12px;overflow:hidden;animation:fadeUp .4s ease both}
.ot th{background:rgba(34,211,238,.1);color:var(--cyan);text-transform:uppercase;font-size:.7rem;letter-spacing:1px;padding:.55rem .7rem;text-align:left}
.ot td{padding:.5rem .7rem;border-top:1px solid var(--line);color:var(--text)}
.ot tr:nth-child(even) td{background:rgba(255,255,255,.02)}.ot tr:hover td{background:rgba(34,211,238,.06)}
.ot td.num,.ot th.num{text-align:center}.ot tr.hl td{background:rgba(52,211,153,.12);color:#fff;font-weight:600}
.call{border-radius:14px;padding:.8rem 1rem;margin:.5rem 0;border:1px solid;animation:slideIn .4s ease both;font-size:.93rem;line-height:1.45}
.call b{display:block;margin-bottom:.1rem}
.call.info{background:rgba(34,211,238,.07);border-color:rgba(34,211,238,.35)}.call.ok{background:rgba(52,211,153,.09);border-color:rgba(52,211,153,.45)}
.call.warn{background:rgba(251,191,36,.08);border-color:rgba(251,191,36,.4)}.call.bad{background:rgba(251,113,133,.09);border-color:rgba(251,113,133,.45)}
.reward{border-radius:20px;padding:1.2rem 1.4rem;border:1px solid rgba(251,191,36,.5);background:linear-gradient(135deg,rgba(251,191,36,.12),rgba(139,92,246,.12));animation:fadeUp .5s ease both,glow 2.5s ease-in-out infinite;text-align:center}
.reward .big{font-family:'Orbitron',sans-serif;font-size:1.5rem;font-weight:800}
.chips{display:flex;flex-wrap:wrap;gap:.45rem;margin:.3rem 0}
.chip{padding:.35rem .8rem;border-radius:10px;font-weight:700;font-size:.9rem;border:1px solid var(--line);background:rgba(20,31,63,.9);animation:popIn .45s ease both}
.chip.ok{border-color:rgba(52,211,153,.6);color:var(--green);background:rgba(52,211,153,.1)}.chip.bad{border-color:rgba(251,113,133,.6);color:var(--red);background:rgba(251,113,133,.1)}
.chip.run{border-color:rgba(34,211,238,.7);color:var(--cyan);background:rgba(34,211,238,.12);box-shadow:0 0 16px rgba(34,211,238,.3)}.chip.wait{border-color:rgba(251,191,36,.5);color:var(--amber)}
.chip.off{color:var(--muted);opacity:.7}
.fbox{display:inline-flex;align-items:center;justify-content:center;width:62px;height:62px;border-radius:14px;margin:.25rem;font-family:'Orbitron',sans-serif;font-size:1.4rem;font-weight:800;border:2px solid var(--line);background:rgba(20,31,63,.9)}
.fbox.empty{color:#33406a;border-style:dashed}.fbox.fresh{border-color:var(--red);color:#fff;background:rgba(251,113,133,.2);animation:popIn .5s ease both}
.fbox.hitbox{border-color:var(--green);background:rgba(52,211,153,.18);animation:glow 1s ease}
.trace{border-collapse:separate;border-spacing:3px;font-size:.8rem;margin:.4rem 0}
.trace td,.trace th{min-width:26px;height:28px;text-align:center;border-radius:6px;background:rgba(20,31,63,.9);color:var(--text);padding:0 4px}
.trace th{background:transparent;color:var(--muted);font-weight:600;text-align:right;padding-right:8px}
.trace td.f{background:rgba(251,113,133,.22);color:#ffd6dc}.trace td.h{background:rgba(52,211,153,.2);color:#c9f7e5}.trace td.cur{outline:2px solid var(--cyan)}.trace td.e{color:#33406a}.trace td.dim{opacity:.18}
.pcard{border-radius:16px;padding:.9rem;border:1px solid rgba(139,92,246,.35);background:linear-gradient(160deg,rgba(139,92,246,.15),rgba(34,211,238,.07));margin-bottom:.6rem}
.pcard .lv{font-family:'Orbitron',sans-serif;font-size:1.25rem;font-weight:800}
.xpbar{height:9px;border-radius:99px;background:rgba(255,255,255,.08);overflow:hidden;margin:.4rem 0 .2rem}
.xpbar i{display:block;height:100%;border-radius:99px;background:linear-gradient(90deg,#22d3ee,#8b5cf6,#f472b6);background-size:200% auto;animation:shimmer 3s linear infinite}
.bar{height:11px;border-radius:99px;background:rgba(255,255,255,.08);overflow:hidden}.bar i{display:block;height:100%;border-radius:99px}
.ach{border-radius:16px;padding:.9rem 1rem;border:1px solid var(--line);background:rgba(15,23,48,.7);height:100%;transition:all .2s ease}
.ach.on{border-color:rgba(251,191,36,.55);background:linear-gradient(160deg,rgba(251,191,36,.12),rgba(15,23,48,.8));animation:fadeUp .5s ease both}
.ach.off{opacity:.45;filter:grayscale(.9)}.ach .at{font-weight:700;margin:.2rem 0 .1rem}.ach .ad{color:var(--muted);font-size:.8rem}
.sec{display:flex;align-items:center;gap:.6rem;margin:1.2rem 0 .5rem;font-family:'Orbitron',sans-serif;font-weight:700;font-size:1.05rem}
.sec:after{content:"";flex:1;height:1px;background:linear-gradient(90deg,var(--line),transparent)}
.kv{color:var(--muted);font-size:.84rem}
.legend{display:flex;gap:1rem;flex-wrap:wrap;color:var(--muted);font-size:.8rem;margin:.2rem 0 .6rem}.legend i{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:.35rem}
@media (max-width:900px){.hero .brand{font-size:1.8rem}}
"""

# ============================================================================= icons (inline SVG, no emoji fonts needed)
def _svg(inner, color):
    return (f'<svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.7" '
            f'stroke-linecap="round" stroke-linejoin="round">{inner}</svg>')


ICONS = {
    "cpu": lambda c: _svg('<rect x="6" y="6" width="12" height="12" rx="2"/><rect x="9.5" y="9.5" width="5" height="5"/><path d="M9 2v3M15 2v3M9 19v3M15 19v3M2 9h3M2 15h3M19 9h3M19 15h3"/>', c),
    "mem": lambda c: _svg('<rect x="3" y="7" width="18" height="10" rx="1.5"/><path d="M7 7v10M11 7v10M15 7v10M19 7v10M5 17v3M9 17v3M13 17v3M17 17v3"/>', c),
    "dead": lambda c: _svg('<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/><circle cx="12" cy="16" r="1.3"/>', c),
    "disk": lambda c: _svg('<circle cx="11" cy="12" r="8"/><circle cx="11" cy="12" r="2.2"/><path d="M19 4l-4.2 6.2"/><circle cx="19.5" cy="3.5" r="1.1"/>', c),
    "mon": lambda c: _svg('<rect x="2.5" y="4" width="19" height="13" rx="2"/><path d="M7 21h10M12 17v4M5.5 12.5l3-3 3 2 4-4 3 2"/>', c),
}
ACCENT = {"cpu": CYAN, "mem": VIOLET, "dead": PINK, "disk": AMBER, "mon": GREEN}
BLURB = {
    "cpu": "Pick the scheduling strategy that keeps every process waiting the least.",
    "mem": "Hunt page faults: hit the fault target with as few memory frames as possible.",
    "dead": "Crack the safe sequence - decide who can finish and avoid deadlock.",
    "disk": "Steer the disk head and find the path with the least movement.",
    "mon": "Read the live Linux system (ps, free, df) and answer scout questions.",
}


def module_icon(key, size_color=None):
    return ICONS[key](size_color or ACCENT[key])


# ============================================================================= HTML components
def hero(title, subtitle, pills=()):
    ps = "".join(f'<span class="pill {k}">{esc(t)}</span>' for k, t in pills)
    return compact(f'<div class="hero"><div class="brand">{esc(title)}</div><div class="tag">{esc(subtitle)}</div><div style="margin-top:.7rem;position:relative">{ps}</div></div>')


def stat_card(label, value, sub="", color=CYAN):
    return compact(f'<div class="stat"><div class="l">{esc(label)}</div><div class="v" style="color:{color}">{esc(value)}</div><div class="s">{esc(sub)}</div></div>')


def section(title):
    return f'<div class="sec">{esc(title)}</div>'


def callout(kind, title, text=""):
    return compact(f'<div class="call {kind}"><b>{esc(title)}</b>{esc(text)}</div>')


def stars_html(n, small=False):
    cls = "star sm" if small else "star"
    return "".join(f'<span class="{cls} {"on" if i < n else ""}" style="animation-delay:{i * 0.18:.2f}s">&#9733;</span>' for i in range(3))


def table_html(headers, rows, highlight=None, num_from=1):
    th = "".join(f'<th class="{"num" if i >= num_from else ""}">{esc(h)}</th>' for i, h in enumerate(headers))
    body = ""
    for r_i, row in enumerate(rows):
        tds = "".join(f'<td class="{"num" if i >= num_from else ""}">{esc(c)}</td>' for i, c in enumerate(row))
        body += f'<tr class="{"hl" if highlight == r_i else ""}">{tds}</tr>'
    return compact(f'<table class="ot"><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table>')


def chips_html(items):
    """items: list of (text, kind) with kind in ok/bad/run/wait/off/''."""
    return compact('<div class="chips">' + "".join(
        f'<span class="chip {k}" style="animation-delay:{i * 0.07:.2f}s">{esc(t)}</span>' for i, (t, k) in enumerate(items)) + "</div>")


def state_chips(states):
    kind = {"Running": "run", "Ready": "wait", "Terminated": "ok", "Not arrived": "off"}
    return chips_html([(f"{pid} \u00b7 {st}", kind.get(st, "")) for pid, st in states.items()])


def vector_html(label, vec, names=None):
    names = names or [chr(65 + i) for i in range(len(vec))]
    chips = "".join(f'<span class="chip run">{esc(n)} = {v}</span>' for n, v in zip(names, vec))
    return compact(f'<div class="kv">{esc(label)}</div><div class="chips">{chips}</div>')


def progress_bar(pct, color=CYAN):
    pct = max(0, min(100, pct))
    return compact(f'<div class="bar"><i style="width:{pct:.0f}%;background:linear-gradient(90deg,{color},{VIOLET})"></i></div>')


def legend(items):
    return compact('<div class="legend">' + "".join(f'<span><i style="background:{c}"></i>{esc(t)}</span>' for t, c in items) + "</div>")


def frames_now_html(step, n_frames):
    boxes = ""
    for j in range(n_frames):
        v = step["frames"][j]
        if v is None:
            boxes += '<span class="fbox empty">-</span>'
        elif not step["hit"] and j == step["slot"]:
            boxes += f'<span class="fbox fresh">{v}</span>'
        elif step["hit"] and j == step["slot"]:
            boxes += f'<span class="fbox hitbox">{v}</span>'
        else:
            boxes += f'<span class="fbox">{v}</span>'
    if step["hit"]:
        msg = callout("ok", f"Step {step['index'] + 1}: page {step['page']} is already in memory - HIT")
    elif step["evicted"] is None:
        msg = callout("bad", f"Step {step['index'] + 1}: page {step['page']} loaded into an empty frame - PAGE FAULT")
    else:
        msg = callout("bad", f"Step {step['index'] + 1}: page {step['page']} not in memory - PAGE FAULT",
                      f"Page {step['evicted']} was replaced.")
    return compact(f'<div>{boxes}</div>') + msg


def frames_trace_html(steps, n_frames, upto):
    head = "".join(f'<th style="text-align:center;padding:0">{s["page"]}</th>' for s in steps)
    rows = '<tr><th>Ref</th>' + "".join(
        f'<td class="{"dim" if i > upto else ""}{" cur" if i == upto else ""}">{s["page"]}</td>' for i, s in enumerate(steps)) + "</tr>"
    for j in range(n_frames):
        rows += f'<tr><th>Frame {j + 1}</th>'
        for i, s in enumerate(steps):
            v = s["frames"][j]
            cls = "dim" if i > upto else ("e" if v is None else ("f" if (not s["hit"] and s["slot"] == j) else "h" if (s["hit"] and s["slot"] == j) else ""))
            rows += f'<td class="{cls}">{"" if v is None else v}</td>'
        rows += "</tr>"
    rows += "<tr><th>Result</th>" + "".join(
        f'<td class="{"dim" if i > upto else ("h" if s["hit"] else "f")}">{"H" if s["hit"] else "F"}</td>' for i, s in enumerate(steps)) + "</tr>"
    return compact(f'<div style="overflow-x:auto"><table class="trace">{rows}</table></div>')


def player_card(profile, name="Operator"):
    xp = profile["xp"]
    lv = game.level_of(xp)
    pct = game.level_progress(xp) * 100
    return compact(f'<div class="pcard"><div class="kv">PLAYER</div><div class="lv">Level {lv}</div>'
                   f'<div style="color:{AMBER};font-weight:700;font-size:.85rem">{esc(game.rank_of(xp))}</div>'
                   f'<div class="xpbar"><i style="width:{pct:.0f}%"></i></div>'
                   f'<div class="kv">{xp % game.XP_PER_LEVEL} / {game.XP_PER_LEVEL} XP to next level &middot; {xp} XP total</div>'
                   f'<div style="margin-top:.35rem">{stars_html(min(3, game.total_stars(profile) // 5), True)}'
                   f'<span class="kv"> &nbsp;{game.total_stars(profile)} stars</span></div></div>')


def module_card(key, profile):
    info, acc = game.MODULES[key], ACCENT[key]
    stars = "".join(f'<span><span class="pill {d.lower()}" style="margin:0">{d[0]}</span> {stars_html(profile["stars"].get(f"{key}|{d}", 0), True)}</span>'
                    for d in game.DIFFICULTIES)
    live = '<span class="pill live" style="margin:0 0 0 .4rem">live</span>' if key == "mon" else ""
    return compact(f'<div class="mcard" style="--accent:{acc}"><div class="ic">{module_icon(key)}</div>'
                   f'<div class="mt">{esc(info["mission"])} &middot; {esc(info["codename"])}{live}</div>'
                   f'<div class="tt">{esc(info["title"])}</div><div class="ds">{esc(BLURB[key])}</div>'
                   f'<div class="dr">{stars}</div></div>')


def reward_card(result, rec, extra=""):
    gain = rec["xp_gain"]
    msg = "Perfect! Optimal choice." if result["stars"] == 3 else "Nice work!" if result["stars"] == 2 else "Mission complete." if result["stars"] == 1 else "Not quite - try again!"
    lvl = f'<div style="color:{PINK};font-weight:700;margin-top:.3rem">LEVEL UP! You are now level {rec["level"]}</div>' if rec.get("level_up") else ""
    return compact(f'<div class="reward"><div>{stars_html(result["stars"])}</div><div class="big">{esc(msg)}</div>'
                   f'<div style="margin-top:.2rem">Score <b>{result["points"]}</b> &nbsp;|&nbsp; <span style="color:{AMBER}">+{gain} XP</span></div>{lvl}{extra}</div>')


def achievements_grid(profile):
    cards = ""
    for aid, title, desc, _ in game.ACHIEVEMENTS:
        on = aid in profile["achievements"]
        mark = f'<span style="color:{AMBER}">&#9733; UNLOCKED</span>' if on else '<span class="kv">LOCKED</span>'
        cards += f'<div class="ach {"on" if on else "off"}"><div style="font-size:.7rem;letter-spacing:1px">{mark}</div><div class="at">{esc(title)}</div><div class="ad">{esc(desc)}</div></div>'
    return compact(f'<div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:.7rem">{cards}</div>')


def mission_board(profile):
    rows = []
    for key, info in game.MODULES.items():
        cells = [f'{info["mission"]}: {info["title"]}']
        for d in game.DIFFICULTIES:
            s = profile["stars"].get(f"{key}|{d}", 0)
            cells.append("\u2605" * s + "\u2606" * (3 - s))
        rows.append(cells)
    return table_html(["Mission", "Easy", "Medium", "Hard"], rows)


# ============================================================================= Matplotlib charts
def _style(fig, ax):
    fig.patch.set_facecolor(PANEL)
    ax.set_facecolor("#0b1226")
    for sp in ax.spines.values():
        sp.set_color("#2a3558")
    ax.tick_params(colors=MUTED, labelsize=8)
    ax.xaxis.label.set_color(MUTED)
    ax.yaxis.label.set_color(MUTED)
    ax.title.set_color(TEXT)


def gantt_fig(result, upto=None):
    gantt, total = result["gantt"], result["total_time"]
    pids = [r["pid"] for r in result["rows"]]
    color = {p: PALETTE[i % len(PALETTE)] for i, p in enumerate(pids)}
    t = total if upto is None else upto
    fig, ax = plt.subplots(figsize=(8.4, 1.9))
    _style(fig, ax)
    for label, s, e in gantt:
        if s >= t:
            continue
        end = min(e, t)
        if label == "Idle":
            ax.barh(0, end - s, left=s, height=0.62, color="#1b2547", edgecolor="#3a4670", hatch="//", linewidth=1)
            lbl = "Idle"
        else:
            ax.barh(0, end - s, left=s, height=0.62, color=color[label], edgecolor="#0b1226", linewidth=1.5)
            lbl = label
        if end - s >= max(1, total / 22):
            ax.text((s + end) / 2, 0, lbl, ha="center", va="center", color="#ffffff" if label != "Idle" else "#cbd5e1", fontsize=10,
                    fontweight="bold", path_effects=[pe.withStroke(linewidth=2.6, foreground="#04101f")])
    ticks = sorted({0, *[s for _, s, _ in gantt], total})
    ax.set_xticks(ticks)
    ax.set_xlim(0, max(total, 1))
    ax.set_ylim(-0.55, 0.55)
    ax.set_yticks([])
    if upto is not None and upto < total:
        ax.axvline(upto, color=CYAN, linestyle="--", linewidth=1.4)
    ax.set_title(f"Gantt chart - {result['algorithm']}" + (f" (q={result['quantum']})" if result.get("quantum") else ""), fontsize=10, loc="left")
    fig.tight_layout()
    return fig


def bars_fig(labels, series, ylabel, title, best="min"):
    fig, ax = plt.subplots(figsize=(8.4, 3.1))
    _style(fig, ax)
    k = len(series)
    width = 0.8 / k
    for i, (name, vals) in enumerate(series.items()):
        xs = [x + (i - (k - 1) / 2) * width for x in range(len(labels))]
        colors = [PALETTE[i]] * len(vals)
        if i == 0 and best:
            target = min(vals) if best == "min" else max(vals)
            colors = [GREEN if v == target else PALETTE[i] for v in vals]
        bars = ax.bar(xs, vals, width=width * 0.92, color=colors, edgecolor="#0b1226", label=name)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, b.get_height(), f"{v:.2f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v),
                    ha="center", va="bottom", color="#ffffff", fontsize=9, fontweight="bold")
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, color=TEXT, fontsize=9)
    ax.set_ylabel(ylabel)
    ax.set_title(title, fontsize=10, loc="left")
    ax.set_ylim(0, max(max(v) for v in series.values()) * 1.2 + 0.5)
    if k > 1:
        ax.legend(facecolor="#0b1226", edgecolor="#2a3558", labelcolor=TEXT, fontsize=8)
    fig.tight_layout()
    return fig


def faults_fig(results):
    fig, ax = plt.subplots(figsize=(8.4, 2.9))
    _style(fig, ax)
    for i, (name, r) in enumerate(results.items()):
        xs = list(range(1, len(r["steps"]) + 1))
        ax.plot(xs, [s["faults_so_far"] for s in r["steps"]], marker="o", markersize=3, linewidth=2, color=PALETTE[i], label=f"{name} ({r['faults']})")
    ax.set_xlabel("Page reference number")
    ax.set_ylabel("Cumulative faults")
    ax.set_title("Page faults over time", fontsize=10, loc="left")
    ax.grid(color="#1b2547", linewidth=0.6)
    ax.legend(facecolor="#0b1226", edgecolor="#2a3558", labelcolor=TEXT, fontsize=8)
    fig.tight_layout()
    return fig


def disk_fig(result, upto=None):
    path, low, high = result["path"], result["low"], result["high"]
    k = len(path) - 1 if upto is None else max(0, min(upto, len(path) - 1))
    fig, ax = plt.subplots(figsize=(8.4, 3.6))
    _style(fig, ax)
    for r in set(result["requests"]):
        ax.axvline(r, color="#2a3558", linewidth=0.8, linestyle=":")
    ax.axvline(low, color=MUTED, linewidth=1)
    ax.axvline(high, color=MUTED, linewidth=1)
    jumps = set(result.get("jumps", []))
    for i in range(k):
        dashed = i in jumps
        ax.plot([path[i], path[i + 1]], [i, i + 1], color=PINK if dashed else CYAN, linewidth=2.2, linestyle="--" if dashed else "-", alpha=0.95)
    ax.scatter(path[:k + 1], list(range(k + 1)), s=26, color=VIOLET, zorder=3)
    if len(path) <= 16:
        for i in range(k + 1):
            ax.annotate(str(path[i]), (path[i], i), textcoords="offset points", xytext=(6, -3), color=TEXT, fontsize=8)
    ax.scatter([path[k]], [k], s=150, color=AMBER, edgecolor="#fff", linewidth=1.5, zorder=4, marker="D")
    ax.set_ylim(len(path) - 0.5, -0.8)
    pad = (high - low) * 0.04
    ax.set_xlim(low - pad, high + pad)
    ax.set_xlabel("Cylinder")
    ax.set_ylabel("Step")
    ax.set_title(f"Head movement - {result['algorithm']}" + (f" ({result['direction']})" if result.get("direction") else ""), fontsize=10, loc="left")
    fig.tight_layout()
    return fig


def memory_bars_fig(proc_rows):
    """Horizontal bars of the top processes by memory (live monitoring)."""
    names = [r["name"][:18] + f" ({r['pid']})" for r in proc_rows][::-1]
    vals = [r["mem"] for r in proc_rows][::-1]
    fig, ax = plt.subplots(figsize=(8.4, 0.38 * max(len(vals), 3) + 0.9))
    _style(fig, ax)
    ax.barh(names, vals, color=GREEN, edgecolor="#0b1226")
    for i, v in enumerate(vals):
        ax.text(v, i, f" {v}%", va="center", color=TEXT, fontsize=8)
    ax.set_xlabel("% of memory")
    ax.set_title("Top processes by memory (live ps snapshot)", fontsize=10, loc="left")
    ax.set_xlim(0, max(vals + [0.1]) * 1.18)
    fig.tight_layout()
    return fig
