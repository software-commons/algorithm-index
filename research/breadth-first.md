# P6 · Do repeated roots enter the queue twice?

Two starting sequences, `[2, 2, 0]` and `[2, 0]`, can lead to the same
distance labels with different work. The distinction depends on when the
traversal marks a root and whether it checks the mark on the next occurrence.

## Which revision?

This study describes only the multi-source constructors of the
[authors' implementation](https://github.com/kevin-wayne/algs4/blob/ad3d5c4ddde295e7a9ad5550b76fb5dceced264a/README.md#L3-L10)
at `ad3d5c4ddde295e7a9ad5550b76fb5dceced264a`. The [directed](https://github.com/kevin-wayne/algs4/blob/ad3d5c4ddde295e7a9ad5550b76fb5dceced264a/src/main/java/edu/princeton/cs/algs4/BreadthFirstDirectedPaths.java#L86-L142)
and [undirected](https://github.com/kevin-wayne/algs4/blob/ad3d5c4ddde295e7a9ad5550b76fb5dceced264a/src/main/java/edu/princeton/cs/algs4/BreadthFirstPaths.java#L101-L158)
listings both skip an already marked source while seeding the queue.

## Two challenges outside the reviewed answers

If you inspect the parent commit, count the enqueue calls for a repeatable
collection containing the three entries above. Does a repeated root pass
through the [directed loop](https://github.com/kevin-wayne/algs4/blob/9ab99668a462c1943ced900f7eb11622cabb2685/src/main/java/edu/princeton/cs/algs4/BreadthFirstDirectedPaths.java#L112-L129)
or the [undirected loop](https://github.com/kevin-wayne/algs4/blob/9ab99668a462c1943ced900f7eb11622cabb2685/src/main/java/edu/princeton/cs/algs4/BreadthFirstPaths.java#L131-L148)
twice? Check validation as well as seeding before considering a one-shot
iterator. Keep that edition separate from the eight answers below.

With the pinned constructors, what happens if the iterable has no
entries? All eight claims require a nonempty iterable of valid roots.
An empty input is a separate question even when a local model accepts it.

## What to inspect

Use the [offline guide](../OFFLINE.md) for development kit setup.
Look up each identifier with the `lookup` operation. The claims have
revision 1. Read the conditions, limitations, evidence and scope together.

| Question | Directed | Undirected |
| --- | --- | --- |
| What happens to repeated starts? | `p6-ms-d-starts` | `p6-ms-u-starts` |
| Which distances are set before expansion? | `p6-ms-d-initialization` | `p6-ms-u-initialization` |
| When is the neighbor marked? | `p6-ms-d-frontier` | `p6-ms-u-frontier` |
| Which adjacency list is read? | `p6-ms-d-direction` | `p6-ms-u-direction` |

The initialization claims concern the maximum integer sentinel and root
distance zero. The frontier claims separate marking a discovered neighbor
from selecting the next item in a [FIFO queue](https://github.com/kevin-wayne/algs4/blob/ad3d5c4ddde295e7a9ad5550b76fb5dceced264a/src/main/java/edu/princeton/cs/algs4/Queue.java#L96-L118).
For direction, compare [one outgoing entry and an incoming degree update](https://github.com/kevin-wayne/algs4/blob/ad3d5c4ddde295e7a9ad5550b76fb5dceced264a/src/main/java/edu/princeton/cs/algs4/Digraph.java#L196-L214)
with [two endpoint insertions](https://github.com/kevin-wayne/algs4/blob/ad3d5c4ddde295e7a9ad5550b76fb5dceced264a/src/main/java/edu/princeton/cs/algs4/Graph.java#L194-L213).
The degree update is an integer operation. No overflow guarantee follows.

## Compare the local trace carefully

Run `python -B -m unittest discover -s tests -p test_roots.py -v` in
the pinned checkout environment. The reference model uses ascending
neighbor order, a single arc per self-loop and a separate all-vertices
mode. An undirected self-loop has two entries in the cited implementation.
The trace accepts an empty start list. Marking on removal in the local
model also allows repeated scheduling of neighbors. Treat both as trace
choices. Switching the marking option alone cannot isolate the effect
of duplicate starts.

The [original frame](brief.md) and cutoff remain fixed. The new inspection
on 31 December 2026 revisited the [unavailable lead](omissions.md).
The Princeton reader pages remained inaccessible. The source records use
the authors' versioned GitHub files instead. They share one origin.
Keep published source code outside this repository. All conclusions concern
a single input convention and version. The examples supply no general proof,
complexity comparison, preference, active selection or release decision.
