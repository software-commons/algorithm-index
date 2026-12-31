# Who discovered vertex 2?

**Provisional local experiment for [AI-1, challenge 7](brief.md).**
Start at 0. The directed edges are 0→1, 0→2 and 1→2. Vertex 3 is
isolated. Can you reconstruct the tree from the visit order alone?

| Policy | Visit order | Parent of 1 | Parent of 2 |
| --- | --- | --- | --- |
| A7 stack with a saved iterator | 0, 1, 2 | 0 | **1** |
| Schedule all available neighbors at once | 0, 1, 2 | 0 | **0** |

The [A7 stack](https://github.com/software-commons/algorithm-index/blob/426a55ab9e3aeaecb27a89e5d69c3f079c1c59a3/algorithm_lab/graph.py#L186-L231)
pauses the scan of 0 after finding 1. The scan of 1 reaches 2 first.
When the scan of 0 resumes, 2 is already marked. The [contrast](dfs_frames.py)
assigns parents while pushing every unseen neighbor of 0, largest first.
It pops 1 next, but 2 already has a parent. Both procedures leave 3
unvisited. A null parent alone cannot distinguish 3 from the root.

## Reproduce the comparison

Use a trusted checkout with Python 3.12. Run from the repository root.
The commands use local synthetic inputs. The first prints the example,
the second adds the counts below, and the third runs six regression tests.

```sh
python -IB research/dfs_frames.py
python -IB research/dfs_frames.py --census
python -B -m unittest discover -s tests -p test_dfs_frames.py -v
```

The comparison covers all 4,096 subsets of the 12 possible directed
edges between distinct vertices numbered 0 through 3. Each graph has four
single-start trials, using adjacency lists and reachable scope. Both
policies reached the same vertices on all 16,384 trials.

| Difference | Trials |
| --- | ---: |
| Neither order nor parents | 9,984 |
| Parents alone | 5,376 |
| Order alone | 0 |
| Both order and parents | 1,024 |

For another example start at 1 with edges 0→2, 0→3, 1→0, 1→2.
The A7 walk visits 1,0,2,3. Scheduling both neighbors of 1 makes
the contrast visit 1,0,3,2. The [tests](../tests/test_dfs_frames.py)
reverse and duplicate these edges and deliberately inject a wrong parent
into the first example to check that the comparison detects it.

## How to check the expected tree

Enumerate permutations of distinct vertices of every length from one to
the graph size. Keep a path when every successive pair is an arc. For
each destination, choose the earliest root attempt with a path, then the
lexicographically first such path. This ranks 0→1→2 before 0→2.
Sort by attempt number and path to predict entry order. For exit order
append a number greater than every vertex to each path before sorting.
This puts descendants before their prefix. The preceding vertex gives
the parent, and the number of edges gives depth.

The same oracle checks both [A7 DFS forms](../algorithm_lab/graph.md)
on lists and matrices, using reachable and all scopes. Through three
vertices the inputs include every directed and undirected graph with
loops allowed and no parallel edges, and every ordered start sequence
of length zero through two. All 61,360 requests matched, including
14,240 with a repeated start. This separate check also examines frame
peaks, root attempts, marks, arc scans and matrix cell counts. The
eager contrast is outside this second comparison.

## Replay boundary

The observations used Windows CPython 3.12.16 on 2026-12-31 UTC.
The script checks the SHA-256 of
[graph.py](https://github.com/software-commons/algorithm-index/blob/426a55ab9e3aeaecb27a89e5d69c3f079c1c59a3/algorithm_lab/graph.py#L47-L248)
after converting CRLF to LF. The expected value is
`2463107899c054f526f120842dc59c2f51f44489e81ae4ae078f6a2bd564d45c`.
The census stream digest is
`487d7fedd2901ae61884ba9ff0597009cb565a1994a664ce5be16609226c0eaf`.
It covers each input, both orders and parent arrays, and the differences.
Edge bits follow ascending endpoint pairs, skipping loops, with the first
pair at bit zero. Iterate masks then roots in ascending order. Encode
each case as compact sorted-key JSON with one LF.

These results concern the two specified scheduling policies and finite
inputs. They supply no general proof, timing estimate, cycle classification,
component labels or evidence about an outside implementation. The path
enumerator checks local observations within this study. Independent
review remains outstanding. The [AI-1 cutoff](brief.md), coverage,
selection and qualification status are unchanged. Recheck after any
change to the model, input population, ordering convention or oracle.

Credit Software Commons Algorithm Index contributors for the reference
model at the linked revision. This exercise adds a separate comparison
and tests. Retain the [project notice](../NOTICE) and applicable
[code](../LICENSE) and [documentation](../LICENSE-DATA) terms.
