"""Independent finite oracles for the AI-1 cost and sorting exercises."""

from copy import deepcopy
from fractions import Fraction
from itertools import permutations, product
import json
import unittest

from algorithm_lab.bounds import OPERATIONS


def _ratio(value):
    return Fraction(value["numerator"], value["denominator"])


def _depths(order, depth=0):
    """Partition the insertion order by root value without building or searching a tree."""
    if not order:
        return {}
    root = order[0]
    return {root: depth, **_depths([x for x in order if x < root], depth + 1),
            **_depths([x for x in order if x > root], depth + 1)}


def _merge_budget(origins, lo, hi):
    """One side runs out at the earlier last appearance in the desired order."""
    if hi - lo <= 1:
        return 0, 0, 1
    mid = (lo + hi) // 2
    local = [i for i in origins if lo <= i < hi]
    a = max(j for j, tag in enumerate(local) if tag < mid)
    b = max(j for j, tag in enumerate(local) if tag >= mid)
    left = _merge_budget(origins, lo, mid)
    right = _merge_budget(origins, mid, hi)
    return (left[0] + right[0] + min(a, b) + 1, left[1] + right[1] + hi - lo,
            1 + max(left[2], right[2]))


class Costs(unittest.TestCase):
    def test_frozen_probe(self):
        bound = OPERATIONS["bound"]
        data = dict(kind="probe", slots=["live", "deleted", "empty", "empty"],
                    weights=[1] * 4, request="worst", evidence="expected", limit=3)
        out = bound(data)
        self.assertEqual(out["status"], "insufficient")
        self.assertEqual(out["result"]["costs"], [3, 2, 1, 1])
        self.assertEqual(_ratio(out["result"]["expected"]), Fraction(7, 4))
        self.assertEqual(_ratio(out["result"]["live_load"]), Fraction(1, 4))
        self.assertEqual(_ratio(out["result"]["used_load"]), Fraction(1, 2))
        refuted = bound(dict(data, limit=2))
        self.assertEqual(refuted["status"], "refuted")
        self.assertEqual(refuted["result"]["witness"], {"event_index": 0})
        self.assertEqual(refuted["result"]["gaps"], ["different quantifier"])
        data.update(request="expected", limit=2)
        self.assertEqual(bound(data)["status"], "satisfied")
        self.assertEqual(bound(dict(data, weights=[1, 0, 0, 0]))["status"], "refuted")
        absent = {k: v for k, v in data.items() if k != "weights"}
        self.assertEqual(bound(absent)["status"], "unresolved")
        self.assertIsNone(bound(absent)["result"]["expected"])
        data["slots"][1] = "empty"
        self.assertEqual(bound(data)["result"]["costs"], [2, 1, 1, 1])

    def test_all_small_tables(self):
        for n in range(1, 6):
            weights = list(range(1, n + 1))
            for slots in product(("live", "deleted", "empty"), repeat=n):
                empty = [index for index, state in enumerate(slots) if state == "empty"]
                costs = [min(((i - home) % n + 1 for i in empty), default=n)
                         for home in range(n)]
                args = dict(kind="probe", slots=list(slots), request="expected", evidence="expected",
                            weights=weights, limit=2)
                out = OPERATIONS["bound"](args)
                expected = Fraction(sum(w * c for w, c in zip(weights, costs)), sum(weights))
                self.assertEqual(out["status"], "satisfied" if expected <= 2 else "refuted")
                self.assertEqual(out["counts"]["probes"], sum(costs))
                self.assertEqual(out["result"]["costs"], costs)
                self.assertEqual(out["result"]["worst"], max(costs))
                self.assertEqual(_ratio(out["result"]["expected"]), expected)
                for i, event in enumerate(out["events"]):
                    self.assertEqual(event["path"], [(i+j) % n for j in range(costs[i])])
                    self.assertEqual(event["stop"], "empty" if empty else "exhausted")

    def test_worst_is_independent_of_distribution(self):
        args = dict(kind="probe", slots=["empty", "live", "deleted"], request="worst",
                    evidence="worst", limit=2, weights=[1, 0, 0])
        out = OPERATIONS["bound"](args)
        self.assertEqual(out["status"], "refuted")
        self.assertEqual(_ratio(out["result"]["expected"]), 1)
        self.assertEqual(out["events"][out["result"]["witness"]["event_index"]]["path"], [1, 2, 0])

    def test_tree_shapes(self):
        for n in range(1, 6):
            for order in permutations(range(n)):
                args = dict(kind="tree", keys=list(order), request="worst", evidence="worst", limit=2)
                out = OPERATIONS["bound"](args)
                depths = _depths(order)
                expected = [depths[x] + 1 for x in order]
                self.assertEqual(out["status"], "satisfied" if max(expected) <= 2 else "refuted")
                self.assertEqual(out["result"]["height_edges"], max(depths.values()))
                self.assertEqual(out["result"]["costs"], expected)
                self.assertEqual(out["counts"]["setup_comparisons"], sum(depths.values()))
                self.assertEqual(out["counts"]["lookup_comparisons"], sum(expected))
                self.assertEqual([event["path"][-1] for event in out["events"][n:]], list(order))
                weights = [1] + [0] * (n - 1)
                weighted = OPERATIONS["bound"](dict(args, weights=weights))
                self.assertEqual(_ratio(weighted["result"]["expected"]), 1)
                self.assertEqual(weighted["status"], out["status"])
        args = dict(kind="tree", keys=[2, 1, 3], request="worst", evidence="worst", limit=2)
        self.assertEqual(OPERATIONS["bound"](args)["result"]["costs"], [1, 2, 2])
        args["keys"] = [1, 2, 3]
        self.assertEqual(OPERATIONS["bound"](args)["result"]["costs"], [1, 2, 3])


class TaggedSorts(unittest.TestCase):
    def test_ternary_words(self):
        cases = 0
        for n in range(7):
            for word in product(range(3), repeat=n):
                cases += 1
                for stable in (True, False):
                    tags = sorted(range(n), key=lambda i: (word[i], i if stable else -i))
                    outputs = [
                        OPERATIONS["merge"](dict(keys=list(word), ties="left" if stable else "right")),
                        OPERATIONS["counting"](dict(keys=list(word), k=3,
                                                    scatter="reverse" if stable else "forward")),
                    ]
                    for out in outputs:
                        result = out["result"]
                        self.assertEqual(result["origins"], tags)
                        self.assertEqual(result["items"], [[word[i], i] for i in tags])
                        self.assertEqual(result["stable_on_input"], stable or len(set(word)) == n)
                        self.assertTrue(result["ordered"] and result["permutation"])
                        self.assertEqual(out["counts"]["output_slots"], n)
                        self.assertEqual(out["status"], "traced")
                        if not result["stable_on_input"]:
                            a, b = result["reversed_pair"]
                            self.assertGreater(a, b)
                            self.assertEqual(word[a], word[b])
                    comparisons, writes, frames = _merge_budget(tags, 0, n)
                    merge = outputs[0]["counts"]
                    self.assertEqual(merge["key_comparisons"], comparisons)
                    self.assertEqual(merge["buffer_writes"], writes)
                    self.assertEqual(merge["copy_back_writes"], writes)
                    self.assertEqual(merge["peak_frames"], frames)
                    self.assertEqual(merge["workspace_slots"], n if n > 1 else 0)
                    count = outputs[1]["counts"]
                    self.assertEqual(count["key_comparisons"], 0)
                    for metric in ("increments", "decrements", "output_writes"):
                        self.assertEqual(count[metric], n)
        self.assertEqual(cases, 1093)

    def test_range_and_policy_changes(self):
        keys = [2, 1, 1, 0]
        for tie, cost, tags in (("left", 5, [3, 1, 2, 0]), ("right", 4, [3, 2, 1, 0])):
            out = OPERATIONS["merge"](dict(keys=keys, ties=tie))
            self.assertEqual(out["result"]["origins"], tags)
            self.assertEqual(out["counts"]["key_comparisons"], cost)
            self.assertEqual(out["counts"]["copy_back_writes"], 8)
            reverse = OPERATIONS["merge"](dict(keys=[3, 2, 1, 0], ties=tie))
            self.assertEqual(reverse["counts"]["key_comparisons"], 4)
            for k in (3, 4, 1024):
                run = OPERATIONS["counting"](dict(keys=keys, k=k, scatter="reverse" if tie=="left" else "forward"))
                self.assertEqual(run["result"]["origins"], tags)
                self.assertEqual(run["counts"]["prefix_additions"], k - 1)
                self.assertEqual(run["counts"]["counter_initializations"], k)
                self.assertEqual(run["counts"]["workspace_slots"], k)
        for op, args in [("merge", dict(keys=keys, ties=None)), ("counting", dict(keys=keys, scatter=None, k=3))]:
            self.assertEqual(OPERATIONS[op](args)["status"], "unresolved")


class Premises(unittest.TestCase):
    scope = dict(operation="merge-left", model="comparison", resource="comparisons",
                 regime="distinct", quantifier="worst", expression="n log n")

    def check(self, relation, records, status):
        out = OPERATIONS["guarantee"](dict(request=dict(self.scope, relation=relation), records=records))
        self.assertEqual(out["status"], status, (relation, records, out))
        return out

    def test_directions(self):
        high = dict(self.scope, relation="upper", state="assumed")
        low = dict(high, relation="lower")
        tight = dict(high, relation="tight")
        self.check("tight", [high], "insufficient")
        self.check("tight", [low], "insufficient")
        self.check("tight", [low, high], "matched")
        self.check("upper", [low], "insufficient")
        for rel in ("upper", "lower", "tight"):
            self.check(rel, [tight], "matched")
            self.check(rel, [], "insufficient")
            self.check(rel, None, "unresolved")
            self.check(rel, [dict(tight, state="unknown")], "unresolved")
            self.check(rel, [dict(tight, state="withdrawn")], "unresolved")
        self.check("tight", [high, dict(low, state="refuted")], "refuted")
        self.check("tight", [high, dict(low, state="withdrawn")], "unresolved")
        self.check("upper", [high, dict(low, state="refuted")], "matched")
        self.check("upper", [high, dict(high, state="refuted")], "unresolved")
        self.check("lower", [dict(tight, state="refuted")], "insufficient")
        self.check("tight", [dict(tight, state="refuted")], "refuted")
        self.check("tight", [low, high, dict(tight, state="refuted")], "unresolved")

    def test_scope_must_match(self):
        changes = dict(operation="merge-right", model="direct", resource="slots",
                       regime="equal", quantifier="expected", expression="n")
        for field, different in changes.items():
            row = dict(self.scope, relation="tight", state="assumed")
            row[field] = different
            out = self.check("lower", [row], "insufficient")
            self.assertEqual(out["events"][0]["scope_mismatch"], [field])
        wrong = dict(self.scope, relation="upper", state="refuted", quantifier="amortized")
        self.check("upper", [wrong], "insufficient")


class Contract(unittest.TestCase):
    def test_pure_bounded_json(self):
        cases = {
            "merge": dict(keys=list(range(64)), ties="right"),
            "counting": dict(keys=[1023] * 64, k=1024, scatter="reverse"),
            "bound": dict(kind="tree", keys=list(range(32)), request="worst", evidence="worst", limit=32),
            "guarantee": dict(request=dict(Premises.scope, relation="tight"), records=[]),
        }
        for name, args in cases.items():
            original = deepcopy(args)
            first = OPERATIONS[name](args)
            self.assertTrue(first["preconditions"])
            self.assertEqual(first, json.loads(json.dumps(first, allow_nan=False)))
            self.assertEqual(first, OPERATIONS[name](args))
            first["result"].clear()
            first["events"].clear()
            self.assertTrue(OPERATIONS[name](args)["result"])
            self.assertEqual(original, args)
            for bad in (None, [], dict(args, extra=True), {}):
                with self.assertRaises(ValueError):
                    OPERATIONS[name](bad)

    def test_invalid_fields(self):
        tree = dict(kind="tree", keys=[1], request="expected", evidence="expected", limit=1)
        probe = dict(tree, kind="probe")
        del probe["keys"]
        request = dict(Premises.scope, relation="tight")
        invalid = {
            "bound": [dict(tree, keys=v) for v in ([], [True], [1, 1], [1.0], list(range(33)))]
                     + [dict(tree, weights=v) for v in ([1, 2], [0], [True], [1.0], [-1], [1_000_001], None)]
                     + [dict(probe, slots=v) for v in ([], ["unknown"], ["live"]*33, [None])]
                     + [dict(tree, request="best"), dict(tree, limit=True), dict(tree, evidence="amortized")],
            "merge": [dict(keys=v, ties="left") for v in ([False], [1.5], [0]*65, ["0"], [-1_000_001])]
                     + [dict(keys=[], ties=[])],
            "counting": [dict(keys=[2], k=k, scatter="forward") for k in (2, 0, -1, True, 1025, "3")]
                        + [dict(keys=v, k=1, scatter=None) for v in ([-1], [False], [0]*65)],
            "guarantee": [dict(request=request, records=v) for v in ([{}], [request], "missing", [{}]*33)]
                         + [dict(request=dict(request, model=v), records=[]) for v in ("", "a"*97, [], " abi")],
        }
        for operation, cases in invalid.items():
            for case in cases:
                with self.assertRaises(ValueError, msg=repr(case)):
                    OPERATIONS[operation](case)


if __name__ == "__main__":
    unittest.main()
