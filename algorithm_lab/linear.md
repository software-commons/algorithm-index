# Priority updates, first equality and appends

## Frozen expectations

These three local experiments use invented inputs. They count explicit steps
of the models below. No timing estimate, publication decision, general proof
or claim about a product follows from a trace.

Call `OPERATIONS[name](arguments)` with exactly the fields in the examples.
All positions and origins start at zero. Numbers are integers in the inclusive
range −1,000,000 through 1,000,000. Booleans, floats, extra fields, omitted
fields and malformed shapes raise `ValueError`. An explicit JSON null is
allowed only in the unknown cases described below. A caller receives fresh
JSON data. Input lists and objects remain untouched.

Every response includes `status`, `reason`, `preconditions`, `result`, a
deterministic `trace` and `metrics`. Only `ok` carries a result. The other
statuses are `blocked` for a violated precondition or failed operation,
`ambiguous` for a duplicate target key and `unknown` for insufficient
information. A failed sequence stops before applying the offending update.
Its prior completed steps remain visible under `steps`. Validation, invariant
checks, logging and output construction are outside the primitive counts.

## A1 · priority

```json
{"priorities":[2,5,5],"locator":"map","changes":[{"direction":"decrease","target":2,"value":1},{"direction":"increase","target":2,"value":6}]}
```

Supply a binary min-heap of at most 32 priorities and at most 32 changes.
The initial index is the permanent entry identity. The example moves origin
2 to the root, then back to index 2. The final priorities by origin are
`[2,5,6]`. Expect two map probes, three repair comparisons, two swaps and
four inverse writes in addition to three initial map writes.

Choose one locator per run. A map target is an origin. A handle target is
also an origin and requires a current `slot` on every change. A key target
is the old priority. Origin and slot range from 0 through 31. Null priority,
target or slot denotes missing information. The map is built once. Each
handle costs one slot check. Key lookup scans every live entry to confirm
uniqueness. These costs are separate from the strict comparisons that repair
the heap. A smaller priority moves up and a larger priority moves down.
Equal priorities never cause a swap. Tied children favor the left child.
No stable ordering among all tied entries is assumed.

For the same starting heap, key 5 identifies two entries and must stop.
Repeating handle slot 2 for the second change must stop as stale. A valid
handle uses slot 0 for that step. Missing targets, unchanged values, reversed
directions and an unordered starting heap cannot complete the request.
Inspect the origin permutation, inverse positions, minimum ties and priority
by origin after every successful change.

## A2 · first_equal

```json
{"values":[2,2,2],"key":2,"access":"forward","order":"sorted","strategy":"lower_bound"}
```

Supply at most 64 values. Choose random or forward access. Declare the order
as sorted, partitioned, unsorted or unknown. The strategies are lower_bound,
linear and any. Unknown access and null keys or elements prevent a decision.
The model checks any asserted sorted or partitioned premise separately from
the search. A partition consists of a prefix below the key and a suffix of
values at least as large. Unsorted declares no usable order guarantee.
Linear search needs no order guarantee. It may inspect unordered data.

The example must return origin 0 after two order tests, one final equality
test and four forward advances including three to establish length. Random
access needs two midpoint jumps and no advances on the same input. The
random-access any strategy can return witness 1 in the trace. That witness
alone cannot establish first equality. A witness at zero or an exhaustive
miss on sorted input is decisive. Forward access supports linear search
and lower_bound. The any strategy requires random access and sorted input.

For `[1,3,2]` and key 2, the partition boundary is 1. A greater element
there leaves first equality open. Linear search must find origin 2. A
matching boundary does establish the first equal element. A boundary at
the end establishes absence. A broken partition, a false sorted premise
or missing order for binary search must withhold a first-equal result.
Successful absence uses `found` false with a null origin. A jump counts one
indexed midpoint selection. An advance counts a one-position move, including
a move to the end. The forward cursor setup walk is included in advances
and identified separately. The simulated linked representation is supplied
outside these counts.

## A3 · append

```json
{"initial":[],"capacity":0,"values":[9,9,4,2,7,5],"growth":"double","limit":16}
```

Supply up to 32 existing entries and 64 appends. Capacity and the allocation
limit range from 0 through 128 slots. Each appended value gets its own
origin following the existing entries, even when values repeat. Full
storage doubles from a positive capacity and grows from zero to one under
double. Increment adds one slot. Fixed refuses growth. An unknown policy
withholds a decision. All four policy names use lowercase letters.
Exceeding the limit blocks the resize without clipping its proposed size.
The limit applies to each backing array separately. During growth the model
also records peak slots occupied by both arrays before the old one is freed.

Each successful call charges one for insertion and one per existing entry
copied during growth. No charge is assigned to reservation or deallocation.
The example's costs must be `[1,2,3,1,5,1]` with total 13. Increment must
cost 21. A single append to four entries at capacity four must cost five
under doubling. Starting at size five and capacity eight must cost one.
Fixed storage at capacity four cannot take a fifth item. A doubling request
for eight slots with a limit of seven also fails.

Only a complete doubling run starting with zero size and zero capacity
compares the measured sequence total to three times the number of appends.
The empty sequence costs zero. Preloaded arrays, changed policies and
incomplete runs leave that comparison null. No sequence comparison is
applied to each individual call.

## Independent checks

Enumerate small heaps with repeated priorities and two successive changes.
Use identity updates and parent order as the oracle. Check tie selection,
slot freshness and inverse snapshots. Enumerate short words and keys against
a direct first-index oracle and a separately counted partition prefix.
Verify append costs with prefix capacity formulas and independent sums for
incremental growth. Exercise malformed inputs, failure prefixes, maximum
sizes, input isolation and deterministic JSON replay.
