# Bounded cost and sorting exercises

These expectations precede execution. They cover AI-1 challenges 4 through 6 at Algorithm Index revision `d43a5aa8868a519a04fd5e1fa9917cefe59361e7`. Each function in `algorithm_lab.bounds.OPERATIONS` takes a single JSON object. Every result includes `status`, `preconditions`, `events`, `counts` and a limited scope. Examples and supplied assumptions are synthetic. A finite trace cannot establish an asymptotic guarantee, research acceptance or a timing prediction.

Use exact field names and JSON types. Extra fields, invalid ranges, booleans in integer fields and negative weights raise `ValueError`. Keys are integers from −1,000,000 through 1,000,000. All positions start at zero. Resource counts cover the named model, excluding validation, trace storage and the reviewer's output checks.

## A4 • bound

For a missing key, enumerate each home slot of a linear probing table. A deleted slot continues the search. An empty slot or a complete circuit stops it. Accept 1 through 32 slots. Report live load and used load including tombstones separately. For a tree, insert 1 through 32 distinct keys into an ordinary unbalanced binary search tree. Trace successful lookups in insertion order. One three-way comparison counts per visited node. Report height in edges and separate setup work from lookup work.

```json
{"kind":"probe","slots":["live","deleted","empty","empty"],"weights":[1,1,1,1],"request":"worst","evidence":"expected","limit":3}
```

Expect costs [3,2,1,1], live load 1/4, used load 2/4, worst 3 and mean 7/4. Status is `insufficient` for the requested worst guarantee under expected evidence alone. Lowering the limit to 2 gives `refuted` from the explicit first path while retaining the evidence gap. Requesting expected cost at limit 2 gives `satisfied`. Weights [1,0,0,0] refute that request. Replacing the deleted slot with an empty one gives costs [2,1,1,1]. An all-deleted table of size three costs three probes from every start.

```json
{"kind":"tree","keys":[2,1,3],"request":"worst","evidence":"worst","limit":2}
```

Expect height 1, two setup comparisons, lookup costs [1,2,2] and `satisfied`. Inserting [1,2,3] instead gives height 2, three setup comparisons and a three-comparison counterexample.

Both `request` and `evidence` select `worst` or `expected`. The limit is an inclusive integer upper threshold from 0 through 1,000,000. Optional `weights` assign one integer from 0 through 1,000,000 to each home or key, with a positive total. Means are exact fractions over this finite population. The worst case includes zero-weight entries. An expected request without weights is `unresolved`. Evidence from another quantifier is `insufficient` for transfer. A concrete violating path or fully specified mean can independently refute the finite request. The model makes no assumption of uniform hashing or balanced trees.

## A5 • merge

Accept 0 through 64 keys. The origin tag is the input position. Compare only keys in a top-down merge using the floor midpoint and one reusable buffer. Choose `left` or `right` only when equal. A null tie rule gives `unresolved`. A completed trace gives `traced`. Report observed stability, a reversed equal-key pair when present, sortedness and permutation separately.

```json
{"keys":[2,1,1,0],"ties":"left"}
```

Expect origin order [3,1,2,0] and five comparisons. Changing only the tie rule gives [3,2,1,0] and four comparisons because taking the right equal item exhausts the right half. Both use eight buffer writes, eight copy-back writes, four output slots, four buffer slots and three active recursive frames at peak. Empty and singleton inputs use zero comparisons, zero buffer slots and one root frame. Reversed distinct keys [3,2,1,0] take four comparisons for either rule. A stable result on one input does not imply universal stability.

## A6 • counting

Accept 0 through 64 keys in the half-open interval [0,k) for integer `k` from 1 through 1024. The model uses direct integer addressing. Build exclusive end positions by cumulative counts, decrement the selected end and scatter the tagged item. A null direction gives `unresolved`.

```json
{"keys":[2,1,1,0],"k":3,"scatter":"reverse"}
```

Expect origin order [3,1,2,0] for `reverse` and [3,2,1,0] for `forward`. For n items count k counter initializations, n increments, k−1 prefix additions, n decrements, n output writes and zero pairwise key comparisons. Raising k from 3 to 1024 at fixed input raises workspace from 3 to 1024 counters and prefix additions from 2 to 1023. Output stays at four slots. Reject k equal to 2 for this input.

## A6 • guarantee

Check the form of a request against caller-supplied premises. Model, operation and variant, resource, regime, quantifier and expression must match exactly. Include relevant distribution, load, height and range assumptions in the regime. Labels are opaque printable ASCII strings of 1 through 96 characters without surrounding spaces. No algebraic equivalence or transfer between models is inferred.

```json
{"request":{"operation":"merge-left","model":"comparison","resource":"comparisons","regime":"distinct","quantifier":"worst","expression":"n log n","relation":"tight"},"records":[{"operation":"merge-left","model":"comparison","resource":"comparisons","regime":"distinct","quantifier":"worst","expression":"n log n","relation":"upper","state":"assumed"}]}
```

Expect `insufficient`. An assumed matching lower record as well yields `matched`. An assumed tight record supplies both directions. An explicit refutation of either component refutes tightness. A refutation of tightness alone leaves each component undecided. A different model or quantifier cannot supply support. No matching component gives `insufficient`. Unknown, withdrawn or conflicting applicable premises give `unresolved` when the requested result cannot otherwise be decided. Records may be null for unavailable evidence, or an array of at most 32 entries. States are `assumed`, `refuted`, `unknown` and `withdrawn`. Quantifiers are `expected`, `worst` and `amortized`. Relations are `upper`, `lower` and `tight`.

## Independent checks

Enumerate all ternary words through length six against a key-and-origin reference order, all three-state probe tables through size five against circular distance to emptiness, and all insertion orders through five distinct keys against recursive partitions. Check exact primitive counts, zero-weight paths, model changes, missing evidence and independent relation directions. Preserve any failing request and expectation when reviewing a change.
