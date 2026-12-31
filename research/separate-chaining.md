# Does a replacement grow the table?

Suppose a dictionary stores forty entries in four chains. Replace a
value for an existing key and the chain count stays at four. Insert a
new key instead and the dictionary rebuilds at eight chains before
adding the forty-first pair. Which decision mattered?

## Follow the membership test

Start from the default constructor in the [pinned Java listing](https://github.com/kevin-wayne/algs4/blob/ad3d5c4ddde295e7a9ad5550b76fb5dceced264a/src/main/java/edu/princeton/cs/algs4/SeparateChainingHashST.java#L50-L202).
Use distinct keys for insertions and non-null values except for the last
step. Follow these operations in order.

| Operation | Pairs after | Chains after | Reason |
| --- | ---: | ---: | --- |
| Insert forty pairs | 40 | 4 | The last test used the old count of 39. |
| Replace one value | 40 | 4 | An equal key skips the growth test. |
| Add one new key | 41 | 8 | The absent key reaches the test at 40. |
| Delete a missing key | 41 | 8 | The miss returns before removal. |
| Remove 24 live keys | 17 | 8 | Each remaining count exceeds twice the chain count. |
| Write null for a live key | 16 | 4 | Deletion leaves exactly twice the old chain count. |

A [chain](https://github.com/kevin-wayne/algs4/blob/ad3d5c4ddde295e7a9ad5550b76fb5dceced264a/src/main/java/edu/princeton/cs/algs4/SequentialSearchST.java#L114-L202)
stores a new key at its head. Replacing a value does not add a node.
A null write takes the deletion path. A missing key can therefore return
null without being confused with a stored null value. A null key is
outside the table above.

During growth the table transfers the old pairs first, then computes
the incoming destination again. During shrinkage it transfers the
survivors. Each old list supplies keys through a [queue](https://github.com/kevin-wayne/algs4/blob/ad3d5c4ddde295e7a9ad5550b76fb5dceced264a/src/main/java/edu/princeton/cs/algs4/Queue.java#L96-L162).
Do not infer a global iteration order from an insertion at the head.

## Try a different edition

The [earlier implementation](https://github.com/kevin-wayne/algs4/blob/6157ca02644bdc24892ffbac1cf449d5169e71de/src/main/java/edu/princeton/cs/algs4/SeparateChainingHashST.java#L159-L182)
checks growth even for a replacement. The [printed correction for page 474](https://algs4.cs.princeton.edu/errata/errata-printing5.php)
gives a threshold of eight times the chain count. Applying that threshold
before insertion at four chains would grow on pair 33. Mixing these
rules would give different answers to the same exercise.

## Recheck the two uses of the queue

Use the [offline kit](../OFFLINE.md) for this revision. Confirm its
discovery digest before replaying these commands.

```sh
python -B -m algorithm_index research.zip '{"operation":"lookup","inputs":{"id":"p3-chain-upsert-resize"}}'
python -B -m algorithm_index research.zip '{"operation":"filter","inputs":{"operation":"rebuild","dimension":"map"}}' --digest 3cd5eebfec33fc056a11be6540b9cf3a15b979ceff22969007fb49e94a72a108 --without-source p6-queue--1
python -B -m algorithm_index research.zip '{"operation":"filter","inputs":{"operation":"rebuild","dimension":"map"}}' --digest 3cd5eebfec33fc056a11be6540b9cf3a15b979ceff22969007fb49e94a72a108 --without-source p6-queue--2
```

The first command retrieves the replacement rule. In the second, losing
the traversal citation leaves the dictionary mapping answer available.
In the third, losing the rebuild citation withholds three answers about
mappings, counts and collisions. The order of replacing the table fields
is still documented. Both revisions refer to the same listing bytes.
Assess both if the listing itself becomes unavailable. Removing either
the table or list citation withholds all 19 dictionary answers.

## Limits

These 19 answers cover one map variant. The other 41 questions on this
subject remain unresolved. Assume sequential use of the unmodified
classes, valid states reached from the default constructor, stable and
consistent equality and hash codes, no external mutation or reentrancy,
in-range arithmetic, and sufficient stack and storage. No general cost,
distribution, capacity, concurrency or failure guarantee follows.

Two GPT-6 executions inspected sources with common provenance. The
independent logical model checked 54,240 short histories, 184 directed
steps and eight altered cases. These checks cannot establish a general
proof or replace the Java listing. A targeted corrections search may
miss unnamed revisions. Recheck on changes to the listing, corrections,
access, rights, counterexamples or governing scope. No listing is
bundled and no scientific release is selected.
