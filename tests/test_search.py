"""A2 reference models. Count order predicates and iterator movement separately."""
import unittest
from itertools import combinations_with_replacement, product


def boundary(values, key, forward):
    # Forward case obtains the length before performing repeated half-interval walks.
    steps = comparisons = 0
    if forward:
        # Persistent cons cells make copying a cursor constant work. Building
        # this test representation is outside the measured search.
        cursor = None
        for element in reversed(values):
            cursor = (element, cursor)
        count = 0
        end = cursor
        while end is not None:
            end = end[1]
            steps += 1
            count += 1
    else:
        count = len(values)
    start = 0
    while count:
        half = count // 2
        middle = start + half
        if forward:
            probe = cursor
            for _ in range(half):
                probe = probe[1]
                steps += 1
            value = probe[0]
        else:
            value = values[middle]
            steps += 1
        comparisons += 1
        if value < key:
            if forward:
                cursor = probe[1]
            start = middle + 1
            steps += 1
            count -= half + 1
        else:
            count = half
    return start, comparisons, steps


def any_match(values, key):
    low, high = 0, len(values)
    while low < high:
        middle = (low + high) // 2
        if values[middle] == key:
            return middle
        if values[middle] < key:
            low = middle + 1
        else:
            high = middle
    return None


class Search(unittest.TestCase):
    def test_sorted_first(self):
        cases = 0
        for n in range(10):
            for values in combinations_with_replacement(range(3), n):
                for key in range(-1, 4):
                    cases += 1
                    expected = values.index(key) if key in values else None
                    for forward in (False, True):
                        i, comparisons, steps = boundary(values, key, forward)
                        self.assertEqual(i, sum(x < key for x in values))
                        # The check after finding the boundary is additional work.
                        first = i if i < n and not key < values[i] else None
                        self.assertEqual(first, expected)
                        self.assertLessEqual(comparisons, n.bit_length())
                        if forward:
                            self.assertLessEqual(n, steps)
                            self.assertLessEqual(steps, 2 * n)
                        else:
                            self.assertLessEqual(steps, 2 * comparisons)
                    arbitrary = any_match(values, key)
                    if arbitrary is None:
                        self.assertIsNone(expected)
                    else:
                        self.assertEqual(values[arbitrary], key)
                        self.assertGreaterEqual(arbitrary, expected)
        self.assertEqual(cases, 1100)

    def test_partition_only(self):
        # Check the contract on every small partition including unsorted suffixes.
        for n in range(7):
            for values in product(range(3), repeat=n):
                for key in range(3):
                    truth = [x < key for x in values]
                    if truth != sorted(truth, reverse=True):
                        continue
                    for forward in (False, True):
                        pos, _, _ = boundary(values, key, forward)
                        self.assertEqual(pos, sum(truth))
        values = (1, 3, 2)
        i, _, _ = boundary(values, 2, False)
        self.assertEqual(i, 1)
        self.assertNotEqual(values[i], 2)
        self.assertIn(2, values)

    def test_near_misses(self):
        self.assertEqual(any_match((2, 2, 2), 2), 1)
        self.assertEqual(boundary((2, 2, 2), 2, False), (0, 2, 2))
        self.assertEqual(boundary((2, 2, 2), 2, True), (0, 2, 4))
        self.assertEqual(boundary((), 2, True), (0, 0, 0))
        # A broken partition can hide an earlier match.
        self.assertEqual(boundary((2, 1), 2, False)[0], 2)
