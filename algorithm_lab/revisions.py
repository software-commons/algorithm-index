"""Compute directed revision impacts while retaining the old snapshot for replay."""
from collections import defaultdict
from datetime import datetime
from graphlib import TopologicalSorter
import re

from . import digest, fields, require

IDENTITY = re.compile(r"(claim|source)/([a-z0-9][a-z0-9-]{0,127})--([1-9][0-9]{0,8})")
SUPPORT = {"support", "corroboration", "premise"}
REVIEW = {"context", "counterevidence"}


def reference(key):
    match = IDENTITY.fullmatch(key) if isinstance(key, str) else None
    require(match, "invalid revision reference")
    return match.groups()


def check_digest(value):
    require(isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value), "invalid digest")


def instant(text):
    require(isinstance(text, str) and
            re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", text),
            "expected a UTC instant at whole seconds")
    datetime.fromisoformat(text)
    return text


def validate(graph):
    fields(graph, "format nodes questions")
    require(graph["format"] == "ai-1/revisions/1", "unknown graph format")
    nodes, questions = graph["nodes"], graph["questions"]
    for rows in (nodes, questions):
        require(type(rows) is dict and 0 < len(rows) <= 4096, "expected 1 to 4096 entries")
    order = TopologicalSorter()
    edge_count = 0
    for key, node in nodes.items():
        kind, _, _ = reference(key)
        fields(node, "sha256 inputs due")
        check_digest(node["sha256"])
        instant(node["due"])
        parents = node["inputs"]
        require(type(parents) is dict and parents.keys() <= nodes.keys(), "missing prerequisite")
        edge_count += len(parents)
        require(edge_count <= 16384, "too many edges")
        for parent, roles in parents.items():
            owner, _, _ = reference(parent)
            possible = ({"upstream"} if kind == "source" else
                        ({"premise"} if owner == "claim" else {"support", "corroboration"}) | REVIEW)
            require(isinstance(roles, list) and roles and all(isinstance(v, str) for v in roles)
                    and roles == sorted(set(roles)) and set(roles) <= possible, "invalid input roles")
        if kind == "claim":
            require(any(SUPPORT.intersection(roles) for roles in parents.values()), "unsupported claim")
        order.add(key, *parents)
    for question, answer in questions.items():
        require(isinstance(question, str) and 0 < len(question) <= 256 and question.strip()
                and reference(answer)[0] == "claim" and answer in nodes, "unknown question or claim")
    return list(order.static_order())


def incident(row, graph):
    require(type(row) is dict and row.get("kind") in ("withdrawn", "revised", "disputed"),
            "unknown incident")
    revised = row["kind"] == "revised"
    fields(row, "target kind at successor sha256" if revised else "target kind at")
    instant(row["at"])
    old = reference(row["target"])
    require(row["target"] in graph["nodes"], "incident outside snapshot")
    if revised:
        new = reference(row["successor"])
        require(new[:2] == old[:2] and int(new[2]) > int(old[2]), "invalid successor")
        check_digest(row["sha256"])
        bound = graph["nodes"].get(row["successor"])
        require(not bound or bound["sha256"] == row["sha256"], "conflicting successor digest")


def impact(request):
    fields(request, "snapshot pin at incidents")
    graph = request["snapshot"]
    at = instant(request["at"])
    order = validate(graph)
    check_digest(request["pin"])
    require(request["pin"] == digest(graph), "stale snapshot")
    changes = request["incidents"]
    require(type(changes) is list and len(changes) <= 128, "expected at most 128 incidents")
    causes = defaultdict(set)
    pins = {}
    events = {}
    for row in changes:
        incident(row, graph)
        if row["kind"] == "revised":
            require(pins.setdefault(row["successor"], row["sha256"]) == row["sha256"],
                    "conflicting successor digest")
        label = digest(row)
        require(label not in events, "repeated incident")
        events[label] = row
        if row["at"] <= at:
            causes[row["target"]].add(label)
    # Record direct edges once, including both arms of a diamond. Avoid
    # enumerating exponentially many paths through common subexpressions.
    affected = {}
    for key in order:
        node = graph["nodes"][key]
        if at > node["due"]:
            causes[key].add("past-due")
        inputs = {k: list(roles) for k, roles in node["inputs"].items() if k in affected}
        if inputs or causes[key]:
            affected[key] = dict(direct=sorted(causes[key]), via=inputs)
    held, unchanged = {}, {}
    for name, claim in graph["questions"].items():
        (held if claim in affected else unchanged)[name] = claim
    active = {k: row.copy() for k, row in events.items() if row["at"] <= at}
    return dict(status="withheld" if held else "unchanged", at=at, snapshot=request["pin"],
                affected=affected, incidents=active, withheld=held, unchanged=unchanged,
                qualification=None)


OPERATIONS = {"impact": impact}
