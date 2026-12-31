"""Provisional A7 comparison on fixed synthetic inputs. See dfs-frames.md."""

import argparse
from collections import Counter
from hashlib import sha256
from itertools import permutations, product
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
MODEL = "2463107899c054f526f120842dc59c2f51f44489e81ae4ae078f6a2bd564d45c"


def check_model(raw):
    if sha256(raw.replace(b"\r\n", b"\n")).hexdigest() != MODEL:
        raise ValueError("A7 model changed. Use the revision in dfs-frames.md.")


def load_model():
    source = ROOT / "algorithm_lab" / "graph.py"
    check_model(source.read_bytes())
    from algorithm_lab import graph
    if Path(graph.__file__).resolve() != source:
        raise ValueError("Expected the local A7 model")
    return graph.traverse


def simple_paths(n, arcs):
    """Find the first simple path per ordered pair without using a DFS."""
    if not 0 <= n <= 4:
        raise ValueError("The enumeration is limited to four vertices")
    links = set(arcs)
    paths = {}
    for size in range(1, n + 1):
        for p in permutations(range(n), size):
            if all(pair in links for pair in zip(p, p[1:])):
                key = (p[0], p[-1])
                paths[key] = min(paths.get(key, p), p)
    return paths


def expected(n, paths, attempts):
    """Rank path prefixes before descendants on entry and after them on exit."""
    chosen = {}
    for rank, root in enumerate(attempts):
        for v in range(n):
            if (root, v) in paths:
                chosen.setdefault(v, (rank,) + paths[root, v])
    order = sorted(chosen, key=chosen.get)
    finished = sorted(chosen, key=lambda v: chosen[v] + (n,))
    parents, depth, roots = [None] * n, [None] * n, []
    for v in order:
        path = chosen[v]
        depth[v] = len(path) - 2  # Skip attempt rank and the root.
        if depth[v]:
            parents[v] = path[-2]
        else:
            roots.append(v)
    return dict(order=order, finished=finished, roots=roots, parents=parents, depth=depth)


def eager(n, edges, root):
    """Fix parents on scheduling, pushing larger neighbors first."""
    stack, seen, order, parents = [root], {root}, [], [None] * n
    while stack:
        v = stack.pop()
        order.append(v)
        for w in sorted((b for a, b in edges if a == v), reverse=True):
            if w not in seen:
                parents[w] = v
                seen.add(w)
                stack.append(w)
    return dict(order=order, parents=parents)


def compare(traverse, edges, root, paths):
    params = dict(vertices=4, edges=[list(e) for e in edges], starts=[root],
                  algorithm="dfs-stack", representation="list", directed=True, scope="reachable")
    predicted = expected(4, paths, [root])
    other = eager(4, edges, root)
    result = traverse(params)
    if any(result[k] != v for k, v in predicted.items()):
        raise ValueError(f"Frame result disagrees with path enumeration on {params}")
    frame = {key: result[key] for key in other}
    if sorted(frame["order"]) != sorted(other["order"]):
        raise ValueError(f"Different reached vertices on {params}")
    differences = [key for key in other if other[key] != frame[key]]
    return dict(input=params, frame=frame, eager=other, differences=differences)


def graphs(n, directed, loops):
    possible = [(u, v) for u, v in product(range(n), repeat=2)
                if (directed or u <= v) and (loops or u != v)]
    for mask in range(1 << len(possible)):
        yield [edge for i, edge in enumerate(possible) if mask & (1 << i)]


def census(traverse):
    counts = Counter()
    stream = sha256()
    for edges in graphs(4, directed=True, loops=False):
        paths = simple_paths(4, edges)
        for root in range(4):
            case = compare(traverse, edges, root, paths)
            counts["_and_".join(case["differences"]) or "neither"] += 1
            raw = json.dumps(case, sort_keys=True, separators=(",", ":")) + "\n"
            stream.update(raw.encode())
    return dict(cases=sum(counts.values()), differences=dict(counts), sha256=stream.hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--census", action="store_true", help="compare all four-vertex cases")
    args = parser.parse_args()
    traverse = load_model()
    edges = [(0, 1), (0, 2), (1, 2)]
    report = dict(status="provisional", qualified=False, model_sha256_lf=MODEL,
                  example=compare(traverse, edges, 0, simple_paths(4, edges)))
    if args.census:
        report["census"] = census(traverse)
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    main()
