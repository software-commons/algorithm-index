"""Project a reviewed research inventory to a read-only dependency snapshot."""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import re

from algorithm_lab import digest, require
from algorithm_lab.revisions import validate
from tools.inventory import ROOT, dispositions, read, report


def token(ref):
    kind, name, version = ref["kind"], ref["id"], ref["revision"]
    require(kind in ("claim", "source", "verification", "dependency", "disposition")
            and isinstance(name, str) and re.fullmatch("[a-z0-9-]+", name)
            and type(version) is int and version > 0, "invalid SCES identity")
    return f"{kind}/{name}--{version}"


def snapshot(root=ROOT):
    """No selection, approval or evidence mutation. Run check_research first."""
    records = Path(root) / "sces/records"
    coverage = read(root / "registry/coverage/current.json")
    require(report(root) == coverage, "current coverage does not match inventory")
    current = dispositions(root)
    edges = defaultdict(list)
    for path in sorted((records / "dependency").glob("*.json")):
        row = read(path)
        require(path == records / (token(row) + ".json"), "dependency path mismatch")
        edges[token(row["claim"])].append(row)
    questions = {}
    mappings = {}
    for uid in coverage["subjects"]:
        candidate = read(root / "registry/candidates" / uid[:2] / (uid + ".json"))
        if candidate["disposition"] != "included":
            continue
        for dimension, bound in candidate.get("bindings", {}).items():
            key = "claim/" + bound
            questions[uid + "/" + dimension] = key
            mappings[key] = read(root / "research/mappings" / (bound + ".json"))

    nodes = {}
    pending = list(questions.values())
    while pending:
        key = pending.pop()
        if key in nodes:
            continue
        path = records / (key + ".json")
        row = read(path)
        require(token(row) == key, "record path mismatch")
        parents = defaultdict(set)
        components = {"record": sha256(path.read_bytes()).hexdigest()}
        if row["kind"] == "claim":
            status = current[row["kind"], row["id"], row["revision"]]
            require(status["evidence"] == "supported" and status["verification"] == "independently-reviewed",
                    "missing review for bound claim")
            components["decision"] = status
            for field, phase in (("research", "research"), ("review", "independent-review")):
                expected = token(status[field])
                verification = read(records / (expected + ".json"))
                require(token(verification) == expected and token(verification["claim"]) == key
                        and verification["claim_sha256"] == components["record"]
                        and verification["phase"] == phase, "verification does not identify this claim")
                components[phase] = digest(verification)
            components["mapping"] = mappings.get(key)
            components["edges"] = edges[key]
            for edge in edges[key]:
                parents[token(edge["basis"])].add(edge["relation"])
        else:
            decision = current.get(("source", row["id"], row["revision"]))
            if decision is not None:
                require(decision["evidence"] not in {"superseded", "refuted", "conflicting", "insufficient"}
                        and decision["verification"] not in {"invalidated", "review-failed"},
                        "inactive source revision")
                components["decision"] = digest(decision)
            for upstream in row["upstream"]:
                parents[token(upstream)].add("upstream")
        nodes[key] = dict(sha256=digest(components), due=row["revalidation"]["due"],
                          inputs={k: sorted(v) for k, v in parents.items()})
        pending.extend(parents)
    value = dict(format="ai-1/revisions/1", nodes=nodes, questions=questions)
    validate(value)
    return value


if __name__ == "__main__":
    from algorithm_lab import encode
    import sys
    sys.stdout.buffer.write(encode(snapshot()))
