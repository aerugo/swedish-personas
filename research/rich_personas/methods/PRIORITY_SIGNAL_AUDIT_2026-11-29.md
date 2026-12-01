# Which priority signals reach the writer?

The [exact input audit](../../../artifacts/rich/priority_signal_audit_v1/audit.json)
reconstructs all twelve writer inputs in the completed recovery cohort from
their saved facts, life records and selection plans, including the one canonical
input. No new inference is used. This is a data-flow finding, not a measured
cause of literary quality.

There are **290 life notes, 227 selected notes and ten selected histories**.
The main `prioriterade_uppgifter` list contains only factual anchors: 2–32 rows
per person, with zero detail references. Selected notes are still present,
marked `prioriterad:true` and sorted before unselected notes. Their priority is
therefore represented, but differently from the facts. The history selection
has no effect at all on this writer input: flip just `life:history.selected`,
keep the selected-list bookkeeping consistent, and the payload stays exact.
History remains available as fixed life material regardless of the flag.

| Person | Notes | Selected notes | Selected history | Factual priority rows |
| --- | ---: | ---: | --- | ---: |
| Maria Wallin | 25 | 19 | No | 30 |
| Andreas Strand | 25 | 19 | No | 26 |
| Gun Nilsson | 20 | 14 | Yes | 20 |
| Olivia Söderlund | 30 | 22 | Yes | 21 |
| Arvid Lindén | 25 | 23 | Yes | 28 |
| Maria Nilsson | 20 | 16 | Yes | 17 |
| Per Eriksson | 20 | 13 | Yes | 22 |
| Christer Nilsson | 30 | 27 | Yes | 27 |
| Adam Halling | 25 | 24 | Yes | 20 |
| Lucas Eriksson | 20 | 15 | Yes | 2 |
| Gunilla Swidan | 30 | 21 | Yes | 32 |
| Katarina Olsson | 20 | 14 | Yes | 24 |

Explicit dependencies occur in four of Lucas's notes and two of Katarina's;
the other ten people have none. Maria's drawing reaction has no explicit
dependency on the preceding reading note. These observations do not establish
that dependencies cause good prose, that children's low fact count explains
their portraits, or that all notes should be forced into the text.

The new research view appends references to the already selected notes and
history to the main priority list. Original fact priorities, full material,
statistical constraints, scores, selection flags, order and probabilities are
unchanged. It adds no separate model call or writing instruction. Restoration
recreates the original payload exactly. Five tests cover both states of the
history signal, source/selection mismatches, stale references, mutation and all
twelve actual full/canonical inputs.

The [predeclared six-output comparison](PRIORITY_REFERENCE_PLAN_2026-11-29.md)
tests Maria, Adam and the positive Lucas case using the unchanged preferred
writer. This changes salience presentation and reference count together; it
does not isolate a numerical weight or establish that the current number of
selected details is optimal. Broader use requires a worthwhile complete-portrait
result, followed by explicit generator/export integration and fresh validation.
