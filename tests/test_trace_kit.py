"""Round-trip AI-1 scenarios in the repository and an isolated Python archive."""
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest import TestCase
from zipfile import ZipFile

from algorithm_lab import digest, encode, parse
from algorithm_lab.ledger import OPERATIONS, inventory, replay, trace
from tools.trace_kit import assemble, cases


class LedgerTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive = assemble()

    def test_trace_kit_preserves_project_terms(self):
        with ZipFile(BytesIO(self.archive)) as kit:
            root = Path(__file__).resolve().parents[1]
            checks = kit.read("SHA256SUMS").decode().splitlines()
            for name in ("LICENSE", "LICENSE-DATA", "NOTICE"):
                expected = (root / name).read_bytes().replace(b"\r\n", b"\n")
                self.assertEqual(kit.read(name), expected)
                self.assertIn(f"{sha256(expected).hexdigest()}  {name}", checks)

    def test_round_trip_every_case(self):
        self.assertEqual(assemble(), self.archive)
        with ZipFile(BytesIO(self.archive)) as z:
            self.assertIsNone(z.testzip())
            listing = parse(z.read("ledger.json"))
            self.assertEqual(listing["snapshot"], digest(inventory()))
            self.assertEqual({row["operation"] for row in listing["cases"]}, set(OPERATIONS))
            self.assertEqual({row["case"][:2] for row in listing["cases"]}, {f"{i:02d}" for i in range(1, 10)})
            for row in listing["cases"]:
                with self.subTest(case=row["case"]):
                    request = z.read("requests/" + row["case"] + ".json")
                    receipt = z.read("receipts/" + row["case"] + ".json")
                    self.assertEqual(sha256(request).hexdigest(), row["request_sha256"])
                    self.assertEqual(encode(trace(parse(request))), receipt)
                    self.assertFalse(parse(receipt)["qualified"])
                    self.assertEqual(replay(receipt, row["receipt_sha256"])["status"], "reproduced")
            seen = set()
            for item in z.read("SHA256SUMS").decode().splitlines():
                expected, path = item.split("  ", 1)
                self.assertEqual(sha256(z.read(path)).hexdigest(), expected)
                seen.add(path)
            self.assertEqual(seen, set(z.namelist()) - {"SHA256SUMS"})

    def test_reject_changed_implementation_result_and_claim_of_authority(self):
        entry = trace(dict(cases())["01-duplicate"])
        raw = encode(entry)
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            replay(raw + b" ", sha256(raw).hexdigest())
        for key, value in (("qualified", True), ("code_sha256", "0" * 64), ("result", {"status": "ok"})):
            changed = encode(dict(entry, **{key: value}))
            with self.subTest(field=key), self.assertRaises(ValueError):
                replay(changed, sha256(changed).hexdigest())

    def test_request_boundaries_and_isolation(self):
        request = dict(cases())["08-mutations"]
        original = deepcopy(request)
        output = trace(request)
        output["request"]["inputs"]["values"].append(1)
        self.assertEqual(request, original)
        for invalid in (None, {}, dict(request, verified=True), dict(request, operation="exec"),
                        dict(request, inputs=False), dict(request, inputs={"values": [" " * 2097152]})):
            with self.assertRaises(ValueError):
                trace(invalid)
        with self.assertRaises(ValueError):
            parse(b'{"cost":NaN}')

    def test_ambiguous_save_and_replay_options(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            with ZipFile(BytesIO(self.archive)) as z:
                z.extractall(root)
            request = "requests/09-withdrawal.json"
            receipt = "receipts/09-withdrawal.json"
            pin = sha256((root / receipt).read_bytes()).hexdigest()
            for args in (["run", request, "--save", "a", "--save=b"],
                         ["run", request, "--save=a", "--save", "a"],
                         ["run", request, "--sav", "a"],
                         ["run", request, "--sav=private-example"],
                         ["--sav", "private-example", "run", request],
                         ["run", "--help=private-example"],
                         ["replay", receipt, "--sha256", "0" * 64, "--sha256=" + pin],
                         ["replay", receipt, "--sha256=" + pin, "--sha256", pin],
                         ["replay", receipt, "--sha", pin]):
                with self.subTest(args=args):
                    result = subprocess.run([sys.executable, "-I", "-S", "traces.pyz", *args],
                                            cwd=root, capture_output=True, timeout=30)
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertEqual(result.stdout, b"")
                    self.assertIn(b"usage:", result.stderr)
                    self.assertNotIn(b"private-example", result.stderr)
                    self.assertFalse((root / "private-example").exists())
                    self.assertFalse((root / "a").exists() or (root / "b").exists())
                    self.assertEqual(sha256((root / receipt).read_bytes()).hexdigest(), pin)

    def test_standalone(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            with ZipFile(BytesIO(self.archive)) as z:
                z.extractall(root)

            def run(*args, success=True):
                result = subprocess.run([sys.executable, "-I", "-S", "traces.pyz", *args], cwd=root,
                                        capture_output=True, timeout=30)
                self.assertEqual(result.returncode, 0 if success else 2, result.stderr)
                self.assertNotIn(b"Traceback", result.stderr)
                return result.stdout

            self.assertEqual(parse(run("inventory")), inventory())
            self.assertEqual(parse(run("operations")), sorted(OPERATIONS))
            self.assertEqual({r["operation"] for r in parse(run("examples"))}, set(OPERATIONS))
            name = "requests/09-withdrawal.json"
            summary = parse(run("run", name, "--save", "saved.json"))
            raw = (root / "saved.json").read_bytes()
            self.assertEqual(raw, (root / "receipts/09-withdrawal.json").read_bytes())
            self.assertEqual(parse(run("replay", "saved.json", "--sha256", summary["sha256"]))["status"],
                             "reproduced")
            run("run", "requests/09-historical.json", "--save", "saved.json", success=False)
            self.assertEqual((root / "saved.json").read_bytes(), raw)
            run("replay", "saved.json", "--sha256", "f" * 64, success=False)
            (root / "bad.json").write_bytes(b'{"operation":"one","operation":"two","inputs":{}}')
            run("run", "bad.json", success=False)
            historical = parse(run("run", "requests/09-historical.json"))
            self.assertFalse(historical["result"]["withheld"])
            self.assertEqual(len(parse(raw)["result"]["withheld"]), 6)
