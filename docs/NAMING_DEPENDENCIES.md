# Dependent fictional names

New recipe 0.30 runs use `dependent-names-1.0` by default. The older recipes and
the standalone grounded sampler retain their previous behavior. Pass
`--name-model dependent` to enable it explicitly or `--name-model independent`
for a historical naming control. Existing runs, names and biographies are not
rewritten. The generation contract records which implementation was used.

## Pipeline order

1. Sample demographics, household/birthplace and other statistical components
   using their existing independent random streams. The grounded sampler's name
   is provisional at this point.
2. Read the cached SCB given-name stock, surname stock, mean ages and common-name
   birth-cohort counts. Use observed cohort counts where available and the
   documented mean-age model elsewhere. Every cached name retains positive
   support; a numerical floor avoids zeroing uncommon cohort/name combinations.
3. Assign **latent naming-family labels**, using the existing v3 modeled labels,
   an explicit Kim/shared-name override and a conservative surname-suffix
   fallback. Leave unsupported classifications UNKNOWN. These are name-model
   categories, not an assignment of personal ethnicity or religion.
4. If foreign birthplace is established and mapped, mix an explicit 80% weight
   on the corresponding naming families with 20% on the national baseline.
   This is a sensitivity assumption, not a measured Swedish origin or adoption
   rate. Domestic birth does not establish parental naming heritage. Missing
   country mappings receive no country prior.
5. Fit a strictly positive family-pair matrix using iterative proportional
   fitting. The matrix preserves both contextual name-family marginals. Its
   affinity weights distinguish the same family, related families, Swedish/other
   family bridges, international or unclassified names, and unrelated families.
   Weights are inspectable in the [model file](../research/rich_personas/naming/model.json).
6. Draw given-name family, given name, surname family conditional on given-name
   family, then surname. All four uniforms and probabilities are recorded.
   Names within a family retain their original relative source/model weights.
7. Replace the provisional identifier and the leading identifier in grounded
   facts. Preserve UUID, demographics, all statistical outcomes and their random
   streams. Store the old identifier and old naming assignments in the receipt.
8. Create personality/history fingerprints **after** the final name is assigned.
   Their full-base fingerprints change, but personality scores and other draws
   do not. This ordering also supports persisted joint state and regional
   migration together.
9. Keep birthplace fixed during component editing until a transaction that
   reconditions names is implemented. Existing stronger migration locks remain.
10. Send the final name through classifier, work, life and writing. A short
    name note forbids treating the name as proof of religion, ethnicity or a
    specific adoption/marriage/name-change story. No extra inference call is
    used for naming.
11. Freeze model inputs and code with the run. Export reconstructs the original
    statistical base, name draw and complete renamed base, and rejects altered
    identifiers, receipts, sources or conditioning country.

## Evidence boundary

The UK Nemotron method uses observed first-name/surname pairs. No verified
Swedish pair-count source is available here, so the active implementation uses
the Belgian-style conditional-family fallback. It must not be described as a
fitted Swedish joint name distribution. Supplying pair counts to this version
fails explicitly; an empirical adapter needs its own source contract and audit.

Measured inputs are historical, publication-truncated SCB name counts. Family
classifications, cohort transport outside observed common-name cells,
birthplace mixtures, and the affinity matrix are modeled. No exact rare-pair
frequency is known. IPF preserves the specified **contextual model marginals**;
this does not mean national population name frequencies are calibrated after
birthplace conditioning.

Cross-family names retain nonzero probability. The receipt's family-history
field remains `unestablished`: the generator does not invent an explanatory
marriage or adoption. Unclassified names remain in the vocabulary and are
explicitly outside the same cultural-pairing assurance as classified names.
The broad naming-family inventory also cannot resolve all differences within a
family. These are substantive coverage limits, not hidden validation passes.

Method references: [Nemotron UK](https://huggingface.co/datasets/nvidia/Nemotron-Personas-UK#names),
[Nemotron Belgium](https://huggingface.co/datasets/nvidia/Nemotron-Personas-Belgium).
Swedish evidence and source-access limits are in
[the naming evidence note](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/research/rich_personas/identity/NAME_DEPENDENCY_EVIDENCE_2026-11-30.md).

## Reproduce the checks

```bash
PYTHONPATH=src:tests .venv/bin/python -m unittest tests.test_rich_name_dependencies
PYTHONPATH=src .venv/bin/python research/rich_personas/naming/audit.py
```

The [validation report](EVIDENCE.md#historical-reports "Archived original: reports/naming-validation-2026-11-30/report.html")
contains analytic probability comparisons, sensitivity tests, 10,000 draws,
64 matched full-pipeline samples, the first 100 outcomes without selection, all
inputs/outputs for one draw, and the source/assumption inventory. Test names are
engineering challenge cases, not a measured cultural-accuracy benchmark.

The live integration selection and scope are declared in
[LIVE_CHECK_PLAN.md](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/research/rich_personas/naming/LIVE_CHECK_PLAN.md).

The final validation ran 154 targeted tests, 10,000 deterministic naming draws,
132 analytic contexts and 64 matched full sampling records. All three
predeclared live records completed on Nemotron 3.5 Super VL and retained their
names. Their [complete stage traces](EVIDENCE.md#historical-reports "Archived original: reports/naming-validation-2026-11-30/live-trace.html")
include every request, context, response and retry. The earlier failed Gemma
run is preserved and is not counted as an end-to-end pass.

Live testing also exposed an existing vague work-schema diagnostic: a model
kept returning 15 tools against the 2–8-item limit. `rich_work.validate_work`
now identifies the field, limit and actual count separately from seniority
and invalid entries. Accepted values and output schemas are unchanged. The
recovery preserves the first invalid response and both already-completed
biographies, replaying identical requests with recorded lineage.

The full live export check caught a missing allowed-key entry for the newly
declared `dependent_names` contract. The export guard now accepts that key
only when the manifest declares dependent naming; version and source
reconstruction checks remain mandatory. A regression test accepts the declared
contract and rejects independent/unknown-version mismatches. The completed
three-person development export preserves both name fields and drops no rows.


## Evidence hierarchy extension

Version 2 is available explicitly as `--name-model evidence`. It adds full
vocabulary evidence inventories, unknown-role/unseen-name processing, a trained
byte encoder benchmark, overlapping cluster review queues and uncertainty-weighted
pairing with exact baseline fallback. Candidate predictions are not promoted
without independent calibration. This document and its original validation
artifacts describe version 1; see [the version-2 implementation](NAME_EVIDENCE_HIERARCHY.md)
and [new evidence report](EVIDENCE.md#historical-reports "Archived original: reports/name-evidence-2026-11-30/report.html").
