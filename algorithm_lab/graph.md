# Traversals and repeated searches

These two local experiments use synthetic inputs. Compare the traces and their
separate counters. Neither operation supplies timing estimates, an asymptotic
bound, a best strategy, or evidence qualification. Both require exact JSON
fields and reject malformed inputs with `ValueError`.

Call `OPERATIONS["traverse"](arguments)` or `OPERATIONS["workload"](arguments)`.
The `observed` status describes a completed local run. A `blocked` workload
has no answers. Both return `preconditions`, `withheld`, `trace` and `counts`.
Each event array starts with its counter name and contributes one to that
counter. Subsequent items identify operands, indices or sizes. All counters
use logical units. No trace changes its input.

## A7 · traverse

```json
{"vertices":5,"edges":[[0,1],[0,2],[1,3],[2,3],[3,0]],"directed":true,"representation":"list","algorithm":"bfs-enqueue","starts":[0],"scope":"reachable"}
```

Number vertices from zero. `vertices` ranges from 0 through 32. Supply at most
256 endpoint pairs and 64 starts. The representation is `list` or `matrix`.
Use a Boolean for direction. An undirected edge contributes two arcs except
that a loop contributes one. Keep parallel arcs and visit neighbors by ascending
vertex number. Lists maintain sorted rows by insertion. A matrix cell stores
the arc count. Setup counts initialized rows, zeroed cells, arc writes, list
comparisons and shifts. Storage counts logical slots, excluding the input,
container overhead and trace.

Both FIFO variants seed all starts together. `bfs-enqueue` marks on entry.
`bfs-removal` permits duplicate pending entries and discards stale removals.
The first removal fixes the parent. `dfs-recursive` and `dfs-stack` enter one
root at a time and resume the parent frame after each child. A discovery mark
persists for the entire run. Every expanded vertex consumes its row exactly
once. After the ordered starts, `all` tries every vertex in ascending order.
`reachable` stops when the supplied starts are exhausted. Empty starts therefore
produce no reachable vertices. Directed forest roots do not classify strong or
weak components.

For the example expect FIFO visit order `[0,1,2,3]`, parents
`[null,0,0,1,null]`, five arc examinations, four queue insertions and peak
queue size two. Marking on removal adds one insertion and one stale removal.
Both DFS runs visit `[0,1,3,2]` and reach frame depth three. Matrix traversal
checks 20 cells. Complete traversal adds root 4 and checks 25 cells.
Reversing reachability on the single arc 0 to 1 from start 1 visits only 1
when directed and both vertices when undirected.

Read `order` and `finished` as the expansion and completion sequences.
Use `visited` to distinguish an unreachable vertex from a root whose parent
is also null. `depth` counts parent links. The traversal trace includes the
initialization of visited slots, every root attempt, queue or frame activity,
and separate events for examined cells and emitted arcs. `peak_frontier`
counts live queue entries or active DFS frames. Parent, depth, root and
order slots are output costs. A second encounter alone gives no cycle verdict.

## A8 · workload

```json
{"values":[3,1,3],"mutable":true,"steps":[{"op":"find","key":3},{"op":"find","key":2},{"op":"replace","index":0,"key":0},{"op":"predecessor","key":3},{"op":"ordered"}]}
```

Compare a scan with a reusable sorted position index on separate copies.
Preserve the current sequence order. The index uses stable insertion and a
binary lower bound. Scans build temporary sorted positions only for an
`ordered` request. Each `find` returns the first current position or null.
`predecessor` returns the first position of the greatest strictly smaller key,
or null. `ordered` returns positions in stable increasing key order.
`replace` rewrites an existing position. `insert` permits the end position.
`delete` takes just an existing index. Edits invalidate the cached order and
the next query rebuilds it. No query means no index construction. A valid
edit in a read-only workload blocks the whole comparison before execution.

Use at most 32 values at every step and 32 steps. Keys are integers from
−1,000,000 through 1,000,000. Indices are zero-based. No Boolean counts as
an integer. The example yields query answers `[0,null,1,[0,1,2]]` for both
runs. The scan needs one then three key comparisons for its two finds. Initial
index construction needs two comparisons, one shift and three insertions.
The second find reuses that index. One rebuild follows the edit.
On `[2,2,1]` a predecessor query for 3 returns position 0 and an ordered
query yields `[2,0,1]`.

The workload separates initial setup, later rebuilds, query work and mutations.
Count key comparisons, ordered position insertions and shifts, sequence writes
and shifts, and output slots separately. Report the peak number of auxiliary
positions and preserve each step's trace and counts. A tied comparison count
does not rank total work. Input checks, instrumentation, copies used to isolate
the runs and trace storage are outside the counters.

Inspect `runs.scan` and `runs.index` for answers and the final sequence.
Their corresponding `counts` and `trace` entries split work by phase.
The zero-based step number links a build or rebuild to its triggering query.
One scalar answer, including a null miss, occupies one output slot. An
ordered answer emits one slot per position. For keys 0 through 15 in order,
one find of 15 uses 16 comparisons in the scan and 20 including index setup.
Two finds use 32 and 25 respectively. Replacing position zero with zero
between the two finds invalidates the index even though the key stays the
same. The indexed run then needs 40 comparisons.

## Independent checks

Enumerate every directed and undirected simple graph with loops on up to
three vertices. Compare reachable sets with transitive closure, scan counts
with row totals and forest edges with the input. Compare orders across both
representations and both DFS forms. Separately test full density, empty rows,
cycles, duplicate starts, parallel arcs and simultaneous starts. For short
sequences with repeated keys compare both strategies with direct selection
and stable position sorting before and after edits. Reconcile counts against
events and exercise malformed inputs and all limits.
