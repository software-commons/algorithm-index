# P5 • Ordering, stability and resource boundaries

The [counting-sort analysis](https://ir.cwi.nl/pub/23074/23074D.pdf)
describes the integer procedure in Listing 1. The six count-reverse claims
at revision 1 cover ordering, multiplicities, stability of occurrence
origins, the key domain, key comparisons and counter cells. They require
positive k and keys in [0,k), exact arithmetic and adequate distinct arrays.
The high-level position argument controls. The printed specification omits
the lower bound and an adjacent-index check can overrun. The authors'
adapted prover example has a different scope. No local proof replay is claimed.

For input 2a, 1b, 2c, inclusive totals and reverse scatter place 2c last,
then 1b first and 2a in the middle. Changing only the scan direction
exchanges the origins of the twos. This finite contrast tests the scope
of the stability claim. Raising k changes the k-cell counter allocation
even at fixed length. A separate result array is required. Zero comparisons
between keys does not imply zero work.

The [functional merge analysis](https://isabelle.in.tum.de/website-Isabelle2022/dist/library/HOL/HOL-Data_Structures/document.pdf)
covers a recursive split and a left-preferring merge. Four merge-left
claims at revision 1 cover ordering, multiplicities, recursion and an upper
bound of n log₂ n element comparisons for power-of-two lengths. Keep that
restriction even though the tests include other lengths. The reported
ordered-list theorem alone does not qualify a claim about tagged stability.

Run `python -B -m unittest discover -s tests -p test_sorting.py -v`.
Enumerate all 9,841 words of lengths 0 through 8 on three keys. Check
tag order after changing one tie decision or scatter direction. Vary the
range independently and reject out-of-domain keys. The independent review
used 97,742 inputs per procedure. No timing or universal ranking follows.
