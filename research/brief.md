# AI-1 • First edition research plan

Task AI-1 informs priority update and search decisions during library design.
The intended internal dataset is software-commons/algorithm-index 1.0.0,
domain schema 1.0.0 and rules 1.0.0. SCES-1.0 applies at
ab26f278422772f2d9e5d4dd016407d14372a710 with bundle
14da3f31f697ab828d4a4560f060dbe511861020db54bea7bc531e20ea0855ce.
SCIRS 2.0 and software-commons/1.0 apply at
6f4a00c43d0fa31469294469ce9df0bf785f534f with Commons Engine 1.1.1
at a86b40ced8a6c064b47033a14bcfcbd16f16a35f.

## Population and questions

Discovery cutoff is 2026-12-30 UTC inclusive. Separate publication and
access dates. Preserve later corrections as new decisions.
The original denominator is six families and nine challenges. Freeze
individual leads, dispositions and question counts after the pilot and
independent omission review. Keep additions separate from original counts.

| Family | Candidate strategies | Operations and contrasts |
| --- | --- | --- |
| P1 | Fixed array, doubling array, singly and doubly linked sequences, linked stack and FIFO, bounded ring | Index, traverse, insert and remove at each end and internally, allocate, resize, full and empty policy, spare capacity |
| P2 | Linear first, binary any, binary lower bound on random access and forward sequences, ordinary BST and AVL | Equivalence, first versus arbitrary match, predecessor, lookup, insert, delete, height, iterator movement |
| P3 | Separate chains, linear probing with tombstones and uniform probing, fixed and rebuilding tables, set and map | Insert, delete, lookup, collisions, load including tombstones, expectation space, rebuild policy |
| P4 | Unsorted array, implicit binary min-heap, indexed binary min-heap | Build, peek, insert, extract, increase and decrease, identity lookup, duplicates, ties, inverse map updates |
| P5 | Adjacent insertion, merging with left and right tie preference, in-place heapsort, fixed and randomized pivot partition, stable counting and count reconstruction | Ordering, permutation, stability, recursion, workspace, random choices, key universe and lower-bound scope |
| P6 | Directed and undirected lists and matrices, queue BFS and recursive DFS | Start set, reachable and all components, cycles, isolated vertices, visited state, representation and storage |

Pilot P4 first. Which variants preserve the contract, and how does the
caller locate the intended entry? Does the proof cover locating and repairing?
A missing premise cannot prove a worse guarantee.

Each question records problem, operation, variant, representation,
input/output contract, invariant, termination, failure, assumptions and exceptions.
Use identity, relation, operation-contract, invariant, property and resource-bound
with the exact dimensions in sces/adoption.json. For bounds record relation,
expression, variables, model, regime, randomness, quantifier, resource and proof
scope. Separate setup, output, storage, workspace, per-call and sequence costs.
Exclude products, APIs, timing predictions and universal rankings. Log related
strategies discovered within scope for explicit disposition.

## Discovery, capture and review

Search curated dictionaries and textbooks for vocabulary and references.
Independently search author archives, scholarly indexes, formal analyses,
publisher corrections and subsequent citations by variant and operation.
Check original papers against definitions and corrected proofs. Search for
exceptions, alternative tie policies and incompatible cost models. Reconcile
duplicate leads by origin, track inaccessible sources and keep disputed leads.
Use reported claims for results of primary studies, documented claims for
official documentation, descriptive claims for exact formal descriptions
and normative claims only for governing definitions. No peer imports. Derivations require qualified premises.

Record actual inspection events with execution, model, UTC interval, exact
revision, issuer, locator, digest, authority, lineage, rights and exceptions.
Use controlled reinspection for restricted bytes. Keep safe receipt excerpts
in sces/artifacts/ and immutable source, claim, review and disposition revisions
in sces/records/. A separate Codex execution must reopen evidence before
reading the rationale, assess all six findings and recompute consequential
inferences. All predicates require targeted review. Disclose same-model use.
Check annually for corrections to stable analyses and earlier on changed evidence,
revocation, scope, identity, proofs or reader. Withhold unresolved claims.

## Challenges and independent oracles

1. Change both priority directions with a handle, position map, key and
   duplicates. Check identity, heap order, ties and inverse positions after each step.
2. Ask for first equal on sorted random access, forward only, unsorted and
   unknown inputs. Count comparisons and advances independently.
3. Compare one append with a sequence at zero, full and just past capacity.
   Change growth policy and check the exact proof scope.
4. Request worst case under expected evidence. Vary load, distribution and
   tree height independently. Distinguish refutation from missing support.
5. Track duplicate tags, memory, empty, singleton and reversed input under
   one tie-rule change.
6. Change key range at fixed length and compare the computational models.
   Check lower, upper and tight relations independently.
7. Compare sparse and dense traversals across representations, reachability,
   directed edges, cycles and isolated vertices.
8. Separate setup and multiple searches. Change mutation and ordering needs.
9. Revise a premise, trace the affected closure, replay the old edition and
   reject stale qualification without disturbing independent answers.

Freeze operation briefs and independent expectations before execution.
Enumerate bounded reference traces, count primitives and preserve failures.
Require discovery, lookup, search, traversal, filtering, inspection, guarantee
and comparison with explicit missing inputs and qualified replay. Export frozen
data, knowledge cases, trace ledger, checksums and an offline kit. Verify two
clean builds, an unseen installed example and independent review before acceptance.
