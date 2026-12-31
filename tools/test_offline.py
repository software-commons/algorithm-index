"""Integration checks for the pinned reader, development exporter and JSON CLI."""
from hashlib import sha256
from io import BytesIO
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from commons_engine import DataError, Engine, digest, encode, package_bytes, parse, read_package

from algorithm_index import open_index, query
from algorithm_index.withdrawal import simulate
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

    def test_documented_withdrawals_pin_the_current_knowledge(self):
        import shlex

        root = Path(__file__).resolve().parents[1]
        documents = ("OFFLINE.md", "research/circular-queue.md",
                     "research/separate-chaining.md")
        checked = 0
        for name in documents:
            for line in (root / name).read_text(encoding="utf-8").splitlines():
                if not line.startswith("python -B -m algorithm_index research.zip ") or "--digest" not in line:
                    continue
                args = shlex.split(line)
                with self.subTest(document=name, command=line):
                    self.assertEqual(args[6], "--digest")
                    self.assertEqual(args[7], self.engine.identity["sha256"])
                    self.assertEqual(args[8], "--without-source")
                    result = simulate(self.path, parse(args[5].encode()),
                                      expected=args[7], without_sources=[args[9]])
                    self.assertEqual(result["qualification"], "unqualified")
                    self.assertEqual(result["replay"]["without_sources"], [args[9]])
                    checked += 1
        self.assertEqual(checked, 5)

    def test_single_digest_and_repeatable_source_removal(self):
        command = [sys.executable, "-B", "-m", "algorithm_index", self.path, "-"]
        pin = self.engine.identity["sha256"]
        request = encode(dict(operation="search", inputs=dict(query="p6-ms")))
        for options in (["--digest", "0" * 64, "--digest=" + pin],
                        ["--digest=" + pin, "--digest", pin], ["--dig", pin],
                        ["--help=private-example"], ["--dig=private-example"], ["--dig", "private-example"]):
            with self.subTest(options=options):
                result = subprocess.run(command + options, input=request, capture_output=True, timeout=30)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(result.stdout, b"")
                self.assertIn(b"usage:", result.stderr)
                self.assertNotIn(b"private-example", result.stderr)
        sources = ["p6-queue--1", "p6-ms-d--1"]
        result = subprocess.run(command + ["--digest=" + pin, "--without-source", sources[0],
                                           "--without-source", sources[1]],
                                input=request, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(parse(result.stdout), self.scenario(sources, "search", query="p6-ms"))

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

    def scenario(self, sources, operation, /, **inputs):
        return simulate(self.path, dict(operation=operation, inputs=inputs),
                        expected=self.engine.identity["sha256"], without_sources=sources)

    def test_source_removal_splits_the_frontier_filter(self):
        args = dict(operation="traverse", dimension="frontier")
        both = ["p6-ms-d-frontier--1", "p6-ms-u-frontier--1"]
        before = self.ask("filter", **args)
        self.assertEqual(before["result"]["value"]["matched"], both)
        run = self.scenario(["p6-digraph--1"], "filter", **args)
        projected = run["answer"]
        self.assertEqual(projected["result"]["value"]["matched"], both[1:])
        self.assertEqual(projected["result"]["value"]["unresolved"], sorted(run["affected"]))
        self.assertEqual(projected["details"], before["details"][1:])
        self.assertEqual(projected["result"]["status"], "unresolved")
        self.assertEqual(run["qualification"], "unqualified")
        self.assertNotEqual(projected["result"]["identity"]["sha256"], run["base"]["sha256"])
        self.assertEqual(run, simulate(self.path, **run["replay"]))
        self.assertEqual(before, self.ask("filter", **args))

    def test_overlap_and_discovery(self):
        sources = ["p6-queue--1", "p6-ms-d--1"]
        run = self.scenario(sources, "search", query="p6-ms")
        self.assertEqual(run, self.scenario(sources[::-1], "search", query="p6-ms"))
        self.assertEqual(len(run["affected"]), 5)
        self.assertEqual(len(run["answer"]["result"]["value"]), 8)
        self.assertEqual(run["answer"]["result"]["status"], "unresolved")
        reasons = run["affected"]["p6-ms-d-frontier--1"]
        self.assertEqual(sorted(item["source"] for item in reasons), sorted(sources))
        self.assertTrue(all(item["locator"] and item["dependency"] for item in reasons))
        control = self.scenario(["array-cornell--1"], "lookup", id="doubling-call")
        self.assertEqual(control["affected"], {})
        self.assertEqual(control["answer"]["details"], self.ask("lookup", id="doubling-call")["details"])

    def test_withheld_direct_answers_and_costs(self):
        key = "lb-forward-comparisons"
        for op, inputs in (("lookup", dict(id=key)), ("premises", dict(id=key)),
                           ("compare", dict(left=key, right=key))):
            run = self.scenario(["binary-draft--1"], op, **inputs)
            self.assertEqual(run["blocked"], [key + "--1"])
            self.assertIsNone(run["answer"])
        with self.assertRaisesRegex(DataError, "incompatible model"):
            self.scenario(["binary-draft--1"], "compare", left=key, right="lb-index-comparisons")
        args = dict(operation="search", resource="comparisons", model="random-access",
                    quantifier="worst-case", regime="single-search")
        run = self.scenario(["binary-draft--1"], "guarantees", **args)
        self.assertEqual(len(run["affected"]), 6)
        self.assertEqual(run["answer"]["result"]["value"]["unresolved"], sorted(run["affected"]))
        self.assertEqual(run["answer"]["result"]["value"]["matched"], [])
        self.assertEqual(run["answer"]["details"], [])
        other = self.scenario(["p6-queue--1"], "guarantees", **args)
        self.assertEqual(other["answer"]["details"], self.ask("guarantees", **args)["details"])

    def test_ring_copy_needs_the_correct_listing(self):
        args = dict(operation="dequeue", dimension="copy")
        key = "p1-ring-dequeue-copy--1"
        source = "p1-ring--1"
        before = self.ask("filter", **args)
        self.assertEqual(before["result"]["value"]["matched"], [key])
        self.assertEqual(before["details"][0]["claim"]["value"], "remaining-head-first")
        run = self.scenario([source], "filter", **args)
        self.assertEqual(len(run["affected"]), 10)
        self.assertTrue(all(v.startswith("p1-ring-") for v in run["affected"]))
        self.assertIn(key, run["affected"])
        self.assertEqual(run["answer"]["result"]["value"]["matched"], [])
        self.assertEqual(run["answer"]["result"]["value"]["unresolved"], sorted(run["affected"]))
        self.assertEqual(run["answer"]["details"], [])
        self.assertEqual(run["qualification"], "unqualified")
        blocked = self.scenario([source], "lookup", id="p1-ring-dequeue-copy")
        self.assertEqual(blocked["blocked"], [key])
        self.assertIsNone(blocked["answer"])
        other = self.scenario(["p6-queue--1"], "filter", **args)
        self.assertEqual(other["answer"]["details"], before["details"])
        self.assertEqual(before, self.ask("filter", **args))

    def test_queue_citations_are_scoped_by_revision(self):
        rebuild = {f"p3-chain-rebuild-{key}--1" for key in ("map", "occupancy", "collisions")}
        frontiers = {f"p6-ms-{v}-frontier--1" for v in ("d", "u")}
        args = dict(operation="rebuild", dimension="map")
        key = "p3-chain-rebuild-map--1"
        before = self.ask("filter", **args)
        self.assertEqual(before["result"]["value"]["matched"], [key])
        for sources, claims in [(["p6-queue--1"], frontiers), (["p6-queue--2"], rebuild),
                                (["p6-queue--1", "p6-queue--2"], frontiers | rebuild)]:
            with self.subTest(sources=sources):
                result = self.scenario(sources, "filter", **args)
                self.assertEqual(set(result["affected"]), claims)
                values = result["answer"]["result"]["value"]
                self.assertEqual(values["matched"], [] if key in claims else [key])
                self.assertEqual(values["unresolved"], sorted(claims))
                self.assertEqual(result["qualification"], "unqualified")
        self.assertEqual(before, self.ask("filter", **args))

    def test_chain_replacement_needs_both_listings(self):
        args = dict(id="p3-chain-upsert-resize")
        for source in ("p3-chain-table--1", "p3-chain-list--1"):
            result = self.scenario([source], "lookup", **args)
            self.assertEqual(result["blocked"], ["p3-chain-upsert-resize--1"])
            self.assertIsNone(result["answer"])
            self.assertEqual(len(result["affected"]), 19)
            self.assertTrue(all(k.startswith("p3-chain-") for k in result["affected"]))
        both = self.scenario(["p3-chain-table--1", "p3-chain-list--1"], "lookup", **args)
        self.assertEqual(len(both["affected"]), 19)
        self.assertTrue(all(len(reasons) == 2 for reasons in both["affected"].values()))

    def test_remove_every_source(self):
        sources = [Path(path).stem for path in self.files if path.startswith("sces/records/source/")]
        claims = {Path(path).stem for path in self.files if path.startswith("sces/records/claim/")}
        dependencies = {Path(path).stem for path in self.files if path.startswith("sces/records/dependency/")}
        run = self.scenario(sources, "filter", operation="traverse", dimension="direction")
        self.assertEqual(set(run["affected"]), claims)
        self.assertEqual({reason["dependency"] for reasons in run["affected"].values()
                          for reason in reasons}, dependencies)
        self.assertEqual(run["answer"]["result"]["value"],
                         dict(matched=[], excluded=[], unresolved=sorted(claims)))

    def test_simulation_requires_distinct_exact_revisions_and_pin(self):
        for sources in (None, [], "p6-queue--1", ["p6-queue"], ["p6-queue--3"], [[]],
                        ["p6-queue--1", "p6-queue--1"], ["p6-queue--1", "missing--1"]):
            with self.subTest(sources=sources), self.assertRaises(DataError):
                self.scenario(sources, "search", query="frontier")
        for pin in (None, "0" * 64):
            with self.assertRaises(DataError):
                simulate(self.path, dict(operation="search", inputs=dict(query="frontier")),
                         expected=pin, without_sources=["p6-queue--1"])

    def test_removal_rejects_changed_dependencies_even_with_new_digest(self):
        name = "sces/records/dependency/p6-ms-d-frontier-queue--1.json"
        original = parse(self.files[name])
        other = dict(original["basis"], id="p6-graph")
        altered = self.path.with_name("changed-support.zip")
        for change in (None, dict(basis=other), dict(relation="premise")):
            files = dict(self.files)
            if change is None:
                del files[name]
            else:
                files[name] = encode(original | change)
            doc = read_package(self.path)
            doc["attachments"] = {key: digest(data) for key, data in files.items()}
            doc["source"] = digest(encode([doc["records"], doc["attachments"]]))
            doc["edition"] = "1.0.0-research." + doc["source"][:16]
            altered.write_bytes(package_bytes(doc, files))
            with self.subTest(change=change), self.assertRaisesRegex(
                    DataError, "inspection records|direct source support"):
                simulate(altered, dict(operation="search", inputs=dict(query="frontier")),
                         expected=digest(encode(doc)), without_sources=["p6-queue--1"])


class ResearchKit(unittest.TestCase):
    def test_replay_checks_against_checkout(self):
        import commons_engine

        root = Path(__file__).resolve().parents[1]
        reader = Path(commons_engine.__file__).resolve().parents[1]
        members = {}
        for path in parse((root / "tools/reader-files.json").read_bytes()):
            members[path if "/" in path else "commons_engine/" + path] = (reader / path).read_bytes()
        for path in ("LICENSE", "LICENSE-DATA", "NOTICE", "OFFLINE.md",
                     "algorithm_index/__init__.py", "algorithm_index/__main__.py",
                     "algorithm_index/withdrawal.py"):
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
        for name in ("LICENSE", "LICENSE-DATA", "NOTICE", "commons_engine/NOTICE",
                     "algorithm_index/withdrawal.py", "research.zip"):
            altered = dict(members)
            altered[name] += b" "
            with self.subTest(changed=name), self.assertRaisesRegex(ValueError, "incorrect kit checksums"):
                replay(bundle(altered))
            del altered[name]
            with self.subTest(missing=name), self.assertRaisesRegex(ValueError, "unexpected kit inventory"):
                replay(bundle(altered))


if __name__ == "__main__":
    unittest.main()
