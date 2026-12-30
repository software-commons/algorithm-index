import unittest
from pathlib import Path

from tools.inventory import ROOT, inspect, read, report


class Inventory(unittest.TestCase):
    def test_current_and_baseline(self):
        coverage = ROOT / "registry/coverage"
        baseline = read(coverage / "snapshots/ai-1.json")
        self.assertEqual(baseline["dispositions"], {"included": 57, "excluded": 6})
        self.assertEqual(sum(baseline["operation_questions"].values()), 162)
        self.assertEqual(sum(baseline["dimension_checks"].values()), 1414)
        actual = report()
        self.assertEqual(actual, read(coverage / "current.json"))
        self.assertLessEqual(baseline["subjects"].keys(), actual["subjects"].keys())

    def test_binding_and_path_controls(self):
        path = Path("ad/ad911155dcbcbe8773edb90c8b99871a.json")
        row = read(ROOT / "registry/candidates" / path)
        with self.assertRaisesRegex(ValueError, "shard"):
            inspect(ROOT, row, Path("00") / path.name)
        row["bindings"]["increase/inverse-updates"] = "pq-decrease--1"
        with self.assertRaisesRegex(ValueError, "binding scope"):
            inspect(ROOT, row, path)
        row["bindings"].clear()
        with self.assertRaisesRegex(ValueError, "claim reference"):
            inspect(ROOT, row, path)

    def test_inverse_updates_do_not_prove_priority_lookup(self):
        path = Path("ad/ad911155dcbcbe8773edb90c8b99871a.json")
        row = read(ROOT / "registry/candidates" / path)
        row["questions"]["increase"]["priority-only"] = "verified"
        row["bindings"]["increase/priority-only"] = "pq-increase--1"
        with self.assertRaisesRegex(ValueError, "question scope"):
            inspect(ROOT, row, path)
