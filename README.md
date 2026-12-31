# Algorithm Index

Inspect abstract operations, their assumptions and the evidence for each
guarantee. The [offline research kit](OFFLINE.md) is under development.
There is no active selection, qualified release or live trust.

## Is the last gap a valid index?

For a list of length five, try position five. In the studied revision,
insertion appends there. A read or an indexed removal at the same
position fails. Try position two with equal elements on different
nodes to see why the chosen node matters.

[Follow the three branches](research/linked-sequence.md) in the
original research proposal. The
[separate review](sces/artifacts/p1-dll/independent-first.json) and
[ten question bindings](registry/candidates/a1/a1b5d022034864c4d46d5692ed3af92b.json)
cover the OpenJDK jdk-21+35 base implementation under the specified
conditions. The predecessor question concerns cursor direction and
link updates. At an endpoint the cursor can take zero steps.
Construction counts refer to source instructions. The other 62
questions for this subject remain unresolved.

## What does a search cost?

A [lower-bound search](research/lower-bound.md) can have logarithmic
comparison cost while taking linear forward steps. Ask for the resource,
access model and input regime separately. The partition boundary alone
cannot confirm first equality. Use the exact claim ID to inspect the
conditions and follow its source locator.

The [priority pilot](research/priority-pilot.md) tests strict updates by
integer identity and the ambiguity of a priority shared by two entries.
The [array study](research/arrays.md) separates a single growth step from
a prefix of appends. The [sorting study](research/sorting.md) tracks equal
origins and distinguishes counter cells from other storage.

## Does replacing a value grow the table?

At forty entries in four chains, [replace a value or insert a new key](research/separate-chaining.md).
The two writes take different branches in this edition. Trace the
threshold on the way back down and see which answers need the queue
during a rebuild.

## What survives when a circular queue shrinks?

Walk through a [wrapped queue](research/circular-queue.md) with two
remaining entries on opposite ends of the old array. Compare a successful
read of a null item with an empty read. Simulate losing the source to see
why the two traversal frontiers below still have support.

## Do repeated starts enter the queue twice?

The [breadth-first study](research/breadth-first.md) compares directed
and undirected adjacency lists at an exact author revision. Inspect root
selection, initial distances, neighbor scheduling and edge direction.
Recheck those conditions before comparing traces or other editions.

The two frontier answers share a queue source. [Try a withdrawal](OFFLINE.md#simulate-a-source-withdrawal)
to see which answers depend on it and which remain available. Each
simulation leaves the original research archive intact.

## Can the same visit order hide a different tree?

The [local DFS experiment](research/dfs-frames.md) compares saving a
neighbor iterator with scheduling every available neighbor at once.
Follow a three-edge example or replay the bounded comparison offline.
This provisional exercise supplies no reviewed registry answers.

## Build a development kit

Use separate clean exports of [the pinned policy](https://github.com/software-commons/.github/tree/ab26f278422772f2d9e5d4dd016407d14372a710)
and [Commons Engine 1.1.1](https://github.com/software-commons/commons-engine/tree/a86b40ced8a6c064b47033a14bcfcbd16f16a35f).
In an isolated Python 3.12 environment install the pinned
`tools/sces/requirements.txt` from the policy export. Set PYTHONPATH to
the root of the reader export. The reader has no third-party runtime
dependencies. The commands below assume the policy export is ../policy.

```sh
python -B -m unittest discover -s tests
python -B -m tools.check_research ../policy
python -B -m tools.test_research ../policy
python -B -m tools.test_offline
python -B -m tools.kit ../policy ../research-kit.zip
python -B -m tools.replay ../research-kit.zip
```

Both the research kit and the [trace workbench](TRACE_LAB.md) include
the project licenses and notice. The research kit also includes the
unmodified reader with its own license and notice. The checkout replay
uses the same pinned development environment as the builder. It rebuilds
the inner research archive and checks the kit against local inputs.
Use each historical kit with its original checkout. Only use trusted code.
Keep restricted source bytes outside the kit. Source records state terms
and controlled reinspection routes. The data ZIP carries exact evidence
and excludes executable reader files.

## Maintenance and scope

Follow [adoption and authority](ADOPTION.md), the [research plan](research/brief.md)
and [inventory reconciliation](research/omissions.md). See
[the current coverage counts](registry/coverage/current.json) and
[the frozen baseline](registry/coverage/snapshots/ai-1.json).
Only reviewed question bindings appear as searchable research claims.
The research projection lacks full variant coverage, automatic premise
resolution, qualification and release history. Raw field comparisons
do not rank algorithms or predict timings. Language bindings, product
support and hardware performance are outside this index.

[Software Commons knowledge architecture](https://github.com/software-commons/.github/blob/main/docs/KNOWLEDGE_ARCHITECTURE.md)

## License and attribution

For authorized original contributions, [Apache-2.0](LICENSE) covers code and tests. [CC BY 4.0](LICENSE-DATA) covers data and documentation. Credit Software Commons Algorithm Index contributors and retain individual credits. See [NOTICE](NOTICE) for attribution, exclusions and upstream terms. Existing grants and specific notices remain in effect.
