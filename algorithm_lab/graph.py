"""Small synthetic A7 and A8 experiments. Counters describe these runs only."""

from collections import Counter, deque


def _fields(value, *names):
    if type(value) is not dict or value.keys() != set(names):
        raise ValueError("Expected exactly " + ", ".join(names))


def _integer(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"Expected an integer from {low} through {high}")


def _array(value, limit):
    if type(value) is not list or len(value) > limit:
        raise ValueError(f"Expected an array with at most {limit} entries")


def _choice(value, *choices):
    if type(value) is not str or value not in choices:
        raise ValueError("Expected one of " + ", ".join(choices))


def _result(operation, preconditions, status="observed"):
    return {
        "operation": operation,
        "status": status,
        "preconditions": preconditions,
        "withheld": ["general bound", "elapsed time", "universal ranking", "qualification"],
    }


class _Log:
    """Every counted event has unit weight. The remaining fields describe operands."""

    def __init__(self, names):
        self.events = []
        self.counts = dict.fromkeys(names.split(), 0)

    def add(self, name, *args):
        self.counts[name] += 1
        self.events.append([name, *args])


def _validate_graph(p):
    _fields(p, "vertices", "edges", "directed", "representation", "algorithm", "starts", "scope")
    n = p["vertices"]
    _integer(n, 0, 32)
    if type(p["directed"]) is not bool:
        raise ValueError("Direction must be boolean")
    _choice(p["representation"], "list", "matrix")
    _choice(p["algorithm"], "bfs-enqueue", "bfs-removal", "dfs-recursive", "dfs-stack")
    _choice(p["scope"], "reachable", "all")
    _array(p["edges"], 256)
    _array(p["starts"], 64)
    for edge in p["edges"]:
        _array(edge, 2)
        if len(edge) != 2:
            raise ValueError("An edge needs two endpoint IDs")
        for endpoint in edge:
            _integer(endpoint, 0, n - 1)
    for start in p["starts"]:
        _integer(start, 0, n - 1)


def _build(p, log):
    n = p["vertices"]
    matrix = p["representation"] == "matrix"
    rows = []
    for u in range(n):
        log.add("row_init", u)
        rows.append([])
        if matrix:
            for v in range(n):
                rows[u].append(0)
                log.add("cell_init", u, v)

    def add_arc(u, v):
        row = rows[u]
        if matrix:
            row[v] += 1
        else:
            i = len(row)
            row.append(None)
            while i:
                log.add("list_compare", u, row[i - 1], v)
                if row[i - 1] <= v:
                    break
                row[i] = row[i - 1]
                log.add("list_shift", u, i - 1, i)
                i -= 1
            row[i] = v
        log.add("arc_write", u, v)

    for u, v in p["edges"]:
        add_arc(u, v)
        if not p["directed"] and u != v:
            add_arc(v, u)
    return rows


def traverse(p):
    """Expand an ordered forest with one visited array for the whole run."""
    _validate_graph(p)
    setup = _Log("row_init cell_init list_compare list_shift arc_write")
    rows = _build(p, setup)
    n = len(rows)
    algorithm = p["algorithm"]
    matrix = p["representation"] == "matrix"
    run = _Log("visited_init root_try cell arc seen_check mark push pop stale visit finish")
    seen = []
    for vertex in range(n):
        seen.append(False)
        run.add("visited_init", vertex)
    parents = [None] * n
    depth = [None] * n
    roots, order, finished = [], [], []
    peak = 0

    def neighbors(u):
        for j, entry in enumerate(rows[u]):
            if matrix:
                run.add("cell", u, j, entry)
                for _ in range(entry):
                    run.add("arc", u, j)
                    yield j
            else:
                run.add("arc", u, entry)
                yield entry

    def marked(v):
        run.add("seen_check", v, seen[v])
        return seen[v]

    def mark(v, parent):
        seen[v] = True
        parents[v] = parent
        depth[v] = 0 if parent is None else depth[parent] + 1
        if parent is None:
            roots.append(v)
        run.add("mark", v, parent, depth[v])

    def visit(v):
        order.append(v)
        run.add("visit", v)

    def finish(v):
        finished.append(v)
        run.add("finish", v)

    def push(v, size):
        nonlocal peak
        peak = max(peak, size)
        run.add("push", v, size)

    def breadth(starts):
        queue = deque()
        early = algorithm == "bfs-enqueue"

        def schedule(v, parent):
            if marked(v):
                return
            if early:
                mark(v, parent)
            queue.append((v, parent))
            push(v, len(queue))

        for v in starts:
            run.add("root_try", v)
            schedule(v, None)
        while queue:
            v, parent = queue.popleft()
            run.add("pop", v, len(queue))
            if not early:
                if marked(v):
                    run.add("stale", v)
                    continue
                mark(v, parent)
            visit(v)
            for w in neighbors(v):
                schedule(w, v)
            finish(v)

    def recursive(v, parent):
        mark(v, parent)
        push(v, depth[v] + 1)
        visit(v)
        for w in neighbors(v):
            if not marked(w):
                recursive(w, v)
        finish(v)
        run.add("pop", v, depth[v])

    def stack(root):
        frames = []

        def enter(v, parent):
            mark(v, parent)
            frames.append((v, neighbors(v)))
            push(v, len(frames))
            visit(v)

        enter(root, None)
        while frames:
            v, remaining = frames[-1]
            w = next(remaining, None)
            if w is None:
                finish(v)
                frames.pop()
                run.add("pop", v, len(frames))
            elif not marked(w):
                enter(w, v)

    def search(starts):
        if algorithm.startswith("bfs"):
            breadth(starts)
        else:
            for v in starts:
                run.add("root_try", v)
                if not marked(v):
                    if algorithm == "dfs-stack":
                        stack(v)
                    else:
                        recursive(v, None)

    search(p["starts"])
    if p["scope"] == "all":
        for v in range(n):
            search([v])
    result = _result("traverse", {
        "directed": p["directed"], "representation": p["representation"],
        "algorithm": algorithm, "starts": p["starts"].copy(), "scope": p["scope"],
        "neighbors": "ascending with multiplicity", "loop_arcs": 1,
    })
    result["withheld"].extend(["cycle classification", "strong or weak component labels"])
    result.update(
        order=order, finished=finished, parents=parents, depth=depth, roots=roots,
        visited=seen, storage={"rows": n, "entries": sum(map(len, rows))},
        workspace={"visited_slots": n, "peak_frontier": peak},
        output={"visit_slots": len(order), "finish_slots": len(finished),
                "root_slots": len(roots), "parent_slots": n, "depth_slots": n},
        counts={"setup": setup.counts, "traverse": run.counts},
        trace={"setup": setup.events, "traverse": run.events},
    )
    return result


_EDIT = ("insert", "delete", "replace")
_COUNTERS = "compare index_write index_shift value_write value_shift value_delete invalidate output"


def _validate_workload(p):
    _fields(p, "values", "mutable", "steps")
    if type(p["mutable"]) is not bool:
        raise ValueError("Mutation policy must be boolean")
    _array(p["values"], 32)
    _array(p["steps"], 32)
    size = len(p["values"])
    for key in p["values"]:
        _integer(key, -1_000_000, 1_000_000)
    for step in p["steps"]:
        if type(step) is not dict:
            raise ValueError("Each step must be an object")
        op = step.get("op")
        _choice(op, "find", "predecessor", "ordered", *_EDIT)
        fields = ["op"]
        if op in _EDIT:
            fields.append("index")
            _integer(step.get("index"), 0, size if op == "insert" else size - 1)
            size += (op == "insert") - (op == "delete")
            _integer(size, 0, 32)
        if op not in ("ordered", "delete"):
            fields.append("key")
            _integer(step.get("key"), -1_000_000, 1_000_000)
        _fields(step, *fields)


def _build_index(values, log):
    order = []
    for i, key in enumerate(values):
        j = len(order)
        order.append(None)
        while j:
            previous = order[j - 1]
            log.add("compare", values[previous], "<=", key)
            if values[previous] <= key:
                break
            order[j] = previous
            log.add("index_shift", j - 1, j)
            j -= 1
        order[j] = i
        log.add("index_write", j, i)
    return order


def _indexed(values, positions, op, key, log):
    def lower(target):
        lo, hi = 0, len(positions)
        while lo < hi:
            mid = (lo + hi) // 2
            current = values[positions[mid]]
            log.add("compare", current, "<", target)
            if current < target:
                lo = mid + 1
            else:
                hi = mid
        return lo

    i = lower(key)
    if op == "predecessor":
        if not i:
            return None
        # Return the first original position even for a repeated predecessor.
        return positions[lower(values[positions[i - 1]])]
    if i < len(positions):
        log.add("compare", values[positions[i]], "==", key)
        if values[positions[i]] == key:
            return positions[i]
    return None


def _scan(values, op, key, log):
    best = None
    for i, current in enumerate(values):
        if op == "find":
            log.add("compare", current, "==", key)
            if current == key:
                return i
        else:
            log.add("compare", current, "<", key)
            if current < key:
                if best is not None:
                    log.add("compare", values[best], "<", current)
                if best is None or values[best] < current:
                    best = i
    return best


def _edit(values, step, log):
    i, op = step["index"], step["op"]
    if op == "delete":
        log.add("value_delete", i)
        for j in range(i + 1, len(values)):
            log.add("value_shift", j, j - 1)
        del values[i]
    else:
        if op == "insert":
            for j in range(len(values) - 1, i - 1, -1):
                log.add("value_shift", j, j + 1)
            values.insert(i, step["key"])
        else:
            values[i] = step["key"]
        log.add("value_write", i, step["key"])


def _simulate(p, indexed):
    values = p["values"].copy()
    positions = None
    builds = peak = 0
    answers, trace = [], []
    counts = {phase: Counter(dict.fromkeys(_COUNTERS.split(), 0))
              for phase in ("setup", "rebuild", "query", "mutation")}

    def record(phase, log):
        counts[phase].update(log.counts)
        trace.append({"step": number, "op": op, "phase": phase,
                      "counts": log.counts, "events": log.events})

    for number, step in enumerate(p["steps"]):
        op = step["op"]
        log = _Log(_COUNTERS)
        if op in _EDIT:
            if positions is not None:
                log.add("invalidate", len(positions))
                positions = None
            _edit(values, step, log)
            record("mutation", log)
            continue
        if indexed and positions is None:
            setup = _Log(_COUNTERS)
            positions = _build_index(values, setup)
            peak = max(peak, len(positions))
            record("rebuild" if builds else "setup", setup)
            builds += 1
        if op == "ordered":
            answer = (positions if indexed else _build_index(values, log)).copy()
            peak = max(peak, len(answer))
            for index in answer:
                log.add("output", index)
        else:
            if indexed:
                answer = _indexed(values, positions, op, step["key"], log)
            else:
                answer = _scan(values, op, step["key"], log)
            log.add("output", answer)
        answers.append(answer)
        record("query", log)
    return {"answers": answers, "final": values, "index_builds": builds,
            "peak_positions": peak, "counts": {k: dict(v) for k, v in counts.items()},
            "trace": trace}


def workload(p):
    """Compare search sequences without changing the supplied array."""
    _validate_workload(p)
    edits = [i for i, step in enumerate(p["steps"]) if step["op"] in _EDIT]
    blocked = bool(edits) and not p["mutable"]
    result = _result("workload", {
        "mutable": p["mutable"], "edit_steps": edits,
        "tie": "first current position", "order": "stable ascending by key",
        "index": "lazy rebuild after edits",
    }, "blocked" if blocked else "observed")
    if blocked:
        result["reason"] = "An edit requires a mutable sequence"
        result["withheld"].append("answers for a disallowed sequence")
        result.update(runs={}, trace={}, counts={})
        return result
    runs = {"scan": _simulate(p, False), "index": _simulate(p, True)}
    result["trace"] = {k: run.pop("trace") for k, run in runs.items()}
    result["counts"] = {k: run.pop("counts") for k, run in runs.items()}
    result["runs"] = runs
    result["agree"] = all(runs["scan"][field] == runs["index"][field]
                          for field in ("answers", "final"))
    return result


OPERATIONS = {"traverse": traverse, "workload": workload}
