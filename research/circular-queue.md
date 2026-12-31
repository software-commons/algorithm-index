# What happens when a circular queue shrinks across a wrap?

Start with the empty eight-slot array in the [author listing](https://github.com/kevin-wayne/algs4/blob/ad3d5c4ddde295e7a9ad5550b76fb5dceced264a/src/main/java/edu/princeton/cs/algs4/ResizingArrayQueue.java#L39-L124).
Add A through H, remove A and add I. The queue is full again. I occupies
slot zero but B comes first. Two possible next steps reveal which index
matters.

| Step | Capacity | Head slot | Live order | Next insertion slot |
| --- | ---: | ---: | --- | ---: |
| Fill through H | 8 | 0 | A B C D E F G H | 0 |
| Remove A, add I | 8 | 1 | B C D E F G H I | 1 |
| Branch 1. Add J | 16 | 0 | B C D E F G H I J | 9 |
| Branch 2. From B through I, remove B through F | 8 | 6 | G H I | 1 |
| Continue branch 2. Remove G | 4 | 0 | H I | 2 |

At the last step H and I survive in old slots seven and zero. Removing G
advances the head to seven. Two items remain, exactly a positive quarter
of the old capacity. The replacement takes H first and I second. Scanning
the old array from zero would reverse them. With three items the resize
would have been premature. Removing the last item cannot trigger the
positive-count branch.

## Which rule controls each decision?

* **Add**. The full check uses the count before the insertion. Growth
  allocates a replacement and copies from the old head in logical order.
  The next slot after that copy is the old count. For the subsequent
  store, the [postfix expression](https://docs.oracle.com/javase/specs/jls/se21/html/jls-15.html#jls-15.14.2)
  selects the current index and advances the field while evaluating the
  subscript. The [array store](https://docs.oracle.com/javase/specs/jls/se21/html/jls-15.html#jls-15.26.1)
  uses the selected slot. The explicit reset at the array boundary
  follows the store, before the count increases.
* **Remove**. An empty removal throws `NoSuchElementException`. Otherwise
  the old slot is cleared. The head advances and wraps at the old length
  before the shrink test. Any replacement starts its copy at the advanced
  head and leaves the next insertion after the survivors.
* **Inspect**. A peek at an empty queue throws the same exception. Try
  adding a single null reference and peeking twice. Both calls return
  the stored reference. Removal makes the next peek an empty access.

## Recheck the source boundary

In the [offline kit](../OFFLINE.md), compare the two source removals.
First check that discovery prints the digest shown for this exact kit.

```sh
python -B -m algorithm_index research.zip '{"operation":"lookup","inputs":{"id":"p1-ring-enqueue-wraparound"}}'
python -B -m algorithm_index research.zip '{"operation":"filter","inputs":{"operation":"dequeue","dimension":"copy"}}'
python -B -m algorithm_index research.zip '{"operation":"filter","inputs":{"operation":"dequeue","dimension":"copy"}}' --digest 656213f8eb5c28f8efd9a8026527d688421e6b1b86776a543bd44c06377dd4ed --without-source p1-ring--1
python -B -m algorithm_index research.zip '{"operation":"filter","inputs":{"operation":"dequeue","dimension":"copy"}}' --digest 656213f8eb5c28f8efd9a8026527d688421e6b1b86776a543bd44c06377dd4ed --without-source p6-queue--1
```

Losing the circular listing affects ten answers. The filter lists the
unresolved records, including the shrinking copy. The traversal study
uses a different queue. Removing that source alone leaves the copy
match available. Neither simulation changes a record.

## Limits

These ten questions refer to the pinned base class under ordinary
single-threaded use, successful allocations and in-range arithmetic.
The other eight questions in this subject remain unresolved. There
is no general complexity, concurrency, garbage collection or memory
guarantee here. A different shrink threshold or a different edition
requires its own assessment.

The author repository and Princeton distribution have common provenance.
The targeted corrections search can miss unnamed changes. Recheck on a
new revision, erratum, lost access, counterexample or change in rights,
applicability or review policy. Two separate GPT-6 executions can share
interpretation errors. A bounded reproduction cannot prove general
correctness. No listing is bundled. No release selection follows.
