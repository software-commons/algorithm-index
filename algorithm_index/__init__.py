"""Offline reader for Algorithm Index research packages."""
from commons_engine import DataError, Engine, UnsupportedOperation, VERSION, digest, parse

VERSION_ADAPTER = "1.0.0-research.1"


def open_index(path, expected=None):
    if VERSION != "1.1.1":
        raise DataError("requires Commons Engine 1.1.1")
    engine, files = Engine.open_product(path, sha256=expected)
    identity = engine.identity
    if (identity["dataset"] != "algorithm-index"
            or identity["schema"] != "algorithm-index/claims"
            or identity["schema_edition"] != "1.0.0"
            or identity["rules_edition"] != "1.0.0"):
        raise DataError("incompatible Algorithm Index schema, dataset or rules")
    return engine, files


def record(files, kind, token):
    path = f"sces/records/{kind}/{token}.json"
    if path not in files:
        raise DataError(f"missing {kind} revision {token}")
    row = parse(files[path])
    if row["kind"] != kind or f"{row['id']}--{row['revision']}" != token:
        raise DataError("attachment identity mismatch")
    return row


def inspect_claim(engine, files, key):
    answer = engine.run("lookup", id=key)
    row = answer["value"]
    # A lookup can expose the archived row when evidence is no longer usable.
    # Null optional fields also yield an unresolved lookup, so inspect its basis.
    unavailable = any(item["status"] not in {"supported", "provisional", "policy"}
                      for part in answer["trace"] for item in part["evidence"].values())
    if not row or unavailable or answer["status"] == "conflicting":
        raise DataError("unavailable or conflicting claim")
    claim = record(files, "claim", row["id"])
    mapping = parse(files[f"research/mappings/{row['id']}.json"])
    if (mapping["claim_sha256"] != digest(files[f"sces/records/claim/{row['id']}.json"])
            or mapping["dimension"] != row["facts"]["dimension"]["value"]):
        raise DataError("invalid claim mapping")
    for name, fact in row["facts"].items():
        if name == "dimension":
            continue
        expected = claim.get(name, claim["scope"].get(name))
        if name == "value":
            expected = str(expected)
        if fact["value"] != expected:
            raise DataError("fact differs from attached claim")
    target = {name: claim[name] for name in ("kind", "id", "revision")}
    dependencies = []
    for name, raw in sorted(files.items()):
        if name.startswith("sces/records/dependency/"):
            edge = parse(raw)
            if edge["claim"] == target:
                basis = edge["basis"]
                token = f"{basis['id']}--{basis['revision']}"
                dependencies.append(dict(binding=edge, basis=record(files, basis["kind"], token)))
    if not any(d["binding"]["relation"] in ("support", "premise", "corroboration") for d in dependencies):
        raise DataError("missing supporting dependencies")
    return dict(claim=claim, dependencies=dependencies)


def compare_scope(left, right):
    if left["scope"]["operation"] != right["scope"]["operation"]:
        raise DataError("different operations")
    if left["predicate"] != right["predicate"]:
        raise DataError("different predicates")
    if left["predicate"] == "resource-bound":
        for key in ("resource", "model", "quantifier", "regime", "operation"):
            if not left["scope"].get(key) or left["scope"][key] != right["scope"].get(key):
                raise DataError(f"incompatible {key}")


def query(engine, files, request):
    if not isinstance(request, dict) or set(request) != {"operation", "inputs"}:
        raise DataError("request must contain operation and inputs")
    op, args = request["operation"], request["inputs"]
    if not isinstance(op, str) or not isinstance(args, dict):
        raise DataError("expected an operation name and an input object")
    spec = engine.describe()
    if op not in spec["operations"]:
        raise UnsupportedOperation(f"unsupported operation {op!r}")
    result = engine.run(op, **args)
    kind = spec["operations"][op]["kind"]
    details = []
    if kind == "get":
        details = [inspect_claim(engine, files, args["id"])]
    elif kind == "compare":
        details = [inspect_claim(engine, files, args[key]) for key in ("left", "right")]
        compare_scope(*(item["claim"] for item in details))
    elif kind == "filter" and result["value"] is not None:
        details = [inspect_claim(engine, files, key) for key in result["value"]["matched"]]
    return dict(result=result, details=details, replay=request, adapter=VERSION_ADAPTER,
                qualification="unqualified", limitations=spec["coverage"]["limitations"])
