"""Hypothetical replay for direct source support in a pinned research kit."""

from commons_engine import DataError, Engine, digest, encode, parse, read_package

from . import VERSION_ADAPTER, open_index, query, record


def _token(ref, kind):
    if (ref["kind"] != kind or type(ref["revision"]) is not int or ref["revision"] < 1
            or not isinstance(ref["id"], str) or not ref["id"] or "/" in ref["id"]):
        raise DataError(f"invalid {kind} reference")
    return f"{ref['id']}--{ref['revision']}"


def _rows(files, kind):
    prefix = f"sces/records/{kind}/"
    for path in sorted(files):
        if path.startswith(prefix):
            row = parse(files[path])
            token = _token(row, kind)
            if path != f"{prefix}{token}.json":
                raise DataError(f"invalid {kind} attachment identity")
            yield token, row


def _support(doc, files, omitted):
    # The projection names a claim as evidence. Rejoin that key to the exact
    # sources. Do not guess how to handle derived claims or substitute sources.
    if (doc["source"] != digest(encode([doc["records"], doc["attachments"]]))
            or doc["edition"] != "1.0.0-research." + doc["source"][:16]):
        raise DataError("stale projection")
    if doc["evidence"]["projection"]["status"] != "policy":
        raise DataError("expected research projection policy")
    sources = dict(_rows(files, "source"))
    if omitted.difference(sources):
        raise DataError("unknown source revision")
    bindings = {}
    for row in doc["records"]:
        key = row["id"]
        if (row["links"] or set(row["evidence"]) != {key, "projection"}
                or doc["evidence"][key]["status"] != "supported"
                or any(fact["evidence"] != [key] for fact in row["facts"].values())):
            raise DataError("expected direct supported claims only")
        bindings[key] = {}

    affected = {}
    for edge_id, edge in _rows(files, "dependency"):
        key = _token(edge["claim"], "claim")
        source = _token(edge["basis"], "source")
        if (key not in bindings or edge["relation"] != "support" or source not in sources
                or sources[source]["upstream"]):
            raise DataError("expected direct source support only")
        bindings[key][edge_id] = source
        if source in omitted:
            affected.setdefault(key, []).append(dict(source=source, dependency=edge_id,
                                                      locator=edge["citation"]["locator"]))

    # A multi-source claim must not silently survive a dropped or retargeted
    # edge. Compare against both attachment inventories, without asserting
    # anything about execution authenticity or current eligibility.
    seen = set()
    for _, event in _rows(files, "disposition"):
        key = _token(event["target"], "claim")
        if (key in seen or not bindings.get(key) or event["evidence"] != "supported"
                or event["verification"] != "independently-reviewed"):
            raise DataError("expected one supported disposition per claim")
        seen.add(key)
        raw = files[f"sces/records/claim/{key}.json"]
        for field, phase in (("research", "research"), ("review", "independent-review")):
            ref = _token(event[field], "verification")
            run = record(files, "verification", ref)
            pairs = [(_token(item["dependency"], "dependency"), _token(item["source"], "source"))
                     for item in run["acquisitions"]]
            if (run["phase"] != phase or run["claim"] != event["target"]
                    or run["claim_sha256"] != digest(raw) or run["conclusion"] != "supported"
                    or sorted(pairs) != sorted(bindings[key].items())):
                raise DataError("source bindings differ from inspection records")
    if seen != set(bindings):
        raise DataError("missing claim disposition")
    return affected


def simulate(path, request, *, without_sources, expected):
    """Repeat a request without one or more sources, leaving the package intact."""
    if not isinstance(expected, str) or not expected:
        raise DataError("simulation requires the original knowledge digest")
    if (not isinstance(without_sources, list) or not without_sources
            or not all(isinstance(item, str) for item in without_sources)
            or len(set(without_sources)) != len(without_sources)):
        raise DataError("expected distinct source revisions")
    engine, files = open_index(path, expected)
    # Engine 1.1.1 exposes a checked document and checked attachments through
    # separate public APIs. Pin both reads to the same canonical document.
    doc = read_package(path)
    if digest(encode(doc)) != expected:
        raise DataError("knowledge document changed during replay")
    affected = _support(doc, files, set(without_sources))
    baseline = query(engine, files, request)
    replay = dict(expected=expected, without_sources=sorted(without_sources), request=request)
    run = dict(simulation="hypothetical source withdrawal", adapter=VERSION_ADAPTER,
               qualification="unqualified", base=engine.identity, replay=replay,
               affected=affected, blocked=[], answer=None)
    # Validate inputs and comparison scope on the original. Never return
    # archived observations for an affected lookup, comparison or traversal.
    kind = doc["rules"]["operations"][request["operation"]]["kind"]
    if kind in {"get", "compare", "traverse"}:
        used = {ref for trace in baseline["result"]["trace"] for ref in trace["evidence"]}
        run["blocked"] = sorted(used.intersection(affected))
        if run["blocked"]:
            return run
    elif kind not in {"search", "filter"}:
        raise DataError("unsupported simulation operation")

    for key in affected:
        doc["evidence"][key]["status"] = "withdrawn"
    doc["source"] = digest(encode([VERSION_ADAPTER, expected, replay["without_sources"]]))
    doc["edition"] = "1.0.0-simulation." + doc["source"][:16]
    run["answer"] = query(Engine(doc), files, request)
    return run
