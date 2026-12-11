"""Module 5 - Linux Process and System Monitoring (LIVE, READ-ONLY).

Unlike modules 1-4 this module does not simulate anything: it reads real information from
the running Linux system using exactly three read-only commands: ps, free and df.
It never terminates processes, never changes settings and never uses a shell or sudo.
User choices (sort column, row count) are applied in Python, so no user text is ever
placed on a command line.
"""
import subprocess

# The ONLY commands this module may run (fixed argument lists, no shell).
COMMANDS = {
    "ps": ["ps", "-eo", "pid,ppid,user,stat,pcpu,pmem,comm"],
    "free": ["free", "-m"],
    "df": ["df", "-hP"],
}
TIMEOUT_SECONDS = 5
SORT_OPTIONS = {"CPU %": "cpu", "Memory %": "mem", "PID": "pid"}

STATE_MEANING = {
    "R": "Running / runnable", "S": "Sleeping (interruptible)", "D": "Uninterruptible sleep",
    "T": "Stopped", "Z": "Zombie", "I": "Idle kernel thread", "t": "Tracing stop", "X": "Dead",
}


class MonitorError(Exception):
    """Raised when a read-only command cannot be run or parsed."""


def run_command(key):
    """Run one of the whitelisted commands and return its text output."""
    if key not in COMMANDS:
        raise MonitorError(f"Command '{key}' is not allowed.")
    try:
        done = subprocess.run(COMMANDS[key], capture_output=True, text=True,
                              timeout=TIMEOUT_SECONDS, check=False)
    except FileNotFoundError:
        raise MonitorError(f"The '{COMMANDS[key][0]}' command is not available on this system.")
    except subprocess.TimeoutExpired:
        raise MonitorError(f"The '{COMMANDS[key][0]}' command timed out.")
    except OSError as exc:
        raise MonitorError(f"Could not run '{COMMANDS[key][0]}': {exc}")
    if done.returncode != 0 or not done.stdout.strip():
        raise MonitorError(f"The '{COMMANDS[key][0]}' command returned no usable output.")
    return done.stdout


def parse_ps(text):
    lines = text.strip().splitlines()
    procs = []
    for line in lines[1:]:
        parts = line.split(None, 6)          # command name is last and may contain spaces
        if len(parts) < 7:
            continue
        try:
            procs.append({"pid": int(parts[0]), "ppid": int(parts[1]), "user": parts[2], "stat": parts[3],
                          "cpu": float(parts[4]), "mem": float(parts[5]), "name": parts[6].strip()})
        except ValueError:
            continue
    if not procs:
        raise MonitorError("No process information could be read.")
    return procs


def parse_free(text):
    info = {}
    for line in text.strip().splitlines():
        parts = line.split()
        if not parts:
            continue
        if parts[0].startswith("Mem:") and len(parts) >= 4:
            vals = [int(x) for x in parts[1:] if x.lstrip("-").isdigit()]
            info["mem"] = {"total": vals[0], "used": vals[1], "free": vals[2],
                           "available": vals[-1] if len(vals) >= 6 else vals[2]}
        elif parts[0].startswith("Swap:") and len(parts) >= 4:
            vals = [int(x) for x in parts[1:4] if x.isdigit()]
            if len(vals) == 3:
                info["swap"] = {"total": vals[0], "used": vals[1], "free": vals[2]}
    if "mem" not in info:
        raise MonitorError("Memory information could not be read.")
    info["swap"] = info.get("swap", {"total": 0, "used": 0, "free": 0})
    t = info["mem"]["total"] or 1
    info["mem"]["used_pct"] = info["mem"]["used"] / t * 100
    return info


def parse_df(text):
    disks = []
    for line in text.strip().splitlines()[1:]:
        parts = line.split(None, 5)
        if len(parts) < 6 or not parts[4].endswith("%"):
            continue
        try:
            pct = int(parts[4].rstrip("%"))
        except ValueError:
            continue
        disks.append({"filesystem": parts[0], "size": parts[1], "used": parts[2], "avail": parts[3],
                      "use_pct": pct, "mount": parts[5]})
    if not disks:
        raise MonitorError("Disk information could not be read.")
    return disks


def get_snapshot():
    """Read processes, memory and disks. Returns (snapshot, errors)."""
    snap, errors = {}, []
    for key, parser, name in (("ps", parse_ps, "procs"), ("free", parse_free, "mem"), ("df", parse_df, "disks")):
        try:
            snap[name] = parser(run_command(key))
        except MonitorError as exc:
            errors.append(str(exc))
    return snap, errors


def sort_processes(procs, sort_label="CPU %", limit=15):
    field = SORT_OPTIONS.get(sort_label, "cpu")
    rev = field != "pid"
    return sorted(procs, key=lambda p: (p[field], -p["pid"]), reverse=rev)[:max(1, int(limit))]


def state_counts(procs):
    """Count processes by the first letter of their Linux STAT code."""
    counts = {}
    for p in procs:
        code = p["stat"][:1]
        counts[code] = counts.get(code, 0) + 1
    return dict(sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])))
