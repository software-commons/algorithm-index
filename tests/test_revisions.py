"""A9. Reference histories and bounded changes, independent of the eligibility gate."""
from copy import deepcopy
from itertools import combinations
from unittest import TestCase
from unittest.mock import patch

from algorithm_lab import digest, encode, parse
from algorithm_lab.revisions import impact
from tools.trace_snapshot import snapshot
from tools.inventory import ROOT as REPO, dispositions

T0 = "2026-12-30T00:00:00Z"
T1 = "2026-12-30T00:00:01Z"
T2 = "2026-12-30T00:00:02Z"
ROOT = "source/a--1"
OTHER = "source/a--2"
LEFT = "claim/l--1"
RIGHT = "claim/r--1"
TOP = "claim/top--1"
SEPARATE = "claim/s--1"


def node(label, due="2027-12-30T00:00:00Z", inputs=None):
    return dict(sha256=digest(label), due=due, inputs=inputs or {})


def diamond():
    return dict(format="ai-1/revisions/1", questions={"diamond": TOP, "isolated": SEPARATE},
                nodes={ROOT: node("a"), OTHER: node("a"),
                       LEFT: node("l", inputs={ROOT: ["support"]}),
                       RIGHT: node("r", inputs={ROOT: ["corroboration"]}),
                       TOP: node("t", inputs={LEFT: ["premise"], RIGHT: ["premise"]}),
                       SEPARATE: node("s", inputs={OTHER: ["support"]})})


def request(graph, incidents=(), at=T1):
    return dict(snapshot=graph, pin=digest(graph), incidents=list(incidents), at=at)


def event(target, kind="withdrawn"):
    return dict(target=target, kind=kind, at=T1)


class ImpactTests(TestCase):
    def test_changed_source_decisions(self):
        original = snapshot()
        current = dispositions(REPO)
        key = ("source", "key-count", 1)
        with patch("tools.trace_snapshot.dispositions", return_value=current):
            current[key] = dict(evidence="supported", verification="independently-reviewed")
            changed = snapshot()
            self.assertNotEqual(digest(original), digest(changed))
            self.assertEqual([k for k in original["nodes"] if original["nodes"][k] != changed["nodes"][k]],
                             ["source/key-count--1"])
            for field, flags in (("evidence", ("refuted", "insufficient", "conflicting", "superseded")),
                                 ("verification", ("invalidated", "review-failed"))):
                for state in flags:
                    current[key] = dict(evidence="supported", verification="independently-reviewed")
                    current[key][field] = state
                    with self.subTest(state=state), self.assertRaisesRegex(ValueError, "inactive source"):
                        snapshot()

    def test_incident_and_edge_output_cannot_mutate_request(self):
        item = event(ROOT)
        data = request(diamond(), [item])
        before = encode(data)
        result = impact(data)
        result["incidents"][digest(item)]["kind"] = "disputed"
        result["affected"][LEFT]["via"][ROOT].clear()
        self.assertEqual(encode(data), before)

    def test_real_inventory_replay_without_qualification(self):
        data = snapshot()
        self.assertEqual(len(data["questions"]), 73)
        self.assertEqual(len(data["nodes"]), 89)
        key = "source/key-count--1"
        revised = dict(event(key, "revised"), successor="source/key-count--2", sha256="b" * 64)
        old = request(data, [revised], T0)
        historical = encode(impact(old))
        self.assertEqual(historical, encode(impact(request(data, at=T0))))
        result = impact(request(data, [revised]))
        self.assertEqual(len(result["withheld"]), 6)
        self.assertTrue(all(answer.startswith("claim/count-reverse-") for answer in result["withheld"].values()))
        self.assertEqual(len(result["unchanged"]), 67)
        self.assertIsNone(result["qualification"])
        single = impact(request(data, [event("claim/count-reverse-comparisons--1")]))
        self.assertEqual(len(single["unchanged"]), 72)
        self.assertEqual(historical, encode(impact(parse(encode(old)))))

    def test_linked_sequence_source_withholds_only_indexed_questions(self):
        data = snapshot()
        dimensions = {"position", "predecessor", "failure"}
        expected = {
            f"claim/p1-dll-{op}-{dim}--1"
            for op in ("index", "insert", "remove") for dim in dimensions
        } | {"claim/p1-dll-insert-allocation--1"}
        removed = event("source/p1-dll--1")
        result = impact(request(data, [removed]))
        self.assertEqual(set(result["withheld"].values()), expected)
        remaining = set(result["unchanged"].values())
        self.assertEqual(len(remaining), 63)
        self.assertEqual(remaining | expected, set(data["questions"].values()))
        self.assertIsNone(result["qualification"])
        ring = event("source/p1-ring--1")
        both = impact(request(data, [removed, ring]))
        only_ring = impact(request(data, [ring]))
        self.assertEqual(set(both["withheld"].values()),
                         expected | set(only_ring["withheld"].values()))
        self.assertEqual(len(both["unchanged"]), 53)
        self.assertEqual(impact(request(data, [ring, removed])), both)

    def test_ring_source_does_not_withdraw_the_traversal_queue(self):
        data = snapshot()
        groups = {"enqueue": ("capacity", "copy", "allocation", "wraparound"),
                  "dequeue": ("capacity", "copy", "allocation", "wraparound", "underflow"),
                  "peek": ("underflow",)}
        affected = {f"claim/p1-ring-{op}-{dim}--1"
                    for op, dims in groups.items() for dim in dims}
        ring = event("source/p1-ring--1")
        result = impact(request(data, [ring]))
        self.assertEqual(set(result["withheld"].values()), affected)
        self.assertEqual(len(result["unchanged"]), 63)
        self.assertIsNone(result["qualification"])
        frontiers = {f"claim/p6-ms-{v}-frontier--1" for v in ("d", "u")}
        self.assertTrue(frontiers <= set(result["unchanged"].values()))
        combined = impact(request(data, [ring, event("source/p6-queue--1")]))
        self.assertEqual(set(combined["withheld"].values()), affected | frontiers)
        self.assertEqual(len(combined["unchanged"]), 61)

    def test_chain_and_traversal_have_distinct_queue_dependencies(self):
        data = snapshot()
        rebuild = {f"claim/p3-chain-rebuild-{key}--1"
                   for key in ("map", "occupancy", "collisions")}
        frontiers = {f"claim/p6-ms-{v}-frontier--1" for v in ("d", "u")}
        chain = {c for c in data["questions"].values() if c.startswith("claim/p3-chain-")}
        self.assertEqual(len(chain), 19)
        sources = {"p3-chain-table--1": chain, "p3-chain-list--1": chain,
                   "p6-queue--1": frontiers, "p6-queue--2": rebuild}
        for bits in range(1, 1 << len(sources)):
            selected = [s for i, s in enumerate(sources) if bits & (1 << i)]
            removed = set().union(*(sources[s] for s in selected))
            events = [event("source/" + s) for s in selected]
            result = impact(request(data, events))
            self.assertEqual(set(result["withheld"].values()), removed)
            self.assertEqual(set(result["unchanged"].values()), set(data["questions"].values()) - removed)
            self.assertIsNone(result["qualification"])

    def test_graph_scope_and_withdrawal(self):
        data = snapshot()
        groups = {}
        for direction in ("d", "u"):
            groups[direction] = {
                f"claim/p6-ms-{direction}-{name}--1"
                for name in ("direction", "starts", "frontier", "initialization")
            }
        frontiers = {f"claim/p6-ms-{v}-frontier--1" for v in ("d", "u")}
        sources = {"p6-ms-d": groups["d"], "p6-digraph": groups["d"],
                   "p6-ms-u": groups["u"], "p6-graph": groups["u"], "p6-queue": frontiers}
        original = set(data["questions"].values()) - groups["d"] - groups["u"]
        self.assertEqual(len(original), 65)
        for bits in range(1, 1 << len(sources)):
            selected = [s for i, s in enumerate(sources) if bits & (1 << i)]
            expected = set().union(*(sources[s] for s in selected))
            events = [event("source/" + s + "--1") for s in selected]
            result = impact(request(data, events))
            self.assertEqual(set(result["withheld"].values()), expected)
            self.assertEqual(set(result["unchanged"].values()), set(data["questions"].values()) - expected)
            self.assertTrue(original <= set(result["unchanged"].values()))
            self.assertIsNone(result["qualification"])

    def test_both_diamond_arms_and_multiple_causes(self):
        events = [event(ROOT, "disputed"), event(ROOT)]
        current = request(diamond(), events)
        before = encode(current)
        result = impact(current)
        self.assertEqual(result["withheld"], {"diamond": TOP})
        self.assertEqual(result["unchanged"], {"isolated": SEPARATE})
        self.assertEqual(set(result["affected"][TOP]["via"]), {LEFT, RIGHT})
        self.assertEqual(set(result["affected"][ROOT]["direct"]), {digest(e) for e in events})
        self.assertEqual(encode(current), before)
        current["snapshot"]["nodes"] = dict(reversed(list(current["snapshot"]["nodes"].items())))
        self.assertEqual(impact(current), result)
        self.assertEqual(impact(request(diamond(), [event(OTHER)]))["unchanged"], {"diamond": TOP})

    def test_all_subsets_of_changed_revisions(self):
        data = diamond()
        for count in range(7):
            for subset in combinations(data["nodes"], count):
                expected = set()
                if set(subset) & {ROOT, LEFT, RIGHT, TOP}:
                    expected.add("diamond")
                if set(subset) & {OTHER, SEPARATE}:
                    expected.add("isolated")
                result = impact(request(data, map(event, subset)))
                self.assertEqual(set(result["withheld"]), expected)
                self.assertEqual(set(result["unchanged"]), data["questions"].keys() - expected)

    def test_withdrawal_and_deadline(self):
        data = diamond()
        data["nodes"][ROOT]["due"] = T1
        self.assertFalse(impact(request(data, at=T1))["affected"])
        self.assertEqual(impact(request(data, at=T2))["affected"][ROOT]["direct"], ["past-due"])
        self.assertFalse(impact(request(data, [event(ROOT)], at=T0))["affected"])
        self.assertIn(ROOT, impact(request(data, [event(ROOT)], at=T1))["affected"])
        self.assertEqual(len(impact(request(data, [event(ROOT)], at=T2))["affected"][ROOT]["direct"]), 2)

    def test_context_triggers_review_without_supplying_support(self):
        data = diamond()
        data["nodes"][LEFT]["inputs"][OTHER] = ["context"]
        result = impact(request(data, [event(OTHER)]))
        self.assertEqual(result["affected"][LEFT]["via"], {OTHER: ["context"]})
        self.assertEqual(set(result["withheld"]), {"isolated", "diamond"})
        del data["nodes"][LEFT]["inputs"][ROOT]
        with self.assertRaisesRegex(ValueError, "unsupported claim"):
            impact(request(data))

    def test_source_upstream(self):
        data = diamond()
        data["nodes"][ROOT]["inputs"][OTHER] = ["upstream"]
        result = impact(request(data, [event(OTHER)]))
        self.assertEqual(len(result["affected"]), 6)
        self.assertEqual(result["affected"][ROOT]["via"], {OTHER: ["upstream"]})

    def test_refuse_bad_graphs(self):
        data = diamond()
        changed = request(deepcopy(data))
        changed["snapshot"]["nodes"][ROOT]["sha256"] = "a" * 64
        with self.assertRaisesRegex(ValueError, "stale snapshot"):
            impact(changed)
        bad = deepcopy(data)
        bad["nodes"][LEFT]["inputs"][TOP] = ["premise"]
        with self.assertRaises(ValueError):
            impact(request(bad))
        del data["nodes"][ROOT]
        with self.assertRaisesRegex(ValueError, "missing prerequisite"):
            impact(request(data))
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            parse(b'{"nodes": {}, "nodes": {}}')

    def test_refuse_bad_incidents(self):
        updated = dict(event(ROOT, "revised"), successor=OTHER, sha256=digest("a"))
        self.assertEqual(len(impact(request(diamond(), [updated]))["withheld"]), 1)
        for row in (event("source/new--1"), event(ROOT, "rechecked"), dict(updated, sha256="0" * 64),
                    dict(updated, successor=ROOT), dict(updated, successor="claim/a--3"),
                    dict(updated, at="2026-12-33T00:00:00Z"), dict(updated, target=OTHER)):
            with self.subTest(change=row), self.assertRaises(ValueError):
                impact(request(diamond(), [row]))
        with self.assertRaisesRegex(ValueError, "repeated incident"):
            impact(request(diamond(), [updated, updated]))
        with self.assertRaisesRegex(ValueError, "conflicting successor digest"):
            impact(request(diamond(), [dict(updated, successor="source/a--3"),
                                       dict(updated, successor="source/a--3", sha256="1" * 64)]))
