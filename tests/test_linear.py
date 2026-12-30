"""Independent finite oracles for the three synthetic operations."""
from copy import deepcopy
from itertools import product
import json
import unittest

from algorithm_lab.linear import OPERATIONS


def update(origin, old, new, **kwargs):
    return dict(target=origin, direction="decrease" if new < old else "increase", value=new, **kwargs)


def priority(values, changes, locator="map"):
    return OPERATIONS["priority"](dict(priorities=values, changes=changes, locator=locator))


def search(values, key, access="random", order="sorted", strategy="lower_bound"):
    return OPERATIONS["first_equal"](dict(values=values, key=key, access=access,
                                           order=order, strategy=strategy))


def append(values, growth="double", initial=None, capacity=0, limit=128):
    return OPERATIONS["append"](dict(values=values, initial=[] if initial is None else initial,
                                     growth=growth, capacity=capacity, limit=limit))


class PriorityTests(unittest.TestCase):
    def check_state(self, state, expected):
        # Reconstruct the full identity permutation independently of any repair path.
        heap = state["heap"]
        self.assertEqual(sorted(heap), list(range(len(expected))))
        self.assertEqual(state["positions"], [heap.index(i) for i in range(len(expected))])
        self.assertEqual(state["priorities"], expected)
        self.assertEqual(state["minimum_origins"],
                         [i for i, value in enumerate(expected) if value == min(expected)])
        for parent, origin in enumerate(heap):
            for child in heap[2 * parent + 1:2 * parent + 3]:
                self.assertLessEqual(expected[origin], expected[child])

    def test_two_updates_all_small_heaps(self):
        pairs = unique_pairs = 0
        for n in range(1, 6):
            for start in product(range(3), repeat=n):
                if any(x > y for i, x in enumerate(start) for y in start[2*i + 1:2*i + 3]):
                    continue
                original = list(start)
                for subject, value in product(range(n), range(3)):
                    if value == start[subject]:
                        continue
                    first = update(subject, start[subject], value)
                    intermediate = original.copy()
                    intermediate[subject] = value
                    for second, next_value in product(range(n), range(3)):
                        if intermediate[second] == next_value:
                            continue
                        pairs += 1
                        last = update(second, intermediate[second], next_value)
                        final = intermediate.copy()
                        final[second] = next_value
                        mapped = priority(original, [first, last])
                        self.assertEqual(mapped["status"], "ok")
                        self.check_state(mapped["steps"][0]["state"], intermediate)
                        self.check_state(mapped["result"], final)
                        self.assertEqual([s["origin"] for s in mapped["steps"]], [subject, second])
                        metrics = mapped["metrics"]
                        self.assertEqual(metrics["setup_writes"], n)
                        self.assertEqual(metrics["map_probes"], 2)
                        self.assertEqual(metrics["inverse_writes"], 2 * metrics["swaps"])
                        # Derive the fresh handle from the observed permutation, never its map.
                        slot = mapped["steps"][0]["state"]["heap"].index(second)
                        handle = priority(original, [dict(first, slot=subject), dict(last, slot=slot)], "handle")
                        self.assertEqual(handle["result"], mapped["result"])
                        self.assertEqual(handle["metrics"]["handle_checks"], 2)
                        self.assertEqual(handle["metrics"]["inverse_writes"], 0)
                        keyed = priority(original, [dict(first, target=start[subject]),
                                                    dict(last, target=intermediate[second])], "key")
                        # A multiset suffices to decide the first ambiguous step.
                        if start.count(start[subject]) > 1:
                            fail = 0
                        elif intermediate.count(intermediate[second]) > 1:
                            fail = 1
                        else:
                            fail = None
                        if fail is None:
                            unique_pairs += 1
                            self.assertEqual(keyed["result"], mapped["result"])
                            self.assertEqual(keyed["metrics"]["key_probes"], 2 * n)
                        else:
                            self.assertEqual((keyed["status"], keyed["failed_step"]), ("ambiguous", fail))
                            self.assertEqual(keyed["metrics"]["key_probes"], (fail + 1) * n)
                            self.assertEqual(len(keyed["steps"]), fail)
                            self.assertIsNone(keyed["result"])
        self.assertEqual((pairs, unique_pairs), (7512, 192))

    def test_frozen_counts_and_ties(self):
        answer = priority([2, 5, 5], [update(2, 5, 1), update(2, 1, 6)])
        self.assertEqual(answer["metrics"], dict(setup_writes=3, map_probes=2, key_probes=0,
                         handle_checks=0, comparisons=3, swaps=2, inverse_writes=4, updates=2))
        self.assertEqual([s["after_slot"] for s in answer["steps"]], [0, 2])
        self.assertEqual(answer["result"]["priorities"], [2, 5, 6])
        tied = priority([0, 2, 2], [update(0, 0, 3)])
        self.assertEqual(tied["result"]["heap"], [1, 0, 2])
        self.assertEqual(tied["result"]["minimum_origins"], [1, 2])
        equal = priority([0, 2, 2], [update(0, 0, 2)])
        self.assertEqual(equal["metrics"]["swaps"], 0)
        self.assertEqual(equal["result"]["minimum_origins"], [0, 1, 2])

    def test_failures_stop_without_second_write(self):
        stale = priority([2, 5, 5], [update(2, 5, 1, slot=2), update(2, 1, 6, slot=2)], "handle")
        self.assertEqual((stale["status"], stale["reason"], stale["failed_step"]), ("blocked", "stale_handle", 1))
        self.assertEqual(stale["metrics"]["updates"], 1)
        self.assertEqual(stale["steps"][0]["state"]["priorities"], [2, 5, 1])
        self.assertIsNone(stale["result"])
        for response, reason in [
            (priority([2, 1], []), "invalid_heap"),
            (priority([], [update(0, 0, 1)]), "absent_target"),
            (priority([1], [update(-2, -2, 1)], "key"), "absent_target"),
            (priority([1], [update(0, 1, 1)]), "unchanged"),
            (priority([1], [update(0, 3, 2)]), "wrong_direction"),
            (priority([1], [update(0, 1, 3, slot=2)], "handle"), "stale_handle"),
        ]:
            self.assertEqual((response["status"], response["reason"]), ("blocked", reason))
            self.assertIsNone(response["result"])
            self.assertEqual(response["metrics"]["updates"], 0)
        for response in (priority([None], []), priority([1], [update(None, 1, 2)]),
                         priority([1], [update(0, 1, 2, slot=None)], "handle")):
            self.assertEqual(response["status"], "unknown")
            self.assertIsNone(response["result"])
        self.check_state(priority([], [])["result"], [])

    def test_replay_every_swap_and_inverse_write(self):
        result = priority([0, 2, 3, 6, 8, 5, 9], [update(6, 9, -1), update(6, -1, 10)])
        permutation = list(range(7))
        inverse = list(range(7))
        current = result["initial"]["priorities"].copy()
        pending = False
        for event in result["trace"]:
            kind = event["event"]
            if pending:
                self.assertEqual(kind, "inverse")
            if kind == "direction":
                self.assertEqual(current[event["origin"]], event["old"])
                current[event["origin"]] = event["new"]
            elif kind == "less":
                self.assertEqual(event["decision"], current[event["left"]] < current[event["right"]])
            elif kind == "swap":
                a, b = event["slots"]
                self.assertEqual(event["origins_before"], [permutation[a], permutation[b]])
                permutation[a], permutation[b] = permutation[b], permutation[a]
                pending = True
            elif kind == "inverse":
                for origin, slot in zip(event["origins"], event["slots"], strict=True):
                    inverse[origin] = slot
                self.assertEqual(inverse, [permutation.index(k) for k in range(7)])
                pending = False
        self.assertFalse(pending)
        self.assertEqual(permutation, result["result"]["heap"])
        self.assertEqual(current, result["result"]["priorities"])


class SearchTests(unittest.TestCase):
    def test_every_short_word_and_key(self):
        # Direct enumeration does not use binary search or iterator arithmetic.
        for n in range(6):
            for word in product(range(3), repeat=n):
                values = list(word)
                for key in range(-1, 4):
                    expected = dict(found=key in values, origin=values.index(key) if key in values else None)
                    prefix = sum(x < key for x in values)
                    valid = all(x < key for x in values[:prefix])
                    ordered = values == sorted(values)
                    for access in ("random", "forward"):
                        scan = search(values, key, access, "unsorted", "linear")
                        self.assertEqual(scan["result"], expected)
                        examined = values.index(key) + 1 if key in values else n
                        self.assertEqual(scan["metrics"]["comparisons"], examined)
                        self.assertEqual(scan["metrics"]["advances"], examined - int(key in values))
                        binary = search(values, key, access)
                        if ordered:
                            self.assertEqual(binary["result"], expected)
                            self.assertEqual(binary["boundary"], prefix)
                            metrics = binary["metrics"]
                            self.assertEqual(metrics["equality_tests"], int(prefix < n))
                            self.assertEqual(metrics["setup_advances"], n if access == "forward" else 0)
                            self.assertEqual(metrics["jumps"], 0 if access == "forward" else metrics["order_tests"])
                            self.assertEqual(metrics["advances"], sum(e["event"] == "advance" for e in binary["trace"]))
                        else:
                            self.assertEqual(binary["status"], "blocked")
                            self.assertIsNone(binary["result"])
                        partition = search(values, key, access, "partitioned")
                        if not valid:
                            self.assertEqual(partition["status"], "blocked")
                            self.assertNotIn("boundary", partition)
                        else:
                            self.assertEqual(partition["boundary"], prefix)
                            if prefix == n or word[prefix] == key:
                                self.assertEqual(partition["result"], expected)
                            else:
                                self.assertEqual(partition["status"], "unknown")
                                self.assertIsNone(partition["result"])

    def test_witness_and_preconditions(self):
        for access, counts in [("forward", (4, 3, 0)), ("random", (0, 0, 2))]:
            answer = search([2, 2, 2], 2, access)
            self.assertEqual(answer["result"]["origin"], 0)
            m = answer["metrics"]
            self.assertEqual((m["order_tests"], m["equality_tests"]), (2, 1))
            self.assertEqual((m["advances"], m["setup_advances"], m["jumps"]), counts)
        any_hit = search([2, 2, 2], 2, strategy="any")
        self.assertEqual((any_hit["candidate"], any_hit["result"]), (1, None))
        self.assertEqual(search([2], 2, strategy="any")["result"]["origin"], 0)
        self.assertFalse(search([2], 3, strategy="any")["result"]["found"])
        partial = search([1, 3, 2], 2, order="partitioned")
        self.assertEqual((partial["boundary"], partial["status"]), (1, "unknown"))
        self.assertEqual(search([1, 3, 2], 2, "forward", "unknown", "linear")["result"]["origin"], 2)
        for answer in (search([1, None], 1), search([1], None), search([1], 1, "unknown"),
                       search([1], 1, order="unknown")):
            self.assertEqual(answer["status"], "unknown")
            self.assertIsNone(answer["result"])
            self.assertEqual(answer["metrics"]["comparisons"], 0)
        for answer in (search([1], 1, "forward", strategy="any"), search([1], 1, order="unsorted"),
                       search([1], 1, order="partitioned", strategy="any")):
            self.assertEqual(answer["status"], "blocked")
            self.assertIsNone(answer["result"])


class AppendTests(unittest.TestCase):
    def test_every_prefix(self):
        for n in range(65):
            values = [i % 3 for i in range(n)]
            for policy in ("double", "increment"):
                reply = append(values, policy)
                self.assertEqual(reply["status"], "ok")
                self.assertEqual(reply["result"]["values"], values)
                self.assertEqual(reply["result"]["origins"], list(range(n)))
                for m, step in enumerate(reply["steps"], 1):
                    if policy == "double":
                        cap = 1 << (m - 1).bit_length()
                        total = m + cap - 1
                        before = 0 if m == 1 else (m - 1) + (1 << (m - 2).bit_length()) - 1
                    else:
                        cap = m
                        total = m * (m + 1) // 2
                        before = (m - 1) * m // 2
                    self.assertEqual((step["capacity"], step["prefix_cost"], step["cost"]),
                                     (cap, total, total - before))
                metrics = reply["metrics"]
                self.assertEqual(metrics["insertions"], n)
                self.assertEqual(metrics["copies"], sum(e["event"] == "copy" for e in reply["trace"]))
                self.assertEqual(metrics["total_cost"], metrics["copies"] + n)
                self.assertEqual(reply["scope"]["sequence_budget"], 3*n if policy == "double" else None)
                self.assertIs(reply["scope"]["within_budget"], True if policy == "double" else None)

    def test_preloaded_and_exhausted(self):
        for cap in range(8):
            for size in range(cap + 1):
                items = list(range(size))
                for policy in ("double", "increment", "fixed"):
                    for limit in (cap, 16):
                        req = append([9], policy, items, cap, limit)
                        self.assertEqual(req["scope"]["empty_start"], size == cap == 0)
                        if size == cap and (policy == "fixed" or limit == cap):
                            self.assertEqual(req["status"], "blocked")
                            self.assertIsNone(req["result"])
                            self.assertEqual(req["metrics"]["total_cost"], 0)
                            self.assertIsNone(req["scope"]["within_budget"])
                        else:
                            self.assertEqual(req["result"]["values"], items + [9])
                            self.assertEqual(req["metrics"]["total_cost"], size + 1 if size == cap else 1)
                            if cap:
                                self.assertIsNone(req["scope"]["sequence_budget"])

    def test_frozen_sequence_and_limits(self):
        values = [9, 9, 4, 2, 7, 5]
        doubled = append(values, limit=16)
        self.assertEqual([row["cost"] for row in doubled["steps"]], [1, 2, 3, 1, 5, 1])
        self.assertEqual(doubled["metrics"]["total_cost"], 13)
        self.assertEqual(doubled["metrics"]["peak_slots"], 12)
        self.assertEqual(append(values, "increment")["metrics"]["total_cost"], 21)
        self.assertEqual(append([9], initial=[3]*4, capacity=4)["metrics"]["total_cost"], 5)
        self.assertEqual(append([9], initial=[3]*5, capacity=8)["metrics"]["total_cost"], 1)
        failed = append(values, limit=7)
        self.assertEqual((failed["failed_step"], failed["reason"]), (4, "allocation_limit"))
        self.assertEqual(failed["metrics"]["insertions"], 4)
        self.assertEqual(failed["metrics"]["total_cost"], 7)
        self.assertIsNone(failed["scope"]["sequence_budget"])
        self.assertEqual(append([], initial=[1])["reason"], "size_exceeds_capacity")
        self.assertEqual(append([], capacity=3, limit=2)["reason"], "capacity_exceeds_limit")
        self.assertEqual(append([1], "unknown")["status"], "unknown")
        self.assertIsNone(append([1], "unknown")["result"])


class Inputs(unittest.TestCase):
    def test_strict_shapes_and_bounds(self):
        for operation in OPERATIONS.values():
            for invalid in (None, {}, False, 1.5, [], {"extra": 4}):
                with self.assertRaises(ValueError):
                    operation(invalid)
        for invalid in (False, 1.0, "1", [], {}, -1_000_001, 1_000_001):
            for fn in (lambda: priority([invalid], []),
                       lambda: priority([2], [update(0, 2, 1) | {"value": invalid}]),
                       lambda: priority([2], [update(invalid, 2, 1)]),
                       lambda: search([invalid], 1), lambda: search([2], invalid),
                       lambda: append([invalid]), lambda: append([], capacity=invalid)):
                with self.assertRaises(ValueError):
                    fn()
        for fn in (
            lambda: priority((1,), []), lambda: priority([1]*33, []),
            lambda: priority([], [update(0, 1, 2)]*33), lambda: priority([], [], "other"),
            lambda: priority([1], [update(0, 1, 2)], "handle"),
            lambda: priority([1], [update(0, 1, 2, slot=True)], "handle"),
            lambda: priority([1], [update(0, 1, 2, slot=0)]),
            lambda: priority([1], [update(0, 1, 2) | {"direction": "up"}]),
            lambda: priority([1], [update(32, 1, 2)]), lambda: priority([], [None]),
            lambda: priority([], [update(0, 1, 2), {}]), lambda: search([1]*65, 2),
            lambda: search([], 2, "other"), lambda: search([], 2, strategy="other"),
            lambda: search([], 1, order="guess"), lambda: append([None]),
            lambda: append([], "square"), lambda: append([], initial=[0]*33, capacity=64),
            lambda: append([0]*65), lambda: append([], capacity=-1), lambda: append([], limit=129),
            lambda: OPERATIONS["append"](dict(values=[], initial=[], capacity=0, growth="double", limit=3, n=1))
        ):
            with self.assertRaises(ValueError):
                fn()

    def test_maxima_isolation_and_replay(self):
        requests = dict(
            priority=dict(priorities=[0]*32, locator="map",
                          changes=[update(31, 0, -1), update(31, -1, 0)]*16),
            first_equal=dict(values=[-1_000_000]*64, key=1_000_000, order="sorted",
                             access="forward", strategy="lower_bound"),
            append=dict(initial=[5]*32, capacity=32, growth="increment", values=[6]*64, limit=128))
        for operation, args in requests.items():
            original = deepcopy(args)
            result = OPERATIONS[operation](args)
            self.assertEqual(result["status"], "ok")
            self.assertEqual(args, original)
            self.assertEqual(json.loads(json.dumps(result, allow_nan=False)), result)
            self.assertEqual(result, OPERATIONS[operation](deepcopy(args)))
            result["trace"].clear()
            result["result"].clear()
            self.assertEqual(args, original)
            self.assertTrue(OPERATIONS[operation](args)["trace"])


if __name__ == "__main__":
    unittest.main()
