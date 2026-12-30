"""Validate current coverage against pinned SCES eligibility without selecting a release."""
import argparse
import hashlib
import runpy
from datetime import datetime, timezone
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from tools.inventory import ROOT, read, report

VALIDATOR = "d9cc54c045722a9449f9dcdecfa0c1a73f15e7cf14a27e8b79b56cce6157822f"
BUNDLE = "14da3f31f697ab828d4a4560f060dbe511861020db54bea7bc531e20ea0855ce"


def check(policy, root=ROOT):
    path = policy.resolve() / "tools/sces/validate.py"
    if hashlib.sha256(path.read_bytes()).hexdigest() != VALIDATOR:
        raise ValueError("unexpected SCES validator")
    sces = runpy.run_path(str(path))
    if sces["policy_bundle"]() != BUNDLE:
        raise ValueError("unexpected SCES policy")
    now = datetime.now(timezone.utc)
    registry = sces["Registry"](root, BUNDLE, now, repository="software-commons/algorithm-index")
    verified = set()
    for kind, directory in (("candidate", "candidates"), ("coverage", "coverage")):
        schema = read(root / "schemas/domain" / (kind + ".schema.json"))
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema, format_checker=FormatChecker())
        for document in sorted((root / "registry" / directory).rglob("*.json")):
            row = read(document)
            validator.validate(row)
            if kind == "candidate":
                verified.update(row.get("bindings", {}).values())
    actual = report(root)
    if read(root / "registry/coverage/current.json") != actual:
        raise ValueError("stale coverage")
    for ref in sorted(verified):
        name, revision = ref.split("--")
        registry.check_eligibility(("claim", name, int(revision)), now)
    return len(verified)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("policy", type=Path, help="extracted pinned SCES policy")
    print(f"{check(parser.parse_args().policy)} eligible coverage bindings. No release decision.")
