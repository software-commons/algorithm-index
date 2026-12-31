# Run a bounded Algorithm Index experiment

Use the workbench to inspect an execution or trace the consequences of
a changed premise. The procedures are small reference models. No experiment
changes the scientific registry, supplies a missing proof, predicts performance
or creates a release.

## From an extracted review kit

Use Python 3.12 or later. No dependencies, registry or internet access are
needed. Keep the archive from a trusted source. Its checksums detect local
changes but do not authenticate its publisher.

Keep [LICENSE](LICENSE), [LICENSE-DATA](LICENSE-DATA) and [NOTICE](NOTICE)
with the executable and examples. They describe the terms and credit for
authorized original material. External sources retain their own terms.
This internal kit still requires separate distribution review.

```sh
python -I -S traces.pyz operations
python -I -S traces.pyz run requests/01-duplicate.json
python -I -S traces.pyz run requests/02-forward.json
python -I -S traces.pyz run requests/09-revision.json
```

Each request has an operation name and an inputs object. Copy one to a new
file, change an assumption and run it again. Inspect the status, paths,
counts and missing inputs. The receipt includes the request, a hash of the
implementation and a result. Its root field `qualified` is always false.

To save a new canonical receipt, run the first command below and retain the
printed SHA-256 separately. Replace DIGEST in the second command with that
value. An existing file will not be overwritten.

```sh
python -I -S traces.pyz run requests/03-full.json --save run.json
python -I -S traces.pyz replay run.json --sha256 DIGEST
```

The archive's `ledger.json` maps each request to its receipt and both file
digests. Each receipt is a canonical JSON object ending in LF. Replaying with a
different implementation, an altered byte or a different expected digest must
fail. Keep the original archive for historical replay. Input files are limited
to 2 MiB and receipts to 16 MiB.

## Compare the cases

| Challenge | Change to try | What to inspect |
| --- | --- | --- |
| [A1](algorithm_lab/linear.md) | Address a duplicate priority by key, handle or origin | Which identity moved, whether its handle is current and how the inverse map changes |
| [A2](algorithm_lab/linear.md) | Change the access model or order premise | Comparisons, advances and why a witness might fail to establish first equality |
| [A3](algorithm_lab/linear.md) | Change initial capacity or growth policy | Copies per call, cumulative work and peak simultaneous slots |
| [A4](algorithm_lab/bounds.md) | Vary occupancy, home distribution and tree shape | A counterexample, unmet evidence requirement or satisfied finite threshold |
| [A5](algorithm_lab/bounds.md) | Reverse tie preference | Origin order and temporary storage |
| [A6](algorithm_lab/bounds.md) | Change key range or combine two directional premises | Counter cells, writes and scope of the requested relation |
| [A7](algorithm_lab/graph.md) | Switch representation and start set | Visitation, unreachable vertices, queue or stack and row costs |
| [A8](algorithm_lab/graph.md) | Remove an edit or add ordered queries | Setup, invalidation, rebuilds and query work separately |
| [A9](algorithm_lab/revisions.md) | Simulate withdrawal or a new source revision | Affected questions, unaffected answers and historical bytes |

### Historical impact

Use `inventory` to inspect the pinned graph. Each node has an exact identity,
a digest of its bound record and associated inputs, a due instant and direct
edges labeled by their role. The graph omits source texts. A question key
combines subject, operation and dimension. For a different graph, set `pin`
to the SHA-256 of its canonical JSON from `algorithm_lab.encode`.
Keep a separate record of which graph was authorized for each use.

The incidents on key-count are hypothetical. The historical request immediately
precedes the incident. The others take effect at its inclusive instant. The tool
cannot evaluate whether a replacement is eligible or assert that any actual
withdrawal occurred. The `sha256` on a revision incident identifies the new node.

## From the repository

Use `python -B -m algorithm_lab` in place of `python -I -S traces.pyz`.
For the Python API use `trace(request)` and `replay(raw_receipt, expected_sha256)`
from `algorithm_lab.ledger`. Malformed input raises ValueError. A well-formed
request can still be blocked, ambiguous, disputed or unresolved. Compare only
like resources and read the preconditions of each model.

Use the pinned SCES requirements with the policy checkout
`ab26f278422772f2d9e5d4dd016407d14372a710` in ../policy. The builder checks the
inventory and policy first. It writes a new ZIP. Use a clean, trusted, stationary
checkout. Keep private requests outside it.

```sh
python -B -m unittest discover -s tests -v
python -B -m tools.trace_kit ../policy ../traces.zip
```

The executable contains only the models, their example guides and a read-only
projection of dependencies. It does not load code from request files. Run the
repository evidence checks separately for the intended edition. Approval, rights
and review remain outside this tool.
