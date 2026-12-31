# Offline research kit

This development build contains reviewed claims and the corresponding
research materials. It has no active release selection, certification
or live trust. Its results are unqualified. Use it for inspection only.
Keep the Algorithm Index [code terms](LICENSE), [data terms](LICENSE-DATA)
and [credit and exclusions](NOTICE) with this kit. They apply to authorized
original contributions. The bundled Commons Engine 1.1.1 has separate files
in `commons_engine/LICENSE` and `commons_engine/NOTICE`. Retain both sets.
No permission to redistribute external sources or publish this kit follows.

Extract the kit in a new directory. Use Python 3.11 or later in that
directory. No package installation or network connection is needed.
Check the external archive digest against the supplied digest and run
the following from the extracted directory.

```sh
python -B -c "import hashlib,pathlib,sys; p=pathlib.Path; sys.exit(any(hashlib.sha256(p(n).read_bytes()).hexdigest()!=h for h,n in (line.split('  ',1) for line in p('SHA256SUMS').read_text().splitlines())))"
python -B -m algorithm_index --help
python -B -m algorithm_index research.zip
python -B -m algorithm_index research.zip '{"operation":"lookup","inputs":{"id":"lb-forward-advances"}}'
python -B -m algorithm_index research.zip '{"operation":"search","inputs":{"query":"lower bound"}}'
python -B -m algorithm_index research.zip '{"operation":"guarantees","inputs":{"operation":"search","resource":"comparisons","model":"random-access","regime":"single-search","quantifier":"worst-case"}}'
```

Use Python 3.11+ as `python` or the Windows `py` launcher. The examples
use POSIX or PowerShell 7 quoting. For exact replay, pass a single request
object on standard input with `python -B -m algorithm_index research.zip -`.
The optional `--digest` pins the canonical knowledge document digest
from discovery, distinct from the ZIP digest. Neither checksum grants trust.

## Reading results

The first lookup exposes a forward movement upper bound O(n). The last
query finds the logarithmic comparison bound for random access. Each
match includes the controlling conditions, limitations, exact claim revision
and source dependencies. Inspect the partition requirement before applying
the bound. A partition boundary by itself does not establish membership.
A scope mismatch excludes a record from the filter. It does not refute
a bound. An empty match list leaves the requested guarantee open.

Lookup accepts one claim ID or unique alias. A variant label may name
several claims. Search returns their revision IDs. Filter matches an
operation and research dimension. Compare reports equality of fields
and refuses incompatible resource models. Premises follows direct
claim links. It can be empty for primary-source claims. Discovery lists
the exact argument types. Invalid requests exit 1, usage errors 2 and
unsupported operations 3. Diagnostics use stderr.

The adapter refuses to attach claim details when lookup evidence is
withdrawn, refuted, unknown, conflicting, insufficient or inapplicable.
This applies to direct lookup, comparison and filter matches, including
matches whose conditions are unavailable. Empty optional fields alone
can leave the engine status unresolved while a supported claim remains
inspectable. Inspect the evidence trace to distinguish these cases.

Open research.zip separately for the data-only interface. knowledge.json
flattens scalar values to text and uses null for unfilled fields.
sces/records retains typed values, proof scope, review revisions and
dispositions. See research/mappings for question bindings and
registry/candidates for the original research population. Unresolved
questions and excluded leads remain outside the searchable claims.
The source digest covers the projected records and attachment inventory.
The package never imports code from these files.
