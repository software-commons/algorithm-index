"""Read-only AI-1 candidate reconciliation. Write stdout only."""
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KIT_TERMS = ("LICENSE", "LICENSE-DATA", "NOTICE")
FAMILIES = tuple(f"P{i}" for i in range(1, 7))
STATES = {"verified", "examined", "unresolved", "inapplicable", "outside"}


def unique(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError(f"duplicate key {name}")
        result[name] = value
    return result


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def encode(document):
    return (json.dumps(document, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def dispositions(root):
    """Index each exact target once per report, without caching across edits."""
    latest = {}
    for path in (root / "sces/records/disposition").glob("*.json"):
        event = read(path)
        target = event["target"]
        key = target["kind"], target["id"], target["revision"]
        if key not in latest or event["revision"] > latest[key]["revision"]:
            latest[key] = event
    return latest


def check_binding(root, row, operation, dimension, ref, latest):
    if not re.fullmatch(r"[a-z][a-z0-9-]*--[1-9][0-9]*", ref):
        raise ValueError("invalid claim reference")
    records = root / "sces/records"
    claim = read(records / "claim" / (ref + ".json"))
    if (claim["subject"] != row["id"] or claim["scope"].get("operation") != operation
            or ref != f"{claim['id']}--{claim['revision']}"):
        raise ValueError("binding scope")
    # The same operation can have many independent research questions.
    mapping = read(root / "research/mappings" / (ref + ".json"))
    digest = hashlib.sha256((records / "claim" / (ref + ".json")).read_bytes()).hexdigest()
    if (mapping["claim_sha256"] != digest or mapping["dimension"] != dimension
            or not mapping["rationale"].strip()):
        raise ValueError("question scope")
    current = latest.get(("claim", claim["id"], claim["revision"]), {})
    if (current.get("evidence"), current.get("verification")) != ("supported", "independently-reviewed"):
        raise ValueError("unreviewed binding")


def inspect(root, row, path, latest=None):
    uid = row["id"]
    if not re.fullmatch("[a-f0-9]{32}", uid) or path != Path(uid[:2], uid + ".json"):
        raise ValueError("identity or shard")
    if row["family"] not in FAMILIES or not row["questions"]:
        raise ValueError("missing family or questions")
    if row["disposition"] not in {"included", "excluded", "duplicate", "inaccessible", "disputed", "pending"}:
        raise ValueError("unknown disposition")
    for field in ("reason", "origin", "label"):
        if not row[field].strip():
            raise ValueError(field)
    depth = Counter()
    verified = set()
    for op, questions in row["questions"].items():
        if not questions or not op.strip():
            raise ValueError("empty operation")
        for name, state in questions.items():
            if state not in STATES or not name.strip():
                raise ValueError("invalid question")
            key = f"{op}/{name}"
            if state == "verified":
                verified.add(key)
                if latest is None:
                    latest = dispositions(root)
                check_binding(root, row, op, name, row.get("bindings", {}).get(key, ""), latest)
            if state in {"outside", "inapplicable"} and row["disposition"] == "included":
                if not row.get("reasons", {}).get(key, "").strip():
                    raise ValueError("missing exclusion rationale")
            depth[state] += 1
    if set(row.get("bindings", {})) != verified:
        raise ValueError("unmatched binding")
    return depth


def report(root=ROOT):
    candidates = root / "registry/candidates"
    subjects = {}
    latest = dispositions(root)
    counts, families, depth, operations = Counter(), Counter(), Counter(), Counter()
    for path in sorted(candidates.rglob("*.json")):
        row = read(path)
        states = inspect(root, row, path.relative_to(candidates), latest)
        uid = row["id"]
        if uid in subjects:
            raise ValueError("duplicate identity")
        subjects[uid] = hashlib.sha256(encode(row)).hexdigest()
        counts[row["disposition"]] += 1
        if row["disposition"] == "included":
            families[row["family"]] += 1
            operations[row["family"]] += len(row["questions"])
            depth.update(states)
    if set(families) != set(FAMILIES):
        raise ValueError("missing family")
    return dict(campaign="AI-1", cutoff="2026-12-30", method="research/omissions.md",
                scope="research/brief.md", predecessor=None, subjects=subjects,
                dispositions=dict(counts), included=dict(families),
                operation_questions=dict(operations), dimension_checks=dict(depth))


if __name__ == "__main__":
    print(encode(report()).decode(), end="")
