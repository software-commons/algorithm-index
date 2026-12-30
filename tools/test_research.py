"""Run after installing the pinned SCES dependencies. All mutations are isolated."""
import argparse
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from tools.check_research import check
from tools.inventory import ROOT, read


class ResearchFailures(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name).resolve()
        for name in ("registry", "sces", "schemas/domain", "research/mappings"):
            shutil.copytree(ROOT / name, self.root / name)

    def test_expired_source(self):
        path = self.root / "sces/records/source/pq-indexed--1.json"
        data = read(path)
        data["revalidation"]["due"] = "2000-01-01T00:00:00Z"
        path.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "stale-evidence"):
            check(POLICY, self.root)

    def test_reusing_research_as_review(self):
        records = self.root / "sces/records/verification"
        for op in ("increase", "decrease"):
            research = read(records / f"pq-{op}-research--1.json")
            path = records / f"pq-{op}-review--1.json"
            review = read(path)
            review["run"] = research["run"]
            review["acquisitions"] = research["acquisitions"]
            path.write_text(json.dumps(review), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "review-independence"):
            check(POLICY, self.root)

    def test_tampered_validator(self):
        fake = self.root / "tools/sces/validate.py"
        fake.parent.mkdir(parents=True)
        fake.write_bytes(b"raise AssertionError('must never run')")
        with self.assertRaisesRegex(ValueError, "unexpected SCES validator"):
            check(self.root, self.root)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("policy", type=Path)
    POLICY = parser.parse_args().policy
    unittest.main(argv=["research"])
