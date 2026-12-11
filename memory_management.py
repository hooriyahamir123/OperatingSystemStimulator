"""Module 2 - Memory Management: page replacement simulation (FIFO, LRU, Optimal).

Conventions: frames start empty and are filled in order; FIFO evicts the page loaded
first; LRU evicts the least recently used page; Optimal evicts the page used farthest in
the future (ties: the page loaded earliest). Optimal needs the future reference string,
so it is a benchmark, not something a real OS can implement.
"""

ALGORITHMS = ["FIFO", "LRU", "Optimal"]
MAX_REFS = 50
MAX_FRAMES = 10


def parse_reference_string(text):
    """Return (pages, errors) for a comma/space separated reference string."""
    tokens = (text or "").replace(",", " ").split()
    if not tokens:
        return [], ["Please enter a page reference string, e.g. 7 0 1 2 0 3 0 4."]
    pages, errors = [], []
    for tok in tokens:
        try:
            v = int(tok)
        except ValueError:
            errors.append(f"'{tok}' is not a whole number.")
            continue
        if v < 0:
            errors.append(f"Page number {v} is negative; pages must be 0 or higher.")
            continue
        pages.append(v)
    if len(tokens) > MAX_REFS:
        errors.append(f"A maximum of {MAX_REFS} references is supported (you entered {len(tokens)}).")
    return (pages if not errors else []), errors


def validate_frames(n):
    if isinstance(n, bool) or not isinstance(n, int) or not (1 <= n <= MAX_FRAMES):
        return [f"Number of frames must be a whole number between 1 and {MAX_FRAMES}."]
    return []


def simulate(algorithm, refs, frames):
    """Return {'steps': [...], 'faults', 'hits', ...}. Each step lists the frame slots."""
    if algorithm not in ALGORITHMS:
        raise ValueError(f"Unknown algorithm: {algorithm}")
    errs = validate_frames(frames)
    if errs or not refs:
        raise ValueError(errs[0] if errs else "Empty reference string.")
    slots = [None] * frames
    last_use, loaded_at, pointer = {}, {}, 0
    steps, faults = [], 0
    for i, page in enumerate(refs):
        hit = page in slots
        evicted, slot = None, slots.index(page) if hit else None
        if hit:
            last_use[page] = i
        else:
            faults += 1
            if None in slots:
                slot = slots.index(None)
            elif algorithm == "FIFO":
                slot = pointer
                pointer = (pointer + 1) % frames
            elif algorithm == "LRU":
                slot = min(range(frames), key=lambda j: last_use[slots[j]])
            else:
                def next_use(pg):
                    try:
                        return refs.index(pg, i + 1)
                    except ValueError:
                        return float("inf")
                slot = max(range(frames), key=lambda j: (next_use(slots[j]), -loaded_at[slots[j]]))
            evicted = slots[slot]
            slots[slot] = page
            last_use[page] = i
            loaded_at[page] = i
        steps.append({"index": i, "page": page, "frames": list(slots), "hit": hit,
                      "evicted": evicted, "slot": slot, "faults_so_far": faults})
    n = len(refs)
    return {"algorithm": algorithm, "frames": frames, "steps": steps, "faults": faults,
            "hits": n - faults, "hit_ratio": (n - faults) / n * 100, "fault_ratio": faults / n * 100}


def compare_all(refs, frames):
    return {a: simulate(a, refs, frames) for a in ALGORITHMS}
