# Algorithm Index adoption proposal

[Organization discussion](https://github.com/software-commons/.github/issues/17)
and [charter](https://github.com/software-commons/algorithm-index/pull/1)
establish the planned scope. This is the first adoption. No identifiers migrate.

A library author needs to decide whether a priority update can preserve order.
A search consumer needs to inspect a guarantee independently of a language.
A procedure can change while a software design stays fixed. A proof correction
can affect several implementations without changing a single interface.
Keep separately revisable claims about abstract problems, contracts, structures,
representations, procedures and variants here. Exclude product support, timings,
hardware and preferences. No peer edition is required.

## Authority and review

Use governing definitions for normative contracts and original analyses and
applicable corrections for documented invariants, properties, relations and bounds.
Resolve identities against precise variant definitions. Treat a survey as a lead.
Record disagreements and withhold conclusions with unresolved premises.
An assertion about one operation cannot establish a sequence guarantee.
An unspecified tie policy leaves duplicate selection unresolved.
Every predicate requires targeted independent review. Keep the source locator,
conditions, counterevidence, rights and reviewed derivation with each claim.
Never treat a finite trace as a general proof.

Allocate opaque random 32-character lowercase hexadecimal IDs once. Use the
first two characters as the shard in registry/entities/<shard>/<id>.json.
Keep prior names, splits, mergers and retired IDs. Store leads under
registry/candidates/, current accounting under registry/coverage/current.json
and immutable coverage snapshots beside it. Store revision records in
sces/records/, permitted bytes in sces/artifacts/ and schemas in schemas/domain/.
Derive incoming links from their owners. No source redistribution is approved.

## Compatibility and gates

SCIRS 2.0 at the AGENTS.md standard pin inherits SCIRS 1.0 and its SCES 1.0
baseline. The protected sces-v1.0 tag resolves to the policy pin. The later
patch has no adopted exception here. Use the validator at the policy pin.
The standard workflow for software-commons/1.0 selects Commons Engine 1.1.1
at a86b40ced8a6c064b47033a14bcfcbd16f16a35f. Preserve that reader for replay.
Changes to pins, gate definitions, source filters, adoption and release paths
require authenticated review of the exact diff and observed Actions provider.

Run `python -B -m unittest discover -s tests -v` and
`python -I -B PATH_TO_PINNED_POLICY/tools/sces/validate.py --repo . --base BASE_SHA`
with the pinned policy dependencies. Bootstrap permits no selection or product.
Before qualifying any candidate, freeze the research inputs in an earlier commit,
add the pinned knowledge caller with the exact report digest, require its observed
check and replace the bootstrap exclusion with verification of the active product.
Retain earlier readers and selections for historical replay. No qualification,
license, live trust decision or release follows from adoption.

### AI-1 category decision

The SCES validator restricts documented claims to official documentation.
Use reported for a primary study's stated result, descriptive for a directly
inspected description within the source's authority and derived for a named
inference over qualified premises. A textbook survey alone cannot establish a
formal guarantee. Keep normative for governing definitions. Each predicate
may involve these distinctions, including identity and relation mappings.
Preserve the original pin, review requirement and dimensions. There are no
existing claims to migrate. See [the research plan](research/brief.md).

## Validate reviewed research before selection

Use the same policy checkout and Python environment as the SCES validator.
Run `python -B -m tools.check_research PATH_TO_PINNED_POLICY` and
`python -B -m tools.test_research PATH_TO_PINNED_POLICY` from the index root.
The first verifies the exact validator bytes before loading it, then checks
the policy bundle, registry, candidate and coverage schemas and eligibility
of each bound claim with the current clock. The second works on disposable
copies to check rejection of self-review, expiration and changed tooling.
No command grants approval. Run the original SCES validation independently
against the trusted base as well.
