"""Independent finite oracles for A7 and A8."""

import copy
import json
import unittest
from collections import Counter
from itertools import product

from algorithm_lab.graph import OPERATIONS


traverse = OPERATIONS["traverse"]
workload = OPERATIONS["workload"]
GRAPH = dict(vertices=5, edges=[[0, 1], [0, 2], [1, 3], [2, 3], [3, 0]],
             directed=True, representation="list", algorithm="bfs-enqueue",
             starts=[0], scope="reachable")
WORK = dict(values=[3, 1, 3], mutable=True, steps=[
    dict(op="find", key=3), dict(op="find", key=2),
    dict(op="replace", index=0, key=0), dict(op="predecessor", key=3), dict(op="ordered"),
])


def closure(n, edges):
    distances = [[0 if i == j else n + 1 for j in range(n)] for i in range(n)]
    for i, j in edges:
        if i != j:
            distances[i][j] = 1
    for k, i, j in product(range(n), repeat=3):
        distances[i][j] = min(distances[i][j], distances[i][k] + distances[k][j])
    return distances


def depth_order(starts, edges):
    pending = list(reversed(starts))
    result = []
    while pending:
        u = pending.pop()
        if u not in result:
            result.append(u)
            pending.extend(sorted((v for w, v in edges if w == u), reverse=True))
    return result


class GraphTests(unittest.TestCase):
    def test_frozen_example(self):
        for algorithm in ("bfs-enqueue", "bfs-removal", "dfs-stack", "dfs-recursive"):
            r = traverse(GRAPH | dict(algorithm=algorithm))
            c = r["counts"]["traverse"]
            self.assertEqual(c["arc"], 5)
            self.assertEqual(c["push"], c["pop"])
            self.assertEqual(c["stale"], int(algorithm == "bfs-removal"))
            self.assertEqual(c["push"], 4 + c["stale"])
            self.assertEqual(r["parents"], [None, 0, 0, 1, None])
            breadth = algorithm.startswith("bfs")
            self.assertEqual(r["order"], [0, 1, 2, 3] if breadth else [0, 1, 3, 2])
            self.assertEqual(r["workspace"]["peak_frontier"], 2 if breadth else 3)
            for phase, events in r["trace"].items():
                self.assertEqual(Counter(e[0] for e in events), Counter(r["counts"][phase]))
        for scope, cells in [("reachable", 20), ("all", 25)]:
            r = traverse(GRAPH | dict(scope=scope, representation="matrix"))
            self.assertEqual(r["counts"]["traverse"]["cell"], cells)
            self.assertEqual(r["roots"], [0] if scope == "reachable" else [0, 4])

    def test_all_small_graphs(self):
        cases = 0
        for n, directed in product(range(4), (True, False)):
            possible = [(u, v) for u, v in product(range(n), repeat=2) if directed or u <= v]
            for mask in range(1 << len(possible)):
                edges = [e for i, e in enumerate(possible) if mask & (1 << i)]
                arcs = set(edges)
                if not directed:
                    arcs |= {(v, u) for u, v in edges}
                dist = closure(n, arcs)
                for bits in range(1 << n):
                    starts = [i for i in range(n) if bits & (1 << i)]
                    reached = {j for j in range(n) if any(dist[i][j] <= n for i in starts)}
                    for scope in ("reachable", "all"):
                        selected = reached if scope == "reachable" else set(range(n))
                        examined = sum(u in selected for u, _ in arcs)
                        seeds = starts + (list(range(n)) if scope == "all" else [])
                        depth_first = depth_order(seeds, arcs)
                        baseline = {}
                        for rep, alg in product(("list", "matrix"),
                                                ("dfs-recursive", "dfs-stack",
                                                 "bfs-enqueue", "bfs-removal")):
                            p = dict(vertices=n, directed=directed, starts=starts, scope=scope,
                                     representation=rep, algorithm=alg,
                                     edges=[list(e) for e in reversed(edges)])
                            answer = traverse(p)
                            cases += 1
                            counts = answer["counts"]["traverse"]
                            self.assertEqual(set(answer["order"]), selected)
                            self.assertEqual(len(answer["order"]), len(selected))
                            self.assertEqual(set(answer["finished"]), selected)
                            self.assertEqual(counts["visited_init"], n)
                            self.assertEqual(counts["mark"], len(selected))
                            self.assertEqual(counts["arc"], examined)
                            self.assertEqual(counts["cell"], 0 if rep == "list" else n * len(selected))
                            self.assertEqual(answer["counts"]["setup"]["arc_write"], len(arcs))
                            self.assertEqual(answer["storage"]["entries"],
                                             len(arcs) if rep == "list" else n * n)
                            group = alg[:3]
                            forest = [answer[k] for k in ("order", "finished", "roots", "parents", "depth")]
                            self.assertEqual(forest, baseline.setdefault(group, forest))
                            if group == "dfs":
                                self.assertEqual(answer["order"], depth_first)
                            else:
                                for j in reached:
                                    self.assertEqual(answer["depth"][j], min(dist[i][j] for i in starts))
                            for j in selected:
                                parent = answer["parents"][j]
                                if parent is None:
                                    self.assertIn(j, answer["roots"])
                                    self.assertEqual(answer["depth"][j], 0)
                                else:
                                    self.assertIn((parent, j), arcs)
                                    self.assertEqual(answer["depth"][j], answer["depth"][parent] + 1)
        self.assertEqual(cases, 16 * (2 + 8 + 96 + 4608))

    def test_multiplicity_starts_and_empty_components(self):
        p = GRAPH | dict(vertices=4, edges=[[0, 1], [0, 1], [1, 1]],
                         directed=False, starts=[1, 1, 0], algorithm="bfs-removal")
        for rep in ("list", "matrix"):
            r = traverse(p | dict(representation=rep))
            self.assertEqual(r["roots"], [1, 0])
            self.assertEqual(r["order"], [1, 0])
            self.assertEqual(r["counts"]["traverse"]["stale"], 3)
            self.assertEqual(r["counts"]["traverse"]["arc"], 5)
            r = traverse(p | dict(representation=rep, scope="all", starts=[]))
            self.assertEqual(r["roots"], [0, 2, 3])
        self.assertEqual(traverse(p | dict(starts=[]))["order"], [])
        for directed, expected in ((True, [1]), (False, [1, 0])):
            result = traverse(GRAPH | dict(edges=[[0, 1]], starts=[1], directed=directed))
            self.assertEqual(result["order"], expected)

    def test_sparse_dense_and_limits(self):
        for edges in ([[0, 15], [0, 2]], [[u, v] for u, v in product(range(16), repeat=2)]):
            p = GRAPH | dict(vertices=16, edges=edges, scope="all")
            sparse = traverse(p)
            dense = traverse(p | dict(representation="matrix"))
            self.assertEqual(sparse["order"], dense["order"])
            self.assertEqual(sparse["counts"]["traverse"]["arc"], len(edges))
            self.assertEqual(dense["counts"]["traverse"]["cell"], 256)
            self.assertEqual(dense["counts"]["setup"]["cell_init"], 256)
        p = GRAPH | dict(vertices=32, starts=[0] * 64, algorithm="dfs-recursive",
                         edges=[[i, i + 1] for i in range(31)])
        self.assertEqual(traverse(p)["workspace"]["peak_frontier"], 32)


def oracle(values, key):
    equal = [i for i, value in enumerate(values) if value == key]
    below = [value for value in values if value < key]
    return [equal[0] if equal else None, values.index(max(below)) if below else None,
            sorted(range(len(values)), key=values.__getitem__)]


class WorkloadTests(unittest.TestCase):
    def test_frozen_example(self):
        r = workload(WORK)
        self.assertTrue(r["agree"])
        self.assertEqual(r["runs"]["scan"]["answers"], [0, None, 1, [0, 1, 2]])
        self.assertEqual([s["counts"]["compare"] for s in r["trace"]["scan"][:2]], [1, 3])
        setup = r["counts"]["index"]["setup"]
        self.assertEqual((setup["compare"], setup["index_shift"], setup["index_write"]), (2, 1, 3))
        self.assertEqual([s["phase"] for s in r["trace"]["index"]],
                         ["setup", "query", "query", "mutation", "rebuild", "query", "query"])
        for method, steps in r["trace"].items():
            for phase, counts in r["counts"][method].items():
                actual = Counter(e[0] for s in steps if s["phase"] == phase for e in s["events"])
                self.assertEqual(actual, Counter(counts))

    def test_exhaustive_edits(self):
        for n in range(5):
            for seq in product(range(3), repeat=n):
                values = list(seq)
                edits = [(dict(op="insert", index=i, key=1), values[:i] + [1] + values[i:])
                         for i in range(n + 1)]
                for i in range(n):
                    edits.append((dict(op="delete", index=i), values[:i] + values[i + 1:]))
                    edits.append((dict(op="replace", index=i, key=1), values[:i] + [1] + values[i + 1:]))
                for key in range(-1, 4):
                    queries = [dict(op="find", key=key), dict(op="predecessor", key=key), dict(op="ordered")]
                    before = oracle(values, key)
                    for change, edited in edits:
                        p = dict(values=values, mutable=True, steps=queries + [change] + queries)
                        r = workload(p)
                        for run in r["runs"].values():
                            self.assertEqual(run["answers"], before + oracle(edited, key))
                            self.assertEqual(run["final"], edited)
                        self.assertEqual(r["runs"]["index"]["index_builds"], 2)

    def test_workload_changes(self):
        find = dict(op="find", key=15)
        edit = dict(op="replace", index=0, key=0)
        p = dict(values=list(range(16)), mutable=True, steps=[])
        for steps, scan, indexed in [([find], 16, 20), ([find, find], 32, 25),
                                      ([find, edit, find], 32, 40)]:
            r = workload(p | dict(steps=steps))
            self.assertEqual([sum(x["compare"] for x in r["counts"][method].values())
                              for method in ("scan", "index")], [scan, indexed])
        self.assertEqual(workload(p)["runs"]["index"]["index_builds"], 0)
        self.assertEqual(workload(p | dict(steps=[edit] * 32))["runs"]["index"]["index_builds"], 0)
        self.assertEqual(workload(p | dict(steps=[find], mutable=False))["status"], "observed")
        denied = workload(p | dict(steps=[find, edit], mutable=False))
        self.assertEqual((denied["status"], denied["runs"], denied["trace"]), ("blocked", {}, {}))
        r = workload(p | dict(values=[2, 2, 1],
                              steps=[dict(op="predecessor", key=3), dict(op="ordered")]))
        self.assertEqual(r["runs"]["index"]["answers"], [0, [2, 0, 1]])


class ProtocolTests(unittest.TestCase):
    def test_pure_json(self):
        for fn, params in ((traverse, GRAPH), (workload, WORK)):
            before = copy.deepcopy(params)
            answer = fn(params)
            self.assertEqual(before, params)
            self.assertEqual(json.loads(json.dumps(answer, allow_nan=False)), fn(before))
            self.assertTrue(answer["withheld"])
            for malformed in (None, [], {}, params | {"extra": 0}):
                with self.assertRaises(ValueError):
                    fn(malformed)

    def test_graph_rejection(self):
        for delta in [dict(vertices=True), dict(vertices=33), dict(vertices=-1),
                      dict(directed=1), dict(edges=[[0, False]]), dict(edges=[[1, 5]]),
                      dict(edges=[[0, 1, 2]]), dict(edges=[[0, 1]] * 257), dict(edges=[(1, 2)]),
                      dict(algorithm="unknown"), dict(representation=None), dict(scope="weak"),
                      dict(starts=[-1]), dict(starts=[0] * 65), dict(starts=[2.0])]:
            with self.assertRaises(ValueError):
                traverse(GRAPH | delta)

    def test_workload_rejection(self):
        for delta in [dict(values=[1] * 33), dict(values=[True]), dict(values=[1_000_001]),
                      dict(steps=[dict(op="ordered")] * 33), dict(mutable=1), dict(steps=[None]),
                      dict(steps=[dict(op="find")]), dict(steps=[dict(op="erase")]),
                      dict(steps=[dict(op="ordered", key=1)]), dict(steps=[dict(op="find", key=1.0)]),
                      dict(steps=[dict(op="delete", index=True)]),
                      dict(steps=[dict(op="delete", index=1), dict(op="replace", index=2, key=0)]),
                      dict(values=[0] * 32, steps=[dict(op="insert", index=32, key=1)])]:
            with self.assertRaises(ValueError):
                workload(WORK | delta)


if __name__ == "__main__":
    unittest.main()
