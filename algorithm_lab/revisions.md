# A9. Replay a changed premise

## Operation brief

Question. Which selected questions must a reader revisit after a change to a
precise prerequisite? Compare decisions in a frozen input graph at a supplied
instant. The graph can come from the current AI-1 inventory or a bounded
example. Preserve the old snapshot for historical replay. The simulation
has no authority to edit any record, accept a successor or issue a decision.

Keep exact record identities, body digests, dependencies, deadlines, and
review inputs. A graph entry identifies the revision the reader used.
A later revision has a distinct identity even if its statement is unchanged.
An incident on an old revision is a reason to withhold an affected answer.
It cannot resolve an old question by substituting a new record.
Conservatively include contextual and contrary inputs among the triggers
for reinspection. Do not count them as supporting evidence.

## Expected results fixed before implementation

* For the original input, the 26 bound dimensions depend on six distinct
  support sources. An incident on key-count revision 1 must reach all six
  associated claims and leave the other twenty unchanged. A change to just
  one claim must leave the other 25 intact. An unchanged replay of the
  historical question must reproduce the old digest.
* In a synthetic diamond, a source feeds two premises, both of which feed
  one conclusion. The incident reaches that conclusion once. Include both
  paths. A different source with the same local name under another revision
  remains separate. Changing that other revision must leave the diamond
  unchanged. Carry multiple incident reasons without suppressing either.
* At a declared SCES due second the record is still in its review interval.
  One second later withhold all dependent answers. Date passage alone
  cannot prove current eligibility. An incident takes effect at its recorded
  instant. Keep later incidents out of earlier historical observations.
* Reject a cycle, a missing input, a duplicate identity, conflicting pins,
  an unrecognized change, a stale snapshot, a tampered replay, or a
  non-increasing successor revision. Reordering nodes and edges in JSON
  does not change a well-formed graph's meaning.

## Later research snapshots

The original checks above describe the first inventory. Eight traversal
questions and ten circular queue questions bring the later snapshot to
44 questions on 12 supporting source revisions. A key-count incident
now leaves 38 answers untouched. A single affected key-count claim
leaves 43. The circular queue listing affects ten questions. Withdrawing both queue listings also affects the
two traversal frontiers, leaving 32 answers unchanged. Run the revision
tests at the commit corresponding to the snapshot under examination.

## Separate chaining snapshot

Nineteen dictionary questions bring the total to 63 on 15 supporting
source revisions. Withdrawing the table listing, the list listing or
both withholds those same 19 answers. The two queue revisions refer to
the same listing bytes in different roles. Revision 1 affects the two
traversal frontiers and revision 2 affects three rebuild answers. If
the listing itself is lost, assess both roles. Their combined removal
leaves 58 answers unchanged. A withdrawal for one use need not apply
to the other. The circular queue uses a separate listing.

## Indexed list snapshot

Ten questions about reading, inserting and removing by position bring
the total to 73 on 16 supporting source revisions. Withdrawing
`p1-dll--1` leaves the earlier 63 questions intact. Withdrawing the
circular queue source as well leaves 53. The two lists have independent
source records. These counts apply to the snapshot with both sets of
questions. Reopen earlier commits for earlier answers.

## Scope

Replay operates on a graph of revisions, separate from runtime algorithm
traces. It cannot infer that two differently identified claims are equivalent.
A clean impact analysis means only that this input shows no incident or
elapsed deadline in the reviewed paths. Qualification, rights, corrections
after the observation, independent proof and deployment all require separate
checks. Never apply an unchanged historical record to a new use without them.
