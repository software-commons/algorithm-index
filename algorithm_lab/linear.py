"""Finite, deterministic experiments on synthetic priority, search and append inputs."""


def _object(value, *fields):
    if (type(value) is not dict or len(value) != len(fields)
            or any(type(k) is not str or k not in fields for k in value)):
        raise ValueError("Expected exactly " + ", ".join(fields))


def _choice(value, *labels):
    if type(value) is not str or value not in labels:
        raise ValueError("Expected one of " + ", ".join(labels))
    return value


def _number(value, low=-1_000_000, high=1_000_000, *, nullable=False):
    if nullable and value is None:
        return None
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"Expected an integer from {low} through {high}")
    return value


def _items(values, limit):
    if type(values) is not list or len(values) > limit:
        raise ValueError(f"Expected a list of at most {limit} entries")
    return values


def _start(operation, preconditions, **metrics):
    return dict(operation=operation, preconditions=preconditions, metrics=metrics, trace=[],
                withheld=["elapsed time", "general proof", "universal ranking", "qualification"])


def _finish(report, status, reason, result=None):
    report.update(status=status, reason=reason, result=result)
    return report


def _blocked(report, reason, status="blocked"):
    report["trace"].append(dict(event="stop", reason=reason))
    return _finish(report, status, reason)


def _change_args(change, locator):
    extra = ("slot",) if locator == "handle" else ()
    _object(change, "direction", "target", "value", *extra)
    _choice(change["direction"], "increase", "decrease")
    _number(change["value"])
    if locator == "key":
        _number(change["target"], nullable=True)
    else:
        _number(change["target"], 0, 31, nullable=True)
    if locator == "handle":
        _number(change["slot"], 0, 31, nullable=True)


def _heap_snapshot(heap, priorities, positions):
    """Check each origin, inverse and priority edge outside the charged procedure."""
    size = len(priorities)
    if sorted(heap) != list(range(size)):
        raise AssertionError("Lost an origin")
    if any(priorities[heap[(i - 1) // 2]] > priorities[heap[i]] for i in range(1, size)):
        raise AssertionError("Heap order was not restored")
    inverse = [0] * size
    for slot, origin in enumerate(heap):
        inverse[origin] = slot
    if positions is not None and inverse != positions:
        raise AssertionError("Inconsistent position map")
    minimum = min(priorities, default=None)
    ties = [i for i, value in enumerate(priorities) if value == minimum]
    return dict(heap=heap.copy(), priorities=priorities.copy(), positions=inverse,
                minimum_origins=ties, ordered=True)


def _locate(locator, change, heap, priorities, positions, counts, log):
    """Return the current slot or a typed reason that leaves the heap untouched."""
    target = change["target"]
    if target is None:
        return None, "unknown", "unknown_target"
    if locator == "map":
        counts["map_probes"] += 1
        slot = positions[target] if target < len(heap) else None
        log("map_lookup", origin=target, slot=slot)
        if slot is None:
            return None, "blocked", "absent_target"
    elif locator == "handle":
        slot = change["slot"]
        if slot is None:
            return None, "unknown", "unknown_slot"
        counts["handle_checks"] += 1
        actual = heap[slot] if slot < len(heap) else None
        log("check_handle", requested=target, slot=slot, actual=actual)
        if target >= len(heap):
            return None, "blocked", "absent_target"
        if actual != target:
            return None, "blocked", "stale_handle"
    else:
        matches = []
        for index, origin in enumerate(heap):
            counts["key_probes"] += 1
            equal = priorities[origin] == target
            log("key_probe", origin=origin, slot=index, equal=equal)
            if equal:
                matches.append(index)
        log("candidates", key=target, origins=[heap[i] for i in matches])
        if not matches:
            return None, "blocked", "absent_target"
        if len(matches) > 1:
            return None, "ambiguous", "duplicate_priority"
        slot = matches[0]
    return slot, "ok", "located"


def _repair(heap, priorities, positions, slot, direction, counts, log):
    def smaller(a, b):
        counts["comparisons"] += 1
        decision = priorities[heap[a]] < priorities[heap[b]]
        log("less", left=heap[a], right=heap[b], decision=decision)
        return decision

    def swap(a, b):
        left, right = heap[a], heap[b]
        heap[a], heap[b] = right, left
        counts["swaps"] += 1
        log("swap", slots=[a, b], origins_before=[left, right])
        if positions is not None:
            positions[left], positions[right] = b, a
            counts["inverse_writes"] += 2
            log("inverse", origins=[left, right], slots=[b, a])
            if any(positions[origin] != i for i, origin in enumerate(heap)):
                raise AssertionError("Stale inverse after swap")

    if direction == "decrease":
        while slot:
            parent = (slot - 1) // 2
            if not smaller(slot, parent):
                break
            swap(slot, parent)
            slot = parent
    else:
        while 2 * slot + 1 < len(heap):
            child = 2 * slot + 1
            if child + 1 < len(heap) and smaller(child + 1, child):
                child += 1
            if not smaller(child, slot):
                break
            swap(slot, child)
            slot = child
    return slot


def priority(arguments):
    """Apply strict priority changes with one locator policy and stable origin IDs."""
    _object(arguments, "priorities", "locator", "changes")
    values = [_number(x, nullable=True) for x in _items(arguments["priorities"], 32)]
    locator = _choice(arguments["locator"], "map", "handle", "key")
    changes = _items(arguments["changes"], 32)
    for change in changes:
        _change_args(change, locator)
    heap = list(range(len(values)))
    ordered = None if None in values else True
    for i in range(1, len(heap)):
        parent, child = values[(i - 1) // 2], values[i]
        if parent is not None and child is not None and parent > child:
            ordered = False
            break
    report = _start("priority", dict(min_heap=ordered, locator=locator, strict=True),
                    setup_writes=0, map_probes=0, key_probes=0, handle_checks=0,
                    comparisons=0, swaps=0, inverse_writes=0, updates=0)
    report["steps"] = []
    if ordered is False:
        return _blocked(report, "invalid_heap")
    if ordered is None:
        return _blocked(report, "unknown_priority", "unknown")

    counts = report["metrics"]
    positions = heap.copy() if locator == "map" else None
    if positions is not None:
        counts["setup_writes"] = len(heap)
        report["trace"].append(dict(event="build_map", positions=positions.copy()))
    report["initial"] = _heap_snapshot(heap, values, positions)
    for step, change in enumerate(changes):
        def log(event, **detail):
            report["trace"].append(dict(event=event, step=step, **detail))

        before = counts.copy()
        slot, status, reason = _locate(locator, change, heap, values, positions, counts, log)
        if slot is None:
            report["failed_step"] = step
            return _blocked(report, reason, status)
        origin = heap[slot]
        old, new = values[origin], change["value"]
        direction = change["direction"]
        log("direction", origin=origin, old=old, new=new, requested=direction)
        if old == new or (new < old) != (direction == "decrease"):
            report["failed_step"] = step
            return _blocked(report, "unchanged" if old == new else "wrong_direction")
        values[origin] = new
        counts["updates"] += 1
        final = _repair(heap, values, positions, slot, direction, counts, log)
        state = _heap_snapshot(heap, values, positions)
        if state["positions"][origin] != final:
            raise AssertionError("Changed the wrong origin")
        report["steps"].append(dict(step=step, origin=origin, direction=direction,
                                    old=old, new=new, before_slot=slot, after_slot=final,
                                    metrics={k: counts[k] - before[k] for k in counts}, state=state))
    return _finish(report, "ok", "sequence_complete", _heap_snapshot(heap, values, positions))


def _search_result(report, index):
    found = index is not None
    return _finish(report, "ok", "first_equal" if found else "absent",
                   dict(found=found, origin=index))


def first_equal(arguments):
    """Model linear, lower-bound and arbitrary-match search without assuming ordering."""
    _object(arguments, "values", "key", "access", "order", "strategy")
    values = [_number(x, nullable=True) for x in _items(arguments["values"], 64)]
    key = _number(arguments["key"], nullable=True)
    access = _choice(arguments["access"], "random", "forward", "unknown")
    order = _choice(arguments["order"], "sorted", "partitioned", "unsorted", "unknown")
    method = _choice(arguments["strategy"], "linear", "lower_bound", "any")
    premises = dict(access=access, order=order, strategy=method, verified_order=None,
                    values_known=None not in values, key_known=key is not None)
    report = _start("first_equal", premises, comparisons=0, order_tests=0, equality_tests=0,
                    advances=0, setup_advances=0, jumps=0)
    counts, trace = report["metrics"], report["trace"]
    if not premises["values_known"] or not premises["key_known"]:
        return _blocked(report, "unknown_input", "unknown")
    if access == "unknown":
        return _blocked(report, "unknown_access", "unknown")

    # Validate supplied promises outside the modeled procedure. An unspecified
    # order never becomes a sorted promise just because this sample is sorted.
    if order == "sorted":
        premises["verified_order"] = all(a <= b for a, b in zip(values, values[1:]))
    elif order == "partitioned":
        premises["verified_order"] = not any(a >= key > b for a, b in zip(values, values[1:]))
    if premises["verified_order"] is False:
        return _blocked(report, "broken_" + order + "_premise")
    if method != "linear":
        if order == "unknown":
            return _blocked(report, "unknown_order", "unknown")
        if order == "unsorted":
            return _blocked(report, "order_required")
        if method == "any" and (order != "sorted" or access != "random"):
            return _blocked(report, "requires_sorted_random_access")

    def probe(origin, value, test):
        counts["comparisons"] += 1
        counts["order_tests" if test == "less" else "equality_tests"] += 1
        decision = value < key if test == "less" else value == key
        trace.append(dict(event=test, origin=origin, value=value, key=key, decision=decision))
        return decision

    def advance(origin, phase):
        counts["advances"] += 1
        if phase == "length":
            counts["setup_advances"] += 1
        trace.append(dict(event="advance", start=origin, end=origin + 1, phase=phase))

    if method == "linear":
        for index, value in enumerate(values):
            if probe(index, value, "equal"):
                return _search_result(report, index)
            advance(index, "linear")
        return _search_result(report, None)

    # Forward cursors are persistent nodes, so copying a cursor never seeks
    # to that position through the input again.
    forward = access == "forward"
    cursor = None
    if forward:
        for index, value in reversed(list(enumerate(values))):
            cursor = (index, value, cursor)
        remaining = 0
        end = cursor
        while end is not None:
            advance(end[0], "length")
            remaining += 1
            end = end[2]
    else:
        remaining = len(values)

    start = 0
    while remaining:
        half = remaining // 2
        middle = start + half
        if forward:
            node = cursor
            for _ in range(half):
                advance(node[0], "midpoint")
                node = node[2]
            value = node[1]
        else:
            counts["jumps"] += 1
            trace.append(dict(event="jump", origin=middle, start=start, length=remaining))
            value = values[middle]
        if method == "any" and probe(middle, value, "equal"):
            report["candidate"] = middle
            if middle == 0:
                return _search_result(report, 0)
            return _blocked(report, "earlier_equal_unchecked", "unknown")
        if probe(middle, value, "less"):
            advance(middle, "right_interval")
            if forward:
                cursor = node[2]
            start = middle + 1
            remaining -= half + 1
        else:
            remaining = half

    if method == "any":
        return _search_result(report, None)
    report["boundary"] = start
    trace.append(dict(event="boundary", origin=start))
    exhausted = cursor is None if forward else start == len(values)
    if exhausted:
        return _search_result(report, None)
    value = cursor[1] if forward else values[start]
    if probe(start, value, "equal"):
        return _search_result(report, start)
    if order == "partitioned":
        return _blocked(report, "suffix_equality_unchecked", "unknown")
    return _search_result(report, None)


def append(arguments):
    """Count writes and copies for a bounded append sequence, preserving each origin."""
    _object(arguments, "initial", "capacity", "values", "growth", "limit")
    initial = [_number(x) for x in _items(arguments["initial"], 32)]
    additions = [_number(x) for x in _items(arguments["values"], 64)]
    capacity = _number(arguments["capacity"], 0, 128)
    limit = _number(arguments["limit"], 0, 128)
    growth = _choice(arguments["growth"], "double", "increment", "fixed", "unknown")
    size = len(initial)
    conditions = dict(size=size, capacity=capacity, growth=growth, limit=limit,
                      fits=size <= capacity, allowed=capacity <= limit)
    report = _start("append", conditions, allocations=0, copies=0, insertions=0,
                    total_cost=0, peak_slots=0)
    report["steps"] = []
    report["scope"] = dict(empty_start=size == capacity == 0, doubling=growth == "double",
                           complete=False, sequence_budget=None, within_budget=None)
    if not conditions["fits"]:
        return _blocked(report, "size_exceeds_capacity")
    if not conditions["allowed"]:
        return _blocked(report, "capacity_exceeds_limit")
    counts, trace = report["metrics"], report["trace"]
    counts["peak_slots"] = capacity
    if growth == "unknown":
        return _blocked(report, "unknown_growth", "unknown")

    storage = [None] * capacity
    for origin, value in enumerate(initial):
        storage[origin] = (origin, value)
    for step, value in enumerate(additions):
        previous = capacity
        copies = 0
        if size == capacity:
            if growth == "fixed":
                report["failed_step"] = step
                return _blocked(report, "fixed_capacity")
            proposed = max(1, 2 * capacity) if growth == "double" else capacity + 1
            trace.append(dict(event="request", step=step, old=capacity, proposed=proposed))
            if proposed > limit:
                report["failed_step"] = step
                return _blocked(report, "allocation_limit")
            counts["allocations"] += 1
            counts["peak_slots"] = max(counts["peak_slots"], capacity + proposed)
            replacement = [None] * proposed
            for position in range(size):
                item = storage[position]
                replacement[position] = item
                copies += 1
                trace.append(dict(event="copy", step=step, origin=item[0], slot=position))
            storage, capacity = replacement, proposed
        origin = len(initial) + step
        storage[size] = (origin, value)
        trace.append(dict(event="insert", step=step, origin=origin, slot=size, value=value))
        size += 1
        counts["copies"] += copies
        counts["insertions"] += 1
        counts["total_cost"] += copies + 1
        report["steps"].append(dict(step=step, origin=origin, size=size, prior_capacity=previous,
                                    capacity=capacity, copies=copies, cost=copies + 1,
                                    prefix_cost=counts["total_cost"]))
    scope = report["scope"]
    scope["complete"] = True
    if scope["empty_start"] and scope["doubling"]:
        budget = 3 * len(additions)
        scope.update(sequence_budget=budget, within_budget=counts["total_cost"] <= budget)
    result = dict(size=size, capacity=capacity, spare=capacity - size,
                  origins=[pair[0] for pair in storage[:size]], values=[pair[1] for pair in storage[:size]])
    return _finish(report, "ok", "sequence_complete", result)


OPERATIONS = {"priority": priority, "first_equal": first_equal, "append": append}
