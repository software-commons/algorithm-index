# AI-1 discovery review

Fresh GPT-6 Codex execution 01a2c76d-982d-7af1-bb18-716ec017c138
(/root/omissions) examined the plan at 68a7fb5611e29b47b11ebb53840e5aebaf899a73
on 2026-12-30 from 14:49:57 to 14:50:48 UTC. The reviewer considered
textbooks, draft specifications, author research and proceedings.
These are discovery leads. No claim rests on the search results.

- P1 [Array queues](https://opendatastructures.org/ods-java/2_3_ArrayQueue_Array_Based_.html)
  prompted separating overwrite, rejection and growth, testing wraparound,
  zero capacity, shrink policy, allocation failure, cached tails and predecessor access.
- P2 [Binary search clauses](https://eel.is/c++draft/alg.binary.search)
  prompted testing a partition for target 2 in [1,3,2], checking equivalence
  after locating a boundary, and distinguishing strict predecessor from floor.
- P3 [Linear probing](https://arxiv.org/abs/2107.01250) prompted distinct
  hit and miss, tombstone reuse, upsert, cleanup, exhaustion and expectation questions.
- P4 [Priority search trees](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ITP.2019.23)
  prompted distinguishing identity, priority, payload, stale position,
  tie handling, construction and inverse representation. The reviewer could
  not fetch the Princeton indexed listing. Both pilot captures separately
  resolved that access gap for the single listing.
- P5 [Comparison sorting](https://opendatastructures.org/ods-java/11_1_Comparison_Based_Sorti.html)
  prompted crossing pivot and partition policies and recording all-equal
  termination, recursion, output direction and preservation of payloads.
- P6 [Graph traversal](https://opendatastructures.org/ods-python/12_3_Graph_Traversal.html)
  prompted enqueue versus removal, recursive versus explicit frames,
  initialization, simultaneous starts and repeated roots.

Princeton quicksort and BreadthFirstDirectedPaths pages failed during
discovery. Retain as pending source leads for P5 and P6. Exclusions in the
candidate registry preserve distinct strategies without transferring claims.
Question dimensions apply as research checks. Where a dimension does not
apply, record why before closing it. An unresolved cell carries no support.

## Reconcile the frozen population

Run `py -B tools/inventory.py` (or `python -B tools/inventory.py`) from
the repository root. The read-only report hashes each parsed candidate
using sorted, two-space-indented ASCII JSON and a final LF. Compare the
result as JSON with registry/coverage/current.json. Preserve snapshots/ai-1.json
and the original Git revision for historical contents. A change in scope
needs a reason, an updated current assessment and a reviewed successor.
Run `python -B -m unittest discover -s tests -v` to check the baseline,
current projection and exact subject and operation matches.

The 57 included strategies define 162 operation questions. Each question
is crossed with its research dimensions, for 1,414 screening checks.
Two inverse-update checks have reviewed descriptive bindings. The other
1,412 require assessment, including explicit inapplicability decisions.
The six excluded leads remain inspectable and do not contribute to depth.
This counts investigation obligations. It makes no completeness or
qualification claim. Candidate IDs are opaque and reserved through promotion.

### Correction during inventory review

At 0fa10df an in-memory substitution of pq-increase--1 for the
priority-only question falsely raised the verified count to three. The
operation and subject matched but the dimension was unchecked. Every
multi-question operation was exposed. A reviewed mapping in research/mappings/
now binds the exact claim digest and dimension with rationale. The regression
in tests/test_inventory.py rejects that substitution. No frozen count changed.
Review each mapping alongside its source claim before accepting a new binding.
