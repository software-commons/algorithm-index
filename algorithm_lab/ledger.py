"""Versioned trace receipts with exact request, implementation and result replay."""
import pkgutil
import re
from hashlib import sha256

from . import digest, encode, fields, parse, require
from . import bounds, graph, linear, revisions

MAX_REQUEST = 2 * 1024 * 1024
MAX_RECEIPT = 16 * 1024 * 1024
OPERATIONS = {}
for module in (linear, bounds, graph, revisions):
    require(not OPERATIONS.keys() & module.OPERATIONS.keys(), "ambiguous operation")
    OPERATIONS.update(module.OPERATIONS)


def resource(name):
    return pkgutil.get_data("algorithm_lab", name).replace(b"\r\n", b"\n")


def code_hash():
    files = ("__init__.py", "__main__.py", "linear.py", "bounds.py", "graph.py", "revisions.py", "ledger.py")
    return digest({name: sha256(resource(name)).hexdigest() for name in files})


def trace(request):
    raw = encode(request)
    require(len(raw) <= MAX_REQUEST, "request too large")
    clean = parse(raw)
    fields(clean, "operation inputs")
    op = clean["operation"]
    require(type(op) is str and op in OPERATIONS, "unknown operation")
    require(type(clean["inputs"]) is dict, "expected input object")
    answer = OPERATIONS[op](clean["inputs"])
    require(encode(clean) == raw, "operation changed request")
    receipt = dict(format="ai-1/trace/1", code_sha256=code_hash(), request=clean,
                   result=answer, qualified=False)
    require(len(encode(receipt)) <= MAX_RECEIPT, "receipt too large")
    # Isolate the result from the request and normalize nested JSON values.
    return parse(encode(receipt))


def replay(raw, expected):
    require(len(raw) <= MAX_RECEIPT and sha256(raw).hexdigest() == expected, "receipt digest mismatch")
    receipt = parse(raw)
    fields(receipt, "format code_sha256 request result qualified")
    require(receipt["code_sha256"] == code_hash(), "implementation changed")
    require(encode(trace(receipt["request"])) == raw, "receipt differs from replay")
    return dict(status="reproduced", sha256=expected, qualified=False)


def inventory():
    # In the standalone archive the model has a fixed record projection.
    # In the repository read the local inventory through its normal checks.
    if __loader__ is not None and hasattr(__loader__, "archive"):
        return parse(resource("inventory.json"))
    from tools.trace_snapshot import snapshot
    return snapshot()


def examples():
    result = []
    for module in ("linear", "bounds", "graph"):
        manual = resource(module + ".md").decode("utf8")
        heading = None
        for block in re.split(r"(?m)(?=^## )", manual):
            if block.startswith("## A"):
                heading = block.splitlines()[0].split()[-1].strip("`")
                for raw in re.findall(r"```json\n(.*?)\n```", block, re.S):
                    result.append(dict(operation=heading, inputs=parse(raw)))
    value = inventory()
    incident = dict(kind="withdrawn", target="source/key-count--1", at="2026-12-30T23:00:00Z")
    for at in ("2026-12-30T22:59:59Z", "2026-12-30T23:00:00Z"):
        result.append(dict(operation="impact", inputs=dict(snapshot=value, pin=digest(value), at=at,
                                                          incidents=[incident])))
    require({item["operation"] for item in result} == OPERATIONS.keys(), "example coverage changed")
    return result
