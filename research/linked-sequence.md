# Which node does an indexed edit change?

Provisional AI-1 research for [ten P1 questions](linked-sequence-brief.md).
The [OpenJDK jdk-21+35 procedure](https://github.com/openjdk/jdk/blob/890adb6410dab4606a4f26a942aed02fb2f55387/src/java.base/share/classes/java/util/LinkedList.java#L517-L591)
distinguishes positions that hold elements from gaps where an element
can be inserted. Use a valid base instance, one thread, ordinary successful
allocations and counters within range. The examples describe the source.
They give no time or memory guarantee.

## The gap after the last item

Start with an empty list. Inserting at zero creates the first node. Reading
or removing at zero on the original empty list throws
`IndexOutOfBoundsException`. After the insertion, a read at zero succeeds,
even when the stored reference is null. Now the gap after the last item
has index one.

| Integer position i, current length n | Read | Insert | Remove by position |
| --- | --- | --- | --- |
| i below zero or above n | Reject | Reject | Reject |
| i equals n | Reject | Append | Reject |
| i from zero through n − 1 | Return the item | Insert before that item | Unlink the node and return its item |

The [guards](https://github.com/openjdk/jdk/blob/890adb6410dab4606a4f26a942aed02fb2f55387/src/java.base/share/classes/java/util/LinkedList.java#L543-L572)
run before the lookup or linking helper. See the proposed
`p1-dll-index-failure--1`, `p1-dll-insert-failure--1` and
`p1-dll-remove-failure--1` records and the corresponding position records
under [claims](../sces/records/claim/).

## Two equal values, three different operations

Take five nodes in order, **A₀ B₁ A₂ C₃ D₄**. The subscripts mark the
original nodes. The two A nodes hold equal values. Try each operation
separately on that original list.

1. **Read position 2.** At equality in the [direction test](https://github.com/openjdk/jdk/blob/890adb6410dab4606a4f26a942aed02fb2f55387/src/java.base/share/classes/java/util/LinkedList.java#L577-L591),
   the cursor starts at D₄ and follows previous links to C₃ and A₂.
   The caller receives A. The same read at position zero would also
   return A but would start at the first node.
2. **Insert X at position 2.** First find A₂ as above. Its previous link
   gives B₁. The [insertion helpers](https://github.com/openjdk/jdk/blob/890adb6410dab4606a4f26a942aed02fb2f55387/src/java.base/share/classes/java/util/LinkedList.java#L151-L177)
   create a new node. On this branch X sits between B₁ and A₂.
   Inserting at position 5 instead uses the saved tail D₄.
3. **Remove position 2.** The [unlink helper](https://github.com/openjdk/jdk/blob/890adb6410dab4606a4f26a942aed02fb2f55387/src/java.base/share/classes/java/util/LinkedList.java#L220-L244)
   saves the item and connects B₁ and C₃ in both directions.
   The remaining nodes are **A₀ B₁ C₃ D₄**. Choosing the first equal
   value would have removed A₀ and left B₁ at the front. Removing
   the only node in a singleton resets both endpoints.

Use the three position and three predecessor records above, with the form
`p1-dll-<operation>-<dimension>--1` for `index`, `insert` and `remove`.
The node construction question uses `p1-dll-insert-allocation--1`.
The examples assume a numeric position. A caller holding a node would
start a different procedure. No general claim about finding an arbitrary
position follows from examining the final link updates alone.

These proposals rely on one implementation revision. Recheck on a
different version, a correction, changed input conditions, loss of access,
or a new counterexample. No upstream listing is included. These records
confer no qualification or release authorization.
