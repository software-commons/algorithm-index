"""Integration checks for the pinned reader, development exporter and JSON CLI."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from commons_engine import DataError, encode, parse

from algorithm_index import open_index, query
from tools.projection import project


class Offline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.path = Path(temp.name) / "research.zip"
        cls.path.write_bytes(project())
        cls.engine, cls.files = open_index(cls.path)

    def ask(self, name, **inputs):
        return query(self.engine, self.files, dict(operation=name, inputs=inputs))

    def cli(self, request, status=0):
        process = subprocess.run([sys.executable, "-B", "-m", "algorithm_index",
                                  str(self.path), "-"], input=request, capture_output=True)
        self.assertEqual(process.returncode, status, process.stderr)
        return parse(process.stderr if status else process.stdout)

    def test_deterministic_and_integrity(self):
        self.assertEqual(project(), self.path.read_bytes())
        with self.assertRaises(DataError):
            open_index(self.path, "f" * 64)
        altered = self.path.with_name("changed.zip")
        with ZipFile(self.path) as original, ZipFile(altered, "w") as result:
            for name in original.namelist():
                data = original.read(name)
                if name.endswith("/pq-increase--1.json"):
                    data += b" "
                result.writestr(name, data)
        with self.assertRaises(DataError):
            open_index(altered)

    def test_discovery_and_replay(self):
        self.assertIn("guarantees", self.engine.describe()["operations"])
        request = dict(operation="lookup", inputs=dict(id="lb-forward-advances"))
        response = self.cli(encode(request))
        self.assertEqual(response, self.ask("lookup", id="lb-forward-advances"))
        self.assertEqual(response["replay"], request)
        self.assertEqual(response["qualification"], "unqualified")
        self.assertEqual(response["details"][0]["claim"]["value"], "O(n)")
        self.assertEqual(response["details"][0]["dependencies"][0]["basis"]["id"], "binary-draft")

    def test_scope_and_ambiguity(self):
        args = dict(operation="search", resource="comparisons", model="random-access",
                    quantifier="worst-case", regime="single-search")
        result = self.ask("guarantees", **args)
        self.assertEqual(result["result"]["value"]["matched"], ["lb-index-comparisons--1"])
        self.assertEqual(result["details"][0]["claim"]["value"], "O(log n)")
        self.assertEqual(self.ask("guarantees", **(args | {"model": "linked"}))
                         ["result"]["value"]["matched"], [])
        with self.assertRaisesRegex(DataError, "ambiguous"):
            self.ask("lookup", id="Binary lower bound by index")
        with self.assertRaisesRegex(DataError, "incompatible model"):
            self.ask("compare", left="lb-index-comparisons", right="lb-forward-comparisons")
        self.assertIn("lb-index-partition--1", self.ask("search", query="LOWER BOUND")["result"]["value"])

    def test_invalid(self):
        self.cli(b'{"operation":"missing","inputs":{}}', 3)
        self.cli(b'{"operation":"search","inputs":{"query":"","query":"a"}}', 1)
        for invalid in [0, None, False, [], {}]:
            self.cli(encode(dict(operation="lookup", inputs=dict(id=invalid))), 1)


if __name__ == "__main__":
    unittest.main()
