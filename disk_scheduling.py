"""Module 4 - Disk Scheduling simulation (FCFS, SSTF, SCAN, C-SCAN).

Conventions: head movement is measured in cylinders over the range [low, high].
SCAN travels to the END of the disk in the chosen direction, then reverses (only if
requests remain). C-SCAN travels to the end, jumps to the other end (the return seek IS
counted in the total, and also reported separately) and continues in the same direction.
SSTF ties go to the lower cylinder. A request at the head position costs zero movement.
"""
ALGORITHMS = ["FCFS", "SSTF", "SCAN", "C-SCAN"]
DIRECTIONS = ["Up (towards higher cylinders)", "Down (towards lower cylinders)"]
MAX_REQUESTS = 40
MAX_CYLINDER = 9999


def validate_range(low, high):
    errors = []
    for nm, v in (("lowest", low), ("highest", high)):
        if isinstance(v, bool) or not isinstance(v, int):
            errors.append(f"The {nm} cylinder must be a whole number.")
    if errors:
        return errors
    if low < 0:
        errors.append("The lowest cylinder cannot be negative.")
    if high <= low:
        errors.append("The highest cylinder must be greater than the lowest cylinder.")
    if high > MAX_CYLINDER:
        errors.append(f"The highest cylinder cannot exceed {MAX_CYLINDER}.")
    return errors


def parse_requests(text, low, high):
    tokens = (text or "").replace(",", " ").split()
    if not tokens:
        return [], ["Please enter at least one disk request, e.g. 98 183 37 122."]
    reqs, errors = [], []
    for tok in tokens:
        try:
            v = int(tok)
        except ValueError:
            errors.append(f"'{tok}' is not a whole number.")
            continue
        if v < low or v > high:
            errors.append(f"Request {v} is outside the cylinder range {low}-{high}.")
            continue
        reqs.append(v)
    if len(tokens) > MAX_REQUESTS:
        errors.append(f"A maximum of {MAX_REQUESTS} requests is supported (you entered {len(tokens)}).")
    return (reqs if not errors else []), errors


def validate_head(head, low, high):
    if isinstance(head, bool) or not isinstance(head, int):
        return ["The head position must be a whole number."]
    if not (low <= head <= high):
        return [f"The head position {head} is outside the cylinder range {low}-{high}."]
    return []


def _path_stats(path, jump_indices=()):
    moves = [abs(path[i + 1] - path[i]) for i in range(len(path) - 1)]
    jump = sum(moves[i] for i in jump_indices)
    return moves, sum(moves), jump


def simulate(algorithm, head, requests, low, high, direction="up"):
    """Return the head path, service order and total movement.

    direction: 'up' or 'down' (used by SCAN and C-SCAN only).
    """
    errs = validate_range(low, high) + validate_head(head, low, high)
    if errs:
        raise ValueError(errs[0])
    if not requests:
        raise ValueError("No disk requests to service.")
    if any(r < low or r > high for r in requests):
        raise ValueError("A request lies outside the cylinder range.")
    if direction not in ("up", "down"):
        raise ValueError("Direction must be 'up' or 'down'.")
    path, order, jumps = [head], [], []

    def visit(c, is_request=True):
        if path[-1] != c:
            path.append(c)
        if is_request:
            order.append(c)

    if algorithm == "FCFS":
        for r in requests:
            if path[-1] == r:
                order.append(r)
            else:
                visit(r)
    elif algorithm == "SSTF":
        pending, cur = list(requests), head
        while pending:
            nxt = min(pending, key=lambda r: (abs(r - cur), r))
            pending.remove(nxt)
            if cur == nxt:
                order.append(nxt)
            else:
                visit(nxt)
            cur = nxt
    elif algorithm in ("SCAN", "C-SCAN"):
        if direction == "up":
            first = sorted(r for r in requests if r >= head)
            second = sorted(r for r in requests if r < head)
            end, other_end = high, low
        else:
            first = sorted((r for r in requests if r <= head), reverse=True)
            second = sorted((r for r in requests if r > head), reverse=True)
            end, other_end = low, high
        for r in first:
            order.append(r) if path[-1] == r else visit(r)
        if path[-1] != end:
            path.append(end)
        if second:
            if algorithm == "SCAN":
                for r in (sorted(second, reverse=(direction == "up"))):
                    visit(r)
            else:
                jumps.append(len(path) - 1)
                path.append(other_end)
                for r in (sorted(second) if direction == "up" else sorted(second, reverse=True)):
                    order.append(r) if path[-1] == r else visit(r)
    else:
        raise ValueError(f"Unknown algorithm: {algorithm}")
    moves, total, jump = _path_stats(path, jumps)
    return {"algorithm": algorithm, "direction": direction if algorithm in ("SCAN", "C-SCAN") else None,
            "head": head, "low": low, "high": high, "requests": list(requests), "path": path, "order": order,
            "moves": moves, "jumps": list(jumps), "total": total, "return_seek": jump, "total_without_return": total - jump}


def compare_all(head, requests, low, high, direction="up"):
    return {a: simulate(a, head, requests, low, high, direction) for a in ALGORITHMS}
