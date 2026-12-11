"""Module 3 - Deadlock AVOIDANCE and safety analysis (Banker's safety algorithm).

Banker's Algorithm is a deadlock-avoidance technique: it decides whether a system state
is SAFE. A safe state cannot lead to deadlock; an unsafe state does not mean a deadlock
has already happened, only that one is possible. This module does NOT detect deadlocks.

The safety algorithm scans P0, P1, ... in repeated forward passes and takes the first
process whose Need fits in Work (so other valid safe sequences may exist).
"""
MAX_PROCESSES = 10
MAX_RESOURCES = 5


def parse_matrix(text, name):
    """Parse a whitespace/comma separated integer matrix. Returns (matrix, errors)."""
    lines = [ln for ln in (text or "").splitlines() if ln.strip()]
    if not lines:
        return [], [f"{name} matrix is empty."]
    matrix, errors = [], []
    for n, line in enumerate(lines, start=1):
        try:
            row = [int(x) for x in line.replace(",", " ").split()]
        except ValueError:
            errors.append(f"{name} matrix, row {n}: all entries must be whole numbers.")
            continue
        if any(v < 0 for v in row):
            errors.append(f"{name} matrix, row {n}: negative values are not allowed.")
            continue
        matrix.append(row)
    return (matrix if not errors else []), errors


def parse_vector(text, name):
    m, errors = parse_matrix(text, name)
    if errors:
        return [], errors
    if len(m) != 1:
        return [], [f"{name} must be a single row of numbers."]
    return m[0], []


def validate_system(alloc, maxm, avail):
    errors = []
    if not alloc or not maxm or not avail:
        return ["Allocation, Maximum and Available must all be provided."]
    n, m = len(alloc), len(avail)
    if len(maxm) != n:
        errors.append(f"Allocation has {n} rows but Maximum has {len(maxm)} rows.")
    if any(len(r) != m for r in alloc):
        errors.append(f"Every Allocation row must have {m} entries (one per resource type in Available).")
    if any(len(r) != m for r in maxm):
        errors.append(f"Every Maximum row must have {m} entries (one per resource type in Available).")
    if n > MAX_PROCESSES or m > MAX_RESOURCES:
        errors.append(f"At most {MAX_PROCESSES} processes and {MAX_RESOURCES} resource types are supported.")
    if errors:
        return errors
    for i in range(n):
        for j in range(m):
            if alloc[i][j] > maxm[i][j]:
                errors.append(f"P{i}: Allocation of {resource_name(j)} ({alloc[i][j]}) is greater than its Maximum ({maxm[i][j]}).")
    return errors


def resource_name(j):
    return chr(ord("A") + j)


def compute_need(alloc, maxm):
    return [[maxm[i][j] - alloc[i][j] for j in range(len(maxm[i]))] for i in range(len(maxm))]


def fits(need_row, work):
    return all(need_row[j] <= work[j] for j in range(len(work)))


def safety_analysis(alloc, maxm, avail):
    """Run the safety algorithm. Raises ValueError for invalid systems."""
    errs = validate_system(alloc, maxm, avail)
    if errs:
        raise ValueError(errs[0])
    n = len(alloc)
    need = compute_need(alloc, maxm)
    work, finished, sequence, steps = list(avail), [False] * n, [], []
    progress = True
    while progress and not all(finished):
        progress = False
        for i in range(n):
            if finished[i]:
                continue
            ok = fits(need[i], work)
            before = list(work)
            if ok:
                work = [work[j] + alloc[i][j] for j in range(len(work))]
                finished[i] = True
                sequence.append(i)
                progress = True
            steps.append({"step": len(steps) + 1, "process": i, "need": list(need[i]), "work_before": before,
                          "can_finish": ok, "work_after": list(work) if ok else None})
    return {"need": need, "safe": all(finished), "sequence": sequence, "steps": steps,
            "stuck": [i for i in range(n) if not finished[i]], "final_work": work}
