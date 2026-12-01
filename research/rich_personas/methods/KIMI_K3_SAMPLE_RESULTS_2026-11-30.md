# Kimi K3: requested three-person experiment

Three fresh people were generated with the real recipe 0.30 pipeline and
`nvidia/moonshotai/kimi-k3` at every inference stage. The first three draws of
seed 2026113017 were retained. No Gemma outputs, item-tendency treatment,
quality rerolls or handwritten biography edits were used.

| Person | Age | Municipality | Words across eleven fields | Adult aspects | Work profile |
| --- | ---: | --- | ---: | ---: | --- |
| Andreas Rasmussen | 11 | Höör | 1,124 | Not assigned | Not applicable |
| Gustav Göransson | 43 | Umeå | 1,017 | 10 | Målare |
| Thomas Lutz | 41 | Lekeberg | 1,065 | 10 | Kock à la carte |

All eleven text fields and both lists are present for each person. Full sampled
records, provenance, life records and applicable work profiles appear in
[the HTML report](../../../artifacts/rich/kimi_k3_current30_fresh3_completed/report.html).
[Complete profiles](../../../artifacts/rich/kimi_k3_current30_fresh3_completed/profiles.jsonl).

## Compatibility recovery

The initial attempt stopped on provenance metadata for all three life records.
The original run remains in `artifacts/rich/kimi_k3_current30_fresh3`.
A separate completion directory replays exact K3 receipts under the same
requests, temperature, token budgets and transport configuration. Four missing
source references were restored after checking the explicitly named sampled
facts. Gustav's education ledger entry, which includes an invented program
specialism, was also relabelled as a model assumption. The existing normalizer's
three source-reference repairs remain. No life text, ledger value or reason was
changed by the additional recovery. Production source code was not modified.

The declared experiment recovery is in `kimi_k3_sample_recover.py`; exact
before/after entries are in `metadata_recovery_preflight.json`. Only the three
previously missing final-prose calls were newly dispatched. This is not a
successful unassisted run of the standard normalizer and does not establish
release-export compatibility.

K3 always reasons; low effort was requested. Completion allowances were 8,192
for short stages and 16,384 for life/prose, without changing requested text
lengths. There were 13 unique inference calls across both phases, 205,885 input
and 25,632 completion tokens (231,517 total); the provider reports 650 reasoning
tokens. Replayed receipts are counted once. All three classifiers retained the
sampled components; their scores precede prose and are not quality verdicts.

## Reading and technical verification

Codex read all 33 fields, six lists, three life records and the work records.
Twenty editorial findings include 35 exact final-text excerpts. The report
preserves promising material: Andreas's dinosaur dispute, a daughter correcting
horse names during bedtime reading, and separated parents photographing their
child individually at a school event. These are useful relationships and small
frictions without compulsory trauma.

The experiment also retains definite failures: Andreas's car pickup becomes a
train journey; Gustav's health field collects religion, reading and cat care;
Thomas's approximately 25-year career conflicts with age 41 and entry at 19.
Language errors, competence praise, repetitions and unsupported extensions of
medical/economic facts remain. The same daughter name, Ebba, appears in both
adult records. Three draws cannot establish the frequency of these issues.

No contemporaneous Gemma control was generated. This experiment provides another
comparison candidate, not evidence for replacing the production model or for
population representativeness. The sampled adult aspect profiles are mostly
near the middle and do not test personality extremes.

Receipt and frozen-input verification passed. Browser verification passed 70
checks: exact field/list/source-record fidelity, work task text, local links,
search, disclosures, desktop/mobile layout and zero external requests or script
errors. Desktop and mobile screenshots were visually inspected.
Report SHA-256: `ff0829d900dda99a561d0ce05b71c7866c44570e0e16f0221f240d00a588edc4`.
These checks establish artifact integrity, not literary or statistical acceptance.
