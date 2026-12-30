# P1 • Fixed indexing and insert-only doubling

The [chapter 10 definition](https://docs.oracle.com/javase/specs/jls/se25/html/jls-10.html)
governs the chosen checked, zero-origin contract. A length n admits integer
indices 0 through n−1, with no valid index at zero length. A negative index
or one at least n causes a bounds exception. The length is fixed for that
object. See fixed-index, fixed-bounds and fixed-length revision 1.
No access-time bound follows from this definition.

## One append and a prefix

The [formal analysis](https://isa-afp.org/browser_info/current/AFP/Amortized_Complexity/document.pdf)
is pinned by the digest in array-afp revision 1. See section 1.2, DynTable1
and its amortized interpretation. Use natural size n and capacity L for
an insert-only sequence starting at (0,0). At zero capacity the first
insertion creates one slot. At positive full capacity an insertion doubles
capacity. Otherwise capacity stays fixed. Reachable states satisfy
L/2 ≤ n ≤ L. The respective evidence is doubling-first, doubling-resize
and doubling-slack, all revision 1.

In that abstract model the call costs n+1 at positive full capacity and
one otherwise (doubling-call revision 1). A prefix of m insertions costs
at most 3m in total (doubling-total revision 1). The fifth call costs five
units, while the first five together cost twelve. Charging the sequence
average as a worst-case call bound is invalid. The claims exclude
allocation costs, failure, deletion, shifts and a changed growth policy.

## Adverse check

The [discovery lecture](https://www.cs.cornell.edu/courses/cs3110/2009sp/lectures/lec21.html)
shows the first five costs as 1, 2, 3, 1, 5. Substitution in its displayed
geometric sum with upper index 2 gives 5 + 0.5 + 1 + 2 = 8.5. That expression
cannot bound twelve. Retain array-cornell as a discovery source only.
The formal proof and its cost function control the model.

Run `python -B -m unittest discover -s tests -p test_arrays.py -v`.
Test prefixes through 1,025 calls include zero initialization, full states
and the next append. The alternate grow-by-one trace costs 21 units after six
calls and defeats a 3m estimate. The separate reviewer tested 65,538 prefixes
and 8,901 index cases. Neither execution reran the proof assistant.
