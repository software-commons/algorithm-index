"""Build a deterministic, disconnected AI-1 trace workbench without selecting a release."""
import argparse
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZipInfo

from algorithm_lab import digest, encode, require
from algorithm_lab.ledger import examples, inventory, resource, trace
from tools.inventory import KIT_TERMS, ROOT


def pack(data):
    buffer = BytesIO()
    with ZipFile(buffer, "w") as archive:
        for name, payload in sorted(data.items()):
            info = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, payload)
    return buffer.getvalue()


def application(graph):
    files = {"__main__.py": b"from algorithm_lab.__main__ import main\nmain()\n",
             "algorithm_lab/inventory.json": encode(graph)}
    for name in ("__init__.py", "__main__.py", "bounds.py", "graph.py", "linear.py", "revisions.py",
                 "ledger.py", "bounds.md", "graph.md", "linear.md"):
        files["algorithm_lab/" + name] = resource(name)
    return pack(files)


def cases():
    seeds = {}
    for item in examples():
        key = item["operation"]
        if key == "bound":
            key = item["inputs"]["kind"]
        if key == "impact":
            key = "original" if not seeds.get("original") else "withdrawal"
        require(key not in seeds, "repeated scenario")
        seeds[key] = item

    def vary(key, **changes):
        row = deepcopy(seeds[key])
        row["inputs"].update(changes)
        return row

    yield "01-priority", seeds["priority"]
    yield "01-duplicate", vary("priority", locator="key",
                               changes=[dict(direction="decrease", target=5, value=1)])
    for slot in (0, 2):
        handles = [dict(step, slot=s) for step, s in
                   zip(seeds["priority"]["inputs"]["changes"], (2, slot), strict=True)]
        yield "01-handle-" + str(slot), vary("priority", locator="handle", changes=handles)
    yield "02-forward", seeds["first_equal"]
    yield "02-random", vary("first_equal", access="random")
    yield "02-any", vary("first_equal", access="random", strategy="any")
    for order in ("unsorted", "unknown", "partitioned"):
        yield "02-" + order, vary("first_equal", values=[1, 3, 2], order=order)
    yield "03-double", seeds["append"]
    yield "03-increment", vary("append", growth="increment")
    yield "03-full", vary("append", initial=[1, 2, 3, 4], capacity=4, values=[5])
    yield "03-room", vary("append", initial=[1, 2, 3, 4, 5], capacity=8, values=[6])
    yield "04-expected-only", seeds["probe"]
    yield "04-refuted", vary("probe", limit=2)
    yield "04-loaded", vary("probe", slots=["live", "deleted", "live", "empty"])
    yield "04-skewed", vary("probe", request="expected", weights=[1, 0, 0, 0])
    yield "04-balanced", seeds["tree"]
    yield "04-chain", vary("tree", keys=[1, 2, 3])
    yield "05-left", seeds["merge"]
    yield "05-right", vary("merge", ties="right")
    for size in (0, 1, 4):
        yield "05-reverse-" + str(size), vary("merge", keys=list(reversed(range(size))))
    yield "06-count", seeds["counting"]
    yield "06-wide", vary("counting", k=1024)
    yield "06-forward", vary("counting", scatter="forward")
    for relation in ("lower", "upper", "tight"):
        request = dict(seeds["guarantee"]["inputs"]["request"], relation=relation)
        yield "06-" + relation, vary("guarantee", request=request)
    records = seeds["guarantee"]["inputs"]["records"]
    yield "06-combine", vary("guarantee", records=records + [dict(records[0], relation="lower")])
    yield "06-different-model", vary("guarantee", records=[dict(records[0], model="integer-array")])
    yield "07-sparse", seeds["traverse"]
    dense = [[x, y] for x in range(5) for y in range(x + 1, 5)]
    for representation in ("matrix", "list"):
        yield "07-dense-" + representation, vary("traverse", edges=dense, directed=False,
                                                representation=representation, scope="all")
        yield "07-dfs-" + representation, vary("traverse", algorithm="dfs-recursive",
                                              representation=representation, scope="all")
    yield "08-mutations", seeds["workload"]
    yield "08-searches", vary("workload", steps=[dict(op="find", key=k) for k in (3, 2, 3)])
    yield "09-historical", seeds["original"]
    yield "09-withdrawal", seeds["withdrawal"]
    event = seeds["withdrawal"]["inputs"]["incidents"][0]
    yield "09-revision", vary("withdrawal", incidents=[dict(event, kind="revised",
                                successor="source/key-count--2", sha256=digest("hypothetical replacement"))])


def assemble():
    graph = inventory()
    files = {"traces.pyz": application(graph), "inventory.json": encode(graph)}
    for name in ("TRACE_LAB.md", *KIT_TERMS):
        files[name] = (ROOT / name).read_bytes().replace(b"\r\n", b"\n")
    for name in ("linear", "bounds", "graph", "revisions"):
        files["algorithm_lab/" + name + ".md"] = resource(name + ".md")
    ledger = []
    for label, request in cases():
        result = trace(request)
        require(result["qualified"] is False, "unexpected authority")
        files["requests/" + label + ".json"] = encode(request)
        files["receipts/" + label + ".json"] = encode(result)
        ledger.append(dict(case=label, operation=request["operation"], status=result["result"]["status"],
                           request_sha256=digest(request), receipt_sha256=digest(result)))
    require(len(ledger) == len({entry["case"] for entry in ledger}), "case name collision")
    files["ledger.json"] = encode(dict(format="ai-1/ledger/1", snapshot=digest(graph), cases=ledger,
                                      qualification=None))
    files["SHA256SUMS"] = "".join(f"{sha256(raw).hexdigest()}  {name}\n"
                                   for name, raw in sorted(files.items())).encode()
    return pack(files)


def main():
    from tools.check_research import check
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("policy", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.output.suffix != ".zip":
        parser.error("use a new ZIP output path")
    check(args.policy)
    raw = assemble()
    with args.output.open("xb") as dest:
        dest.write(raw)
    print(sha256(raw).hexdigest(), args.output.name)


if __name__ == "__main__":
    main()
