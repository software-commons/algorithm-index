"""Finite AI-1 experiments for A4 through A6. No external inputs or effects."""

from fractions import Fraction


def _fields(obj, required, optional=()):
    if (type(obj) is not dict or len(obj) > len(required) + len(optional)
            or any(type(k) is not str or len(k) > 32 for k in obj)
            or not set(required) <= obj.keys() <= set(required).union(optional)):
        raise ValueError("Unexpected or missing fields")


def _integer(value, low=0, high=1_000_000):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"Expected an integer between {low} and {high}")
    return value


def _array(items, low, high):
    if type(items) is not list or not low <= len(items) <= high:
        raise ValueError(f"Expected an array of length {low} through {high}")
    return items


def _choice(value, choices):
    if type(value) is not str or value not in choices:
        raise ValueError("Expected one of " + ", ".join(choices))
    return value


def _fraction(num, den):
    value = Fraction(num, den)
    return {"numerator": value.numerator, "denominator": value.denominator}


def _probe(slots):
    """Trace an unsuccessful lookup at every home, including exhausted circuits."""
    size = len(_array(slots, 1, 32))
    for slot in slots:
        _choice(slot, ("live", "deleted", "empty"))
    events, costs = [], []
    for home in range(size):
        path = []
        for distance in range(size):
            position = (home + distance) % size
            path.append(position)
            if slots[position] == "empty":
                break
        ended = "empty" if slots[path[-1]] == "empty" else "exhausted"
        events.append({"event": "miss", "home": home, "path": path, "stop": ended})
        costs.append(len(path))
    live, dead = slots.count("live"), slots.count("deleted")
    details = {"live_load": _fraction(live, size), "used_load": _fraction(live + dead, size)}
    counts = {"table_slots": size, "live_slots": live, "tombstones": dead,
              "lookups": size, "probes": sum(costs)}
    return events, costs, details, counts


def _tree(keys):
    """Build the tree before tracing successful searches. Child links are node indices."""
    size = len(_array(keys, 1, 32))
    for key in keys:
        _integer(key, -1_000_000)
    if len(set(keys)) != size:
        raise ValueError("Tree keys must be distinct")
    children = [[None, None] for _ in keys]
    events, costs = [], []
    setup = height = 0
    for index, key in enumerate(keys):
        cursor = 0 if index else None
        path = []
        while cursor is not None:
            path.append(keys[cursor])
            side = int(key > keys[cursor])
            parent = cursor
            cursor = children[parent][side]
            if cursor is None:
                children[parent][side] = index
        setup += len(path)
        height = max(height, len(path))
        events.append({"event": "insert", "key": key, "ancestors": path})
    for key in keys:
        cursor = 0
        path = []
        while cursor is not None:
            value = keys[cursor]
            path.append(value)
            if value == key:
                break
            cursor = children[cursor][int(key > value)]
        costs.append(len(path))
        events.append({"event": "hit", "key": key, "path": path})
    counts = {"node_slots": size, "link_slots": 2 * size, "setup_comparisons": setup,
              "lookups": size, "lookup_comparisons": sum(costs)}
    return events, costs, {"height_edges": height}, counts


def bound(params):
    """Test a finite upper threshold and record any mismatch in evidence scope."""
    if type(params) is not dict:
        raise ValueError("Expected an object")
    kind = _choice(params.get("kind"), ("tree", "probe"))
    field = "keys" if kind == "tree" else "slots"
    _fields(params, ("kind", "request", "evidence", "limit", field), ("weights",))
    requested = _choice(params["request"], ("expected", "worst"))
    available = _choice(params["evidence"], ("expected", "worst"))
    limit = _integer(params["limit"])
    if kind == "probe":
        events, costs, details, counts = _probe(params[field])
        population = "One absent key at every possible home of this fixed table"
        resource = "probes"
    else:
        events, costs, details, counts = _tree(params[field])
        population = "One successful lookup per inserted key of this fixed tree"
        resource = "three-way comparisons"

    expected = None
    if "weights" in params:
        weights = _array(params["weights"], len(costs), len(costs))
        total = sum(_integer(w) for w in weights)
        if not total:
            raise ValueError("Expected a positive total weight")
        expected = _fraction(sum(w * cost for w, cost in zip(weights, costs)), total)
        for event, w in zip(events[-len(costs):], weights):
            event["weight"] = w
    worst = max(costs)
    chosen = expected if requested == "expected" else _fraction(worst, 1)
    gaps = []
    if requested != available:
        gaps.append("different quantifier")
    if chosen is None:
        gaps.append("missing weights")
    witness = None
    if chosen is None:
        status, reason = "unresolved", "Expected cost needs a distribution over the lookup population."
    elif chosen["numerator"] > limit * chosen["denominator"]:
        status = "refuted"
        if requested == "worst":
            witness = {"event_index": len(events) - len(costs) + costs.index(worst)}
            reason = "A lookup path exceeds the requested finite limit."
        else:
            witness = {"weighted_mean": dict(chosen)}
            reason = "The exact weighted mean exceeds the requested finite limit."
    elif gaps:
        status, reason = "insufficient", "The supplied quantifier does not match the requested one."
    else:
        status, reason = "satisfied", "The requested finite cost is within the inclusive limit."
    result = {**details, "costs": costs, "resource": resource, "worst": worst,
              "expected": expected, "limit": limit, "relation": "upper", "request": requested,
              "evidence": available, "gaps": gaps, "witness": witness}
    return {"status": status, "reason": reason, "scope": population,
            "preconditions": ["The structure stays fixed during lookup.",
                              "Expected costs require explicit weights over the listed paths."],
            "result": result, "events": events, "counts": counts}


def _sort_report(model, prerequisites, keys, items, events, counts):
    if items is None:
        return {"status": "unresolved", "reason": "The duplicate ordering policy is unknown.",
                "scope": model, "preconditions": prerequisites, "result": None,
                "events": [], "counts": {}}
    tags = [tag for _, tag in items]
    inversion = next(([left[1], right[1]] for left, right in zip(items, items[1:])
                      if left[0] == right[0] and left[1] > right[1]), None)
    result = {"items": items, "origins": tags, "stable_on_input": inversion is None,
              "reversed_pair": inversion,
              "ordered": all(a[0] <= b[0] for a, b in zip(items, items[1:])),
              "permutation": (sorted(tags) == list(range(len(keys)))
                              and all(keys[tag] == key for key, tag in items))}
    return {"status": "traced", "reason": "Properties were checked on this input only.",
            "scope": model, "preconditions": prerequisites, "result": result,
            "events": events, "counts": counts}


def merge(params):
    """Top-down merge with one reusable work array and tagged output."""
    _fields(params, ("keys", "ties"))
    keys = [_integer(x, -1_000_000) for x in _array(params["keys"], 0, 64)]
    ties = params["ties"]
    model = "Top-down key comparisons with one reusable buffer"
    prerequisites = ["Integer keys in ascending output order.", "Equal keys require a declared tie rule."]
    if ties is None:
        return _sort_report(model, prerequisites, keys, None, [], {})
    _choice(ties, ("left", "right"))
    items = [[key, i] for i, key in enumerate(keys)]
    n = len(items)
    buffer = [None] * n if n > 1 else []
    events = []
    counts = {"key_comparisons": 0, "ties": 0, "buffer_writes": 0, "copy_back_writes": 0,
              "setup_writes": n, "workspace_slots": len(buffer), "output_slots": n,
              "peak_frames": 0, "merges": 0}

    def visit(lo, hi, depth):
        counts["peak_frames"] = max(depth, counts["peak_frames"])
        if hi - lo < 2:
            return
        mid = (lo + hi) // 2
        visit(lo, mid, depth + 1)
        visit(mid, hi, depth + 1)
        counts["merges"] += 1
        i, j = lo, mid
        for dest in range(lo, hi):
            event = {"event": "take", "destination": dest, "range": [lo, mid, hi]}
            if i == mid or j == hi:
                take_left = j == hi
                event["comparison"] = None
            else:
                a, b = items[i][0], items[j][0]
                counts["key_comparisons"] += 1
                counts["ties"] += int(a == b)
                take_left = a < b or (a == b and ties == "left")
                event["comparison"] = [a, b]
            src = i if take_left else j
            buffer[dest] = items[src]
            event.update(side="left" if take_left else "right", origin=items[src][1])
            events.append(event)
            counts["buffer_writes"] += 1
            if take_left:
                i += 1
            else:
                j += 1
        for dest in range(lo, hi):
            items[dest] = buffer[dest]
            counts["copy_back_writes"] += 1
        events.append({"event": "copy_back", "range": [lo, hi], "writes": hi - lo})

    visit(0, n, 1)
    return _sort_report(model, prerequisites, keys, items, events, counts)


def counting(params):
    """Direct-address counters with either direction of end-position scatter."""
    _fields(params, ("keys", "k", "scatter"))
    k = _integer(params["k"], 1, 1024)
    keys = [_integer(x, 0, k - 1) for x in _array(params["keys"], 0, 64)]
    scatter = params["scatter"]
    model = "Direct integer addressing with cumulative end positions"
    prerequisites = [f"All keys must lie in [0,{k}).", "One counter per key is available.",
                     "Scatter direction must be specified."]
    if scatter is None:
        return _sort_report(model, prerequisites, keys, None, [], {})
    _choice(scatter, ("forward", "reverse"))
    ends = [0] * k
    result = [None] * len(keys)
    events = [{"event": "initialize", "counters": k}]
    counts = {"workspace_slots": k, "output_slots": len(result), "key_comparisons": 0,
              "counter_initializations": k, "increments": 0, "prefix_additions": 0,
              "decrements": 0, "output_writes": 0}
    for tag, key in enumerate(keys):
        ends[key] += 1
        counts["increments"] += 1
        events.append({"event": "increment", "origin": tag, "key": key, "frequency": ends[key]})
    for key in range(1, k):
        ends[key] += ends[key - 1]
        counts["prefix_additions"] += 1
        events.append({"event": "prefix", "key": key, "end": ends[key]})
    positions = range(len(keys))
    for tag in reversed(positions) if scatter == "reverse" else positions:
        key = keys[tag]
        ends[key] -= 1
        counts["decrements"] += 1
        result[ends[key]] = [key, tag]
        counts["output_writes"] += 1
        events.append({"event": "scatter", "origin": tag, "key": key, "destination": ends[key]})
    return _sort_report(model, prerequisites, keys, result, events, counts)


_SCOPE = ("operation", "model", "resource", "regime", "quantifier", "expression")
_DIRECTIONS = {"upper": ("upper",), "lower": ("lower",), "tight": ("lower", "upper")}


def _claim(row, *, record):
    _fields(row, _SCOPE + (("relation", "state") if record else ("relation",)))
    for field in _SCOPE:
        text = row[field]
        if (type(text) is not str or not 1 <= len(text) <= 96 or not text.isascii()
                or not text.isprintable() or text != text.strip()):
            raise ValueError(f"Invalid {field} label")
    _choice(row["quantifier"], ("expected", "worst", "amortized"))
    _choice(row["relation"], tuple(_DIRECTIONS))
    if record:
        _choice(row["state"], ("assumed", "refuted", "unknown", "withdrawn"))


def guarantee(params):
    """Check directional coverage under explicitly supplied, synthetic premises."""
    _fields(params, ("request", "records"))
    request = params["request"]
    _claim(request, record=False)
    records = params["records"]
    required = _DIRECTIONS[request["relation"]]
    events = []
    positive, negative, pending = set(), set(), set()
    if records is not None:
        for index, row in enumerate(_array(records, 0, 32)):
            _claim(row, record=True)
            mismatches = [name for name in _SCOPE if request[name] != row[name]]
            relation, state = row["relation"], row["state"]
            events.append({"event": "inspect", "index": index, "relation": relation,
                           "state": state, "scope_mismatch": mismatches})
            if mismatches:
                continue
            if state == "assumed":
                positive.update(_DIRECTIONS[relation])
            elif state == "refuted":
                # Refuting the conjunction alone cannot refute either component.
                negative.add(relation)
            else:
                pending.update(_DIRECTIONS[relation])

    relation = request["relation"]
    needed = set(required)
    disputed = positive & negative
    missing = needed - positive
    decisive_refutation = bool(needed & (negative - positive))
    tight_refuted = relation == "tight" and "tight" in negative
    if records is None:
        status, reason = "unresolved", "The premise collection is unavailable."
    elif decisive_refutation or (tight_refuted and missing):
        status, reason = "refuted", "A matching premise contradicts the requested relation."
    elif (needed & disputed) or tight_refuted:
        status, reason = "unresolved", "The supplied premises disagree on the requested relation."
    elif not missing:
        status, reason = "matched", "The assumed premises supply every requested direction."
    elif missing & pending:
        status, reason = "unresolved", "A needed direction has unknown or withdrawn support."
    else:
        status, reason = "insufficient", "No matching premises establish every requested direction."
    counts = {"records": len(events), "scope_fields_checked": len(events) * len(_SCOPE),
              "matching_scope": sum(not e["scope_mismatch"] for e in events)}
    return {"status": status, "reason": reason, "scope": "Conditional comparison of supplied premises",
            "preconditions": ["Use exact operation, model, resource, regime, quantifier and expression labels.",
                              "Treat expressions as opaque labels."],
            "result": {"request": dict(request), "needed": list(required),
                       "missing": sorted(missing), "assumed": sorted(positive),
                       "refuted": sorted(negative), "uncertain": sorted(pending)},
            "events": events, "counts": counts}


OPERATIONS = {"bound": bound, "merge": merge, "counting": counting, "guarantee": guarantee}
