"""Domain constraints checked alongside the independent SCES validator."""
import copy
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POLICY = "ab26f278422772f2d9e5d4dd016407d14372a710"
DIGEST = "14da3f31f697ab828d4a4560f060dbe511861020db54bea7bc531e20ea0855ce"
STANDARD = "6f4a00c43d0fa31469294469ce9df0bf785f534f"


CATEGORIES = {"normative", "documented", "reported", "descriptive", "derived"}


def check_predicates(predicates):
    for key in ("identity", "relation", "operation-contract", "invariant",
                "property", "resource-bound"):
        rule = predicates[key]
        required = {"subject", "variant"}
        if key not in {"identity", "relation"}:
            required.add("operation")
        if key == "resource-bound":
            required.update({"model", "resource", "regime", "quantifier"})
        if (not required.issubset(rule["scope_dimensions"])
                or rule["targeted_review"] is not True
                or set(rule["categories"]) != CATEGORIES):
            raise ValueError(key)


class Adoption(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "sces/adoption.json").read_bytes())

    def test_pins(self):
        self.assertEqual(self.data["repository"], "software-commons/algorithm-index")
        self.assertEqual(self.data["policy_sha256"], DIGEST)
        for token in (POLICY, DIGEST, STANDARD):
            self.assertIn(token, (ROOT / "AGENTS.md").read_text())
        caller = (ROOT / ".github/workflows/sces-ci.yml").read_text()
        self.assertIn("software-commons/.github/.github/workflows/sces-validate.yml@" + POLICY, caller)
        self.assertIn("policy-ref: " + POLICY, caller)
        self.assertIn("sces/** -text", (ROOT / ".gitattributes").read_text().splitlines())

    def test_scope(self):
        rules = self.data["predicates"]
        check_predicates(rules)
        for field, value in [("targeted_review", False), ("categories", sorted(CATEGORIES | {"observed"})),
                             ("scope_dimensions", ["subject", "variant", "operation"])]:
            changed = copy.deepcopy(rules)
            changed["resource-bound"][field] = value
            with self.assertRaises(ValueError):
                check_predicates(changed)

    def test_bootstrap_only(self):
        # Replace in the reviewed candidate change with mandatory knowledge CI.
        for path in ("sces/publication.json", "sces/releases", "knowledge"):
            self.assertFalse((ROOT / path).exists(), path)
