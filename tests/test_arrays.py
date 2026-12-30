"""A3 reference trace. Charge a unit for each copied or inserted entry."""
import unittest


def append_trace(count, growth):
    data = []
    size = total = 0
    for item in range(count):
        copies = 0
        if size == len(data):
            enlarged = [None] * growth(len(data))
            if len(enlarged) <= size:
                raise ValueError("growth must create space")
            for index in range(size):
                enlarged[index] = data[index]
                copies += 1
            data = enlarged
        data[size] = item
        size += 1
        total += copies + 1
        yield data[:size], len(data), copies + 1, total


def double(capacity):
    return max(1, 2 * capacity)


class Arrays(unittest.TestCase):
    def test_capacity_boundaries(self):
        self.assertEqual(list(append_trace(0, double)), [])
        traces = list(append_trace(9, double))
        self.assertEqual([row[1] for row in traces], [1, 2, 4, 4, 8, 8, 8, 8, 16])
        self.assertEqual([row[2] for row in traces], [1, 2, 3, 1, 5, 1, 1, 1, 9])
        with self.assertRaisesRegex(ValueError, "growth"):
            next(append_trace(1, lambda capacity: capacity * 2))

    def test_all_prefixes(self):
        for m, (contents, capacity, cost, total) in enumerate(append_trace(1025, double), 1):
            self.assertEqual(contents, list(range(m)))
            expected = 1 << (m - 1).bit_length()
            self.assertEqual(capacity, expected)
            self.assertLessEqual(capacity, 2 * m)
            self.assertEqual(cost, m if m - 1 and (m - 1) & (m - 2) == 0 else 1)
            self.assertEqual(total, m + expected - 1)
            self.assertLessEqual(total, 3 * m)

    def test_growth_is_decisive(self):
        fixed = list(append_trace(6, lambda old: old + 1))
        self.assertEqual(fixed[-1][-1], 21)
        self.assertGreater(fixed[-1][-1], 3 * len(fixed))
        self.assertEqual(list(append_trace(6, double))[-1][-1], 13)
