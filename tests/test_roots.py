"""Bounded questions about the local trace. No outside listing is executed."""
from itertools import product
import unittest

from algorithm_lab.graph import traverse


def trace(starts, edges, *, directed=True, algorithm="bfs-enqueue"):
    return traverse(dict(vertices=3, directed=directed, algorithm=algorithm,
                         representation="list", starts=starts, edges=edges, scope="reachable"))


class RepeatedRoots(unittest.TestCase):
    def test_start_multiplicity(self):
        # The local reference traversal marks distinct roots before expansion.
        for n in range(1, 5):
            for roots in product(range(3), repeat=n):
                for directed in (True, False):
                    starts = list(roots)
                    reduced = list(dict.fromkeys(starts))
                    edges = [[0, 1], [1, 2], [2, 0], [2, 2], [1, 2]]
                    answer = trace(starts, edges, directed=directed)
                    once = trace(reduced, edges, directed=directed)
                    for k in ("parents", "order", "depth", "roots"):
                        self.assertEqual(answer[k], once[k])
                    self.assertEqual(answer["roots"], reduced)
                    self.assertTrue(all(answer["depth"][v] == 0 for v in reduced))
                    events = answer["trace"]["traverse"]
                    first = next(i for i, e in enumerate(events) if e[0] == "pop")
                    self.assertEqual([e[1] for e in events[:first] if e[0] == "push"], reduced)
                    self.assertEqual([e[1] for e in events[:first] if e[0] == "root_try"], starts)
                    self.assertEqual(answer["counts"]["traverse"]["push"], 3)
                    self.assertEqual(answer["counts"]["traverse"]["stale"], 0)

    def test_boundary_of_the_comparison(self):
        # A self-loop is one local arc. The cited undirected listing records two.
        loop = trace([2, 2, 0], [[2, 2]], directed=False)
        self.assertEqual(loop["storage"]["entries"], 1)
        self.assertEqual(loop["counts"]["traverse"]["arc"], 1)
        self.assertEqual(loop["depth"], [0, None, 0])
        self.assertEqual(trace([], [])["order"], [])
        self.assertEqual(trace([2], [[0, 2]])["order"], [2])
        self.assertEqual(trace([2], [[0, 2]], directed=False)["order"], [2, 0])

    def test_late_marking_also_changes_neighbor_scheduling(self):
        edges = [[0, 1], [2, 1]]
        early = trace([2, 2, 0], edges)
        late = trace([2, 2, 0], edges, algorithm="bfs-removal")
        self.assertEqual(early["depth"], late["depth"])
        self.assertEqual(early["counts"]["traverse"]["push"], 3)
        self.assertEqual(late["counts"]["traverse"]["push"], 5)
        self.assertEqual(late["counts"]["traverse"]["stale"], 2)
