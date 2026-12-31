"""Integration checks for the pinned reader, development exporter and JSON CLI."""
from hashlib import sha256
from io import BytesIO
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from commons_engine import DataError, Engine, encode, parse, read_package

from algorithm_index import open_index, query
from tools.projection import project
from tools.replay import replay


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

    def test_unavailable_evidence_never_restores_claim_details(self):
        key = "lb-index-comparisons--1"
        doc = read_package(self.path)
        for state in ("withdrawn", "refuted", "unknown", "conflicting", "insufficient", "inapplicable"):
            doc["evidence"][key]["status"] = state
            reader = Engine(doc)
            for operation, inputs in (("lookup", {"id": key}),
                                      ("compare", {"left": key, "right": key})):
                with self.subTest(state=state, operation=operation), self.assertRaisesRegex(
                        DataError, "unavailable or conflicting claim"):
                    query(reader, self.files, dict(operation=operation, inputs=inputs))
            # A supported claim with inapplicable optional fields remains inspectable.
            answer = query(reader, self.files, dict(operation="lookup", inputs={"id": "lb-index-partition"}))
            self.assertEqual(answer["result"]["status"], "unresolved")
            self.assertEqual(answer["details"][0]["claim"]["id"], "lb-index-partition")

    def test_unavailable_condition_blocks_scope_only_match(self):
        doc = read_package(self.path)
        row = next(row for row in doc["records"] if row["id"] == "lb-index-comparisons--1")
        doc["evidence"]["fixture"] = dict(status="withdrawn", locator="fixture", revision="1")
        row["facts"]["conditions"]["evidence"] = ["fixture"]
        args = dict(operation="search", resource="comparisons", model="random-access",
                    quantifier="worst-case", regime="single-search")
        reader = Engine(doc)
        self.assertIn(row["id"], reader.run("guarantees", **args)["value"]["matched"])
        with self.assertRaisesRegex(DataError, "unavailable or conflicting claim"):
            query(reader, self.files, dict(operation="guarantees", inputs=args))

    def test_invalid(self):
        self.cli(b'{"operation":"missing","inputs":{}}', 3)
        self.cli(b'{"operation":"search","inputs":{"query":"","query":"a"}}', 1)
        for invalid in [0, None, False, [], {}]:
            self.cli(encode(dict(operation="lookup", inputs=dict(id=invalid))), 1)


class ResearchKit(unittest.TestCase):
    def test_replay_checks_against_checkout(self):
        import commons_engine

        root = Path(__file__).resolve().parents[1]
        reader = Path(commons_engine.__file__).resolve().parents[1]
        members = {}
        for path in parse((root / "tools/reader-files.json").read_bytes()):
            members[path if "/" in path else "commons_engine/" + path] = (reader / path).read_bytes()
        for path in ("LICENSE", "LICENSE-DATA", "NOTICE", "OFFLINE.md",
                     "algorithm_index/__init__.py", "algorithm_index/__main__.py"):
            members[path] = (root / path).read_bytes().replace(b"\r\n", b"\n")
        members["research.zip"] = project()

        def bundle(files):
            result = BytesIO()
            with ZipFile(result, "w") as kit:
                for name, data in files.items():
                    kit.writestr(name, data)
                kit.writestr("SHA256SUMS", "".join(
                    f"{sha256(raw).hexdigest()}  {name}\n" for name, raw in sorted(files.items())))
            result.seek(0)
            return result

        replay(bundle(members))
        for name in ("LICENSE", "LICENSE-DATA", "NOTICE", "commons_engine/NOTICE", "research.zip"):
            altered = dict(members)
            altered[name] += b" "
            with self.subTest(changed=name), self.assertRaisesRegex(ValueError, "incorrect kit checksums"):
                replay(bundle(altered))
            del altered[name]
            with self.subTest(missing=name), self.assertRaisesRegex(ValueError, "unexpected kit inventory"):
                replay(bundle(altered))


if __name__ == "__main__":
    unittest.main()
