"""A1 bounded model. IDs are independent of priorities. Counts exclude checks."""
from itertools import product
import unittest


def change(heap, priority, target, value, locator):
    """Return lookup probes, order comparisons, swaps and inverse writes."""
    positions = {item: i for i, item in enumerate(heap)} if locator == "map" else None
    probes = comparisons = swaps = writes = 0
    if locator == "handle":
        pos = target  # Caller supplied current position, valid for this call.
    elif locator == "map":
        probes = 1
        pos = positions[target]
    elif locator == "key":
        matches = []
        for i, item in enumerate(heap):
            probes += 1
            if priority[item] == target:
                matches.append(i)
        if len(matches) != 1:
            raise ValueError("ambiguous" if matches else "absent")
        pos = matches[0]
    else:
        raise ValueError("unsupported locator")
    item = heap[pos]
    old = priority[item]
    priority[item] = value

    def less(i, j):
        nonlocal comparisons
        comparisons += 1
        return priority[heap[i]] < priority[heap[j]]

    def exchange(i, j):
        nonlocal swaps, writes
        heap[i], heap[j] = heap[j], heap[i]
        swaps += 1
        if positions is not None:
            positions[heap[i]], positions[heap[j]] = i, j
            writes += 2
            if any(positions[a] != b for b, a in enumerate(heap)):
                raise AssertionError("inverse position mismatch")

    if value < old:
        while pos and less(pos, (pos - 1) // 2):
            parent = (pos - 1) // 2
            exchange(pos, parent)
            pos = parent
    elif value > old:
        while 2 * pos + 1 < len(heap):
            child = 2 * pos + 1
            if child + 1 < len(heap) and less(child + 1, child):
                child += 1
            if not less(child, pos):
                break
            exchange(pos, child)
            pos = child
    else:
        raise ValueError("not strict")
    return probes, comparisons, swaps, writes


def ordered(heap, priority):
    return all(priority[heap[(i - 1) // 2]] <= priority[heap[i]]
               for i in range(1, len(heap)))


class Priority(unittest.TestCase):
    def test_two_changes(self):
        counts = dict(handle=0, map=0, key=0)
        for n in range(1, 6):
            ids = list(range(n))
            for initial in product(range(3), repeat=n):
                if not ordered(ids, initial):
                    continue
                for first, second in product(product(ids, range(3)), repeat=2):
                    for mode in counts:
                        heap, priority = ids.copy(), list(initial)
                        for item, value in (first, second):
                            expected = priority.copy()
                            old = priority[item]
                            target = {"map": item, "handle": heap.index(item), "key": old}[mode]
                            if mode == "key" and priority.count(old) > 1:
                                before = heap.copy()
                                with self.assertRaisesRegex(ValueError, "ambiguous"):
                                    change(heap, priority, target, value, mode)
                                self.assertEqual((heap, priority), (before, expected))
                                break
                            if value == old:
                                with self.assertRaisesRegex(ValueError, "not strict"):
                                    change(heap, priority, target, value, mode)
                                break
                            expected[item] = value
                            p, c, s, w = change(heap, priority, target, value, mode)
                            self.assertEqual(priority, expected)
                            self.assertEqual(sorted(heap), ids)
                            self.assertTrue(ordered(heap, priority))
                            self.assertEqual(p, {"handle": 0, "map": 1, "key": n}[mode])
                            self.assertEqual(w, 2 * s if mode == "map" else 0)
                            self.assertLessEqual(s, n.bit_length() - 1)
                            self.assertLessEqual(c, (1 if value < old else 2) * (n.bit_length() - 1))
                        else:
                            counts[mode] += 1
        # 3, 6, 14, 25, 53 ordered initial arrays, each with (2n)^2
        # strict updates. For key-only, count unique values before each
        # step in the multiset without considering heap layout.
        self.assertEqual(counts, {"handle": 7512, "map": 7512, "key": 192})

    def test_empty_and_known_traces(self):
        with self.assertRaisesRegex(ValueError, "absent"):
            change([], [], 3, 1, "key")
        heap, priority = list(range(5)), list(range(5))
        self.assertEqual(change(heap, priority, 4, -1, "map"), (1, 2, 2, 4))
        self.assertEqual(change(heap, priority, 4, 5, "map"), (1, 4, 2, 4))
        self.assertEqual(heap, list(range(5)))
