# P4 pilot • Which key identifies the entry?

The [publisher listing](https://algs4.cs.princeton.edu/code/edu/princeton/cs/algs4/IndexMinPQ.java.html)
distinguishes the integer naming the entry from the value that orders it.
See source pq-indexed revision 1 for the inspected digest and the two
dependency records for exact HTML lines. The question is restricted to
strict changes of existing entries in this variant. The two proposed claims
are pq-decrease and pq-increase at revision 1. Neither is selected for release.

For example, let the entries be A at priority 2, B at 5 and C at 5 in
that heap order. Decreasing C to 1 exchanges C with A. Increasing C back
to 6 exchanges C with A again. The caller can name C even when B ties it.
The request to change "the 5" in the initial state cannot specify which
entry should move. A mutable array position is usable only while current.
These are illustrative traces. No stable tie order is assumed.

## Bounded check

Run `python -B -m unittest discover -s tests -p test_priority.py -v`.
The test model stores distinct integer IDs and uses strict comparisons.
Its key-only policy scans the entire array to establish uniqueness.
It counts order comparisons separately from direction selection and
counts inverse writes separately from swaps. Map creation and handle
acquisition are outside the modeled call. The test rebuilds the map before
each call and checks every write pair. It makes no setup cost claim.

For sizes 1 through 5 and priorities 0 through 2, respectively 3, 6, 14,
25 and 53 arrays satisfy parent order. A strict step can select any of
n IDs and one of two replacement values. Squaring that count for each
initial array gives 7,512 completed pairs per ID-based or current-position
mode. For priority-only selection, remove each singleton value in turn,
add each distinct replacement and count twice the remaining singleton
values. This yields 12, 24, 42, 46 and 68 pairs, totaling 192. Rejected
ambiguous attempts leave the array and priorities unchanged.

## Limits

The implementation listing can substantiate the prescribed direction and
inverse updates. Its timing summary alone does not establish a proof for
priority-only access. Further analysis must bind the location, repair,
map maintenance, allocation and validity assumptions separately. The
unordered and non-indexed comparisons remain open. Preserve the distinction
between these finite observations and reviewed asymptotic results.
