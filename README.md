# OSLab - Interactive Operating System Simulator (gamified edition)

An **educational, user-space simulator** that teaches Operating Systems algorithms through
visual simulations and game-style missions. It is **not** an operating system: it has no
kernel, bootloader or drivers and never modifies Linux.

| Mission | Module | What it does |
|---|---|---|
| 1 | CPU Scheduling | FCFS, SJF (non-preemptive), Priority (non-preemptive), Round Robin; Gantt chart, CT/TAT/WT, averages, simulated process states |
| 2 | Memory Management | FIFO, LRU, Optimal page replacement; frame-by-frame animation, hits/faults |
| 3 | Deadlock Avoidance | Banker's safety algorithm: Need matrix, SAFE/UNSAFE, safe sequence (avoidance, **not** detection) |
| 4 | Disk Scheduling | FCFS, SSTF, SCAN, C-SCAN; head path animation, total head movement |
| 5 | Linux Monitoring | **Live, read-only** `ps`, `free -m`, `df -hP` |

Missions 1-4 are simulations; Mission 5 only *reads* the real system.

## Game features
* **Mission Control** dashboard with player level, rank, XP and stars
* **Simulator** tab (free play, animated Play/step viewer, algorithm comparison) and **Challenge** tab in every mission
* **Easy / Medium / Hard** levels (bigger, trickier scenarios; scoring x1 / x1.5 / x2) - no new algorithms are added
* Challenges: best CPU strategy, hit the page-fault target with the fewest frames, build a safe sequence by hand,
  steer the disk head, answer questions about the live system
* Stars, points, XP, levels, 13 achievements, mission board and instant feedback
* Progress is kept for the current browser session only (no database)

## Run on Kali Linux (proposed steps)
```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip
cd oslab
python3 -m venv .venv
cd oslab
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
streamlit run main.py
python -m pip install -r requirements.txt
streamlit run main.py
```
Open the address Streamlit prints (normally http://localhost:8501).

## Project structure
```
main.py                # Streamlit app: all pages and navigation
cpu_scheduling.py      # Module 1 (simulation)
memory_management.py   # Module 2 (simulation)
deadlock.py            # Module 3 (Banker's safety algorithm)
disk_scheduling.py     # Module 4 (simulation)
process_monitoring.py  # Module 5 (live, read-only ps / free / df)
game_engine.py         # scenarios, scoring, XP, levels, achievements
ui.py                  # theme (CSS), HTML components, Matplotlib charts
tests/                 # unittest suite
.streamlit/config.toml # dark theme + local-only server
```

## Tests
```bash
python -m unittest discover -s tests -t .
```
Covers the sample cases (e.g. FCFS 5.75 / 11.25, page faults 15 / 12 / 9, safe sequence
P1 P3 P4 P0 P2, disk totals 640 / 236 / 331 / 382), invalid and edge inputs, the game rules
and a smoke test of every page. If Streamlit is installed, the smoke test uses Streamlit's
own `AppTest`.

## Conventions (also shown in the app)
Ties: earlier arrival, then input order. Priority: smaller number = higher priority.
Round Robin: an arriving process is queued before the pre-empted one. SCAN/C-SCAN go to the
disk end; the C-SCAN return jump is counted (and shown separately). SSTF ties: lower cylinder.
Optimal ties: page loaded earliest. Banker's: repeated forward passes over P0, P1, ...
