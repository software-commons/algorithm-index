"""Finite checks for the provisional A7 frame comparison."""

from itertools import product
import unittest

from research import dfs_frames as study


traverse = study.load_model()


class Frames(unittest.TestCase):
    def test_same_order_different_parent(self):
        edges = [(0, 1), (0, 2), (1, 2)]
        paths = study.simple_paths(4, edges)
        case = study.compare(traverse, edges, 0, paths)
        self.assertEqual(case["frame"], dict(order=[0, 1, 2], parents=[None, 0, 1, None]))
        self.assertEqual(case["eager"], dict(order=[0, 1, 2], parents=[None, 0, 0, None]))
        self.assertEqual(case["differences"], ["parents"])
        self.assertEqual(study.expected(4, paths, [0])["finished"], [2, 1, 0])

        def wrong_parent(params):
            answer = traverse(params)
            answer["parents"][2] = 0
            return answer

        with self.assertRaisesRegex(ValueError, "disagrees"):
            study.compare(wrong_parent, edges, 0, paths)

    def test_order_changes_and_edge_order_does_not(self):
        edges = [(0, 2), (0, 3), (1, 0), (1, 2)]
        for arcs in (edges, edges[::-1], edges * 2):
            case = study.compare(traverse, arcs, 1, study.simple_paths(4, arcs))
            self.assertEqual(case["frame"], dict(order=[1, 0, 2, 3], parents=[1, None, 0, 0]))
            self.assertEqual(case["eager"], dict(order=[1, 0, 3, 2], parents=[1, None, 1, 0]))
            self.assertEqual(case["differences"], ["order", "parents"])

    def test_no_disagreement_and_no_seed(self):
        edges = [(0, 1), (1, 2), (2, 0), (2, 2)]
        paths = study.simple_paths(4, edges)
        self.assertEqual(study.compare(traverse, edges, 0, paths)["differences"], [])
        self.assertEqual(study.expected(4, paths, [])["order"], [])
        self.assertEqual(study.expected(4, paths, [2, 2, 0, 3])["roots"], [2, 3])

    def test_model_and_enumeration_limits(self):
        raw = (study.ROOT / "algorithm_lab" / "graph.py").read_bytes().replace(b"\r\n", b"\n")
        study.check_model(raw.replace(b"\n", b"\r\n"))
        with self.assertRaisesRegex(ValueError, "model changed"):
            study.check_model(raw + b"\n")
        with self.assertRaisesRegex(ValueError, "four vertices"):
            study.simple_paths(5, [])

    def test_small_forests_against_paths(self):
        requests = repeated = 0
        for n, directed in product(range(4), (True, False)):
            for edges in study.graphs(n, directed, loops=True):
                arcs = edges if directed else edges + [(v, u) for u, v in edges if u != v]
                paths = study.simple_paths(n, arcs)
                for size in range(3):
                    for starts in product(range(n), repeat=size):
                        for scope in ("all", "reachable"):
                            attempts = list(starts) + (list(range(n)) if scope == "all" else [])
                            expected = study.expected(n, paths, attempts)
                            visited = expected["order"]
                            peak = max((expected["depth"][v] + 1 for v in visited), default=0)
                            examined = sum(u in visited for u, _ in arcs)
                            for rep, mode in product(("list", "matrix"), ("dfs-stack", "dfs-recursive")):
                                params = dict(vertices=n, directed=directed, scope=scope, starts=list(starts),
                                              edges=[list(e) for e in reversed(edges)],
                                              representation=rep, algorithm=mode)
                                result = traverse(params)
                                self.assertEqual({k: result[k] for k in expected}, expected, params)
                                self.assertEqual(result["workspace"]["peak_frontier"], peak, params)
                                counters = result["counts"]["traverse"]
                                self.assertEqual(counters["arc"], examined, params)
                                self.assertEqual(counters["cell"], n * len(visited) if rep == "matrix" else 0)
                                self.assertEqual(counters["root_try"], len(attempts), params)
                                self.assertEqual(counters["mark"], len(visited), params)
                                requests += 1
                                repeated += len(set(starts)) != len(starts)
        self.assertEqual((requests, repeated), (61360, 14240))

    def test_four_vertex_comparison(self):
        self.assertEqual(study.census(traverse), dict(
            cases=16384, differences=dict(neither=9984, parents=5376, order_and_parents=1024),
            sha256="487d7fedd2901ae61884ba9ff0597009cb565a1994a664ce5be16609226c0eaf"))
