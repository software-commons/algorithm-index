"""Generate an offline research projection. No selection or trust is implied."""
from pathlib import Path
import argparse
from commons_engine import Engine, VERSION, digest, encode, package_bytes

from tools.check_research import check
from tools.inventory import ROOT, read

FIELDS = {"subject": "string", "variant": "string", "operation": "string",
          "predicate": "string", "statement": "string", "value": "string",
          "conditions": "strings", "limitations": "strings", "dimension": "string",
          "resource": "string", "model": "string", "quantifier": "string",
          "regime": "string", "relation": "string"}
POLICY = "projection"


def operation(kind, explanation, **options):
    return dict(kind=kind, explanation=explanation, evidence=[POLICY], **options)


def match(*fields):
    return {"all": [{"eq": [{"field": name}, {"input": name}]} for name in fields]}


def rules():
    keys = ("operation", "dimension")
    bound = ("operation", "resource", "model", "quantifier", "regime")
    return {
        "lookup": operation("get", "Resolve a claim revision or a unique alias."),
        "search": operation("search", "Find claim revisions by label, ID or alias."),
        "filter": operation("filter", "Match the operation and reviewed question.",
                            inputs=dict.fromkeys(keys, "string"), expression=match(*keys)),
        "compare": operation("compare", "Compare exact fields without ordering unlike costs.",
                             fields=list(FIELDS)),
        "premises": operation("traverse", "Follow direct claim premises.", relation="premise"),
        "guarantees": operation("filter", "Match declared bound scope. Check every condition before use.",
                                inputs=dict.fromkeys(bound, "string"),
                                expression={"all": [{"eq": [{"field": "predicate"},
                                                            {"const": "resource-bound"}]},
                                                     match(*bound)]}),
    }


def project(root=ROOT):
    records, ledger = [], {POLICY: dict(status="policy", revision="1", locator="policy:projection")}
    registry = root / "sces/records"
    attachments = {}
    for folder in ("sces/records", "sces/artifacts", "research/mappings", "registry/candidates"):
        for path in sorted((root / folder).rglob("*")):
            if path.is_file():
                if path.is_symlink() or path.suffix not in (".json", ".jsonl"):
                    raise ValueError(f"unexpected research file {path}")
                key = path.relative_to(root).as_posix()
                attachments[key] = path.read_bytes() if key.startswith("sces/") else encode(read(path))
    premises = {}
    for path in sorted((registry / "dependency").glob("*.json")):
        edge = read(path)
        if edge["relation"] == "premise":
            def token(item):
                return f"{item['id']}--{item['revision']}"
            premises.setdefault(token(edge["claim"]), []).append(token(edge["basis"]))
    for path in sorted((root / "registry/candidates").rglob("*.json")):
        row = read(path)
        for question, ref in sorted(row.get("bindings", {}).items()):
            claim = read(registry / "claim" / (ref + ".json"))
            scope = claim["scope"]
            ledger[ref] = dict(status="supported", revision=str(claim["revision"]),
                               locator="sces:claim/" + claim["id"])
            facts = {key: scope.get(key) for key in FIELDS}
            facts.update({key: claim[key] for key in ("subject", "predicate", "statement",
                                                       "conditions", "limitations")})
            facts["dimension"] = question.split("/")[1]
            facts["value"] = str(claim["value"])
            records.append(dict(id=ref, label=f"{row['label']} / {question}",
                                aliases=[row["id"], row["label"], claim["id"]],
                                evidence=[ref, POLICY],
                                facts={key: dict(value=value, evidence=[ref]) for key, value in facts.items()},
                                links=[dict(id=target, relation="premise", evidence=[ref, target])
                                       for target in premises.get(ref, [])]))
    ops = rules()
    manifest = {key: digest(raw) for key, raw in attachments.items()}
    source = digest(encode([records, manifest]))
    doc = dict(contract="software-commons/1.0", dataset="algorithm-index",
               edition="1.0.0-research." + source[:16], source=source,
               schema=dict(id="algorithm-index/claims", edition="1.0.0", fields=FIELDS),
               rules=dict(edition="1.0.0", operations=ops),
               requires=sorted({op["kind"] for op in ops.values()}),
               coverage=dict(scope="Reviewed research bindings only",
                             limitations=["No active release. A matched scope still requires its conditions.",
                                          "Scalar values are displayed as text. See attached typed claim records."],
                             exclusions={"rank": "No common total order across resource models."}),
               records=records, evidence=ledger, attachments=manifest)
    Engine(doc)
    return package_bytes(doc, attachments)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("policy", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if VERSION != "1.1.1" or args.output.suffix != ".zip":
        parser.error("requires Commons Engine 1.1.1 and a new .zip path")
    check(args.policy)
    payload = project()
    with args.output.open("xb") as out:
        out.write(payload)
    print(digest(payload))
