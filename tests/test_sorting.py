"""A5 and A6. Origin tags are observations, never inputs to key comparisons."""
from itertools import product
import unittest


def merge_sort(items, left_ties):
    if len(items) <= 1:
        return items, 0
    mid = len(items) // 2
    a, ca = merge_sort(items[:mid], left_ties)
    b, cb = merge_sort(items[mid:], left_ties)
    out = []
    i = j = 0
    comparisons = ca + cb
    while i < len(a) and j < len(b):
        comparisons += 1
        before = a[i][0] <= b[j][0] if left_ties else a[i][0] < b[j][0]
        if before:
            out.append(a[i])
            i += 1
        else:
            out.append(b[j])
            j += 1
    return out + a[i:] + b[j:], comparisons


def scatter(items, k, reverse):
    if type(k) is not int or k < 1:
        raise ValueError("positive key range required")
    counters = [0] * k
    out = [None] * len(items)
    for key, _ in items:
        if type(key) is not int or not 0 <= key < k:
            raise ValueError("invalid integer key")
        counters[key] += 1
    for j in range(1, k):
        counters[j] += counters[j - 1]
    for pair in reversed(items) if reverse else items:
        key = pair[0]
        counters[key] -= 1
        out[counters[key]] = pair
    return out, len(counters)


class Sorting(unittest.TestCase):
    def test_all_words(self):
        cases = 0
        for n in range(9):
            for word in product(range(3), repeat=n):
                cases += 1
                data = [(key, i) for i, key in enumerate(word)]
                stable = sorted(data, key=lambda pair: pair[0])
                reverse_ties = sorted(data, key=lambda pair: (pair[0], -pair[1]))
                for preserve, expected in ((True, stable), (False, reverse_ties)):
                    merged, cost = merge_sort(data, preserve)
                    self.assertEqual(merged, expected)
                    self.assertEqual(scatter(data, 3, preserve), (expected, 3))
                    if preserve and n and n & (n - 1) == 0:
                        self.assertLessEqual(cost, n * (n.bit_length() - 1))
        self.assertEqual(cases, 9841)

    def test_space_changes_at_fixed_length(self):
        data = [(2, 0), (1, 1), (1, 2), (0, 3)]
        for k in (3, 4, 1024):
            sorted_data, counters = scatter(data, k, True)
            self.assertEqual(sorted_data, sorted(data))
            self.assertEqual(counters, k)
        for k in (0, 2, False, None):
            with self.assertRaises(ValueError):
                scatter(data, k, True)
        for key in (-1, 3, True, None):
            with self.assertRaises(ValueError):
                scatter([(key, 0)], 3, True)
