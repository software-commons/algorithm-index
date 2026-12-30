# P2 • Search boundary and cost model

The [fixed N4950 source](https://github.com/cplusplus/draft/blob/4e4de1df8ee941255b653b61d0a62050b34cf8c9/source/algorithms.tex#L7176-L7238)
supplies an abstract lower-bound contract. The index models its procedure
and assumptions independently of programming language. The scope is the
inspected working draft. No product or implementation support is implied.

## Questions frozen in AI-1

What position does the procedure return? What comparison bound is required?
What movement does the general discussion describe? Evaluate each for an
indexed range and for forward traversal, with n at least one. Preserve the
distinction between a normative number of comparisons and descriptive steps.

| Resource or contract | Random access | Forward iteration |
| --- | --- | --- |
| Boundary | lb-index-partition | lb-forward-partition |
| Comparison upper bound | lb-index-comparisons | lb-forward-comparisons |
| Iterator step upper bound | lb-index-advances | lb-forward-advances |

All references here denote revision 1. Each dependency record links to
binary-draft revision 1. Both variants have logarithmic comparison bounds.
The stated movement bounds are logarithmic by index and linear by forward
iteration. Neither establishes elapsed time, a tight lower bound or a cost
for producing a suitable range.

## Counterexample and finite checks

For values [1, 3, 2] and target 2, the sequence of less-than results is
[true, false, false]. The boundary is the second position. A check there
would miss the final 2. The boundary contract alone therefore cannot
answer a first-match request on this input. Separately, an arbitrary-match
search can stop at the middle of [2, 2, 2].

Run `python -B -m unittest discover -s tests -p test_search.py -v`.
The independent reference models in the test use direct indexing or
a chain of forward-only links. They enumerate 1,100 sorted range and key
pairs for lengths 0 through 9 with values 0 through 2 and targets -1 through
3. A second check exhausts partitioned inputs of lengths 0 through 6 over
three values and targets. The extra comparison for membership is outside
the boundary search count. Empty ranges are tested separately from the
nonempty evidence scope. The tests establish bounded behavior only.
