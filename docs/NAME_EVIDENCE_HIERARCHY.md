# Complete-vocabulary name evidence, version 2

This implementation gives every source name and arbitrary unseen spelling a
processing path. It does **not** establish the cultural classification of every
name. The initial benchmark has no independently reviewed classification or
pairing test set, so encoder predictions are inspectable candidates and are not
used to select surnames. Enable this version explicitly with
`--name-model evidence`; the existing `auto` behavior remains version 1.

Open the [interactive evidence report](EVIDENCE.md#historical-reports "Archived original: reports/name-evidence-2026-11-30/report.html")
for the graph, measurements, complete receipts and integration trace. The
[original pipeline anatomy](EVIDENCE.md#historical-reports "Archived original: reports/pipeline-anatomy-2026-11-30/report.html")
remains a frozen account of the earlier 47-step pipeline and its ten review
issue classes. Its historical persona and prompts have not been rewritten.

## What is implemented

| Request | Implementation | Evidence boundary |
|---|---|---|
| Lossless name representation | Original string, ordered components, optional roles, separate NFC/casefold key; mononyms and unknown roles | Embeddings are lossy; the original record is preserved separately |
| Per-name inventory | All 122,876 name-and-role entries, SCB stock/cohort/age/geographic observations, source population/period/coverage | Frequency and geography do not establish ethnicity; inherited labels and suffix rules stay provisional |
| Any-spelling encoder | Trained 64-dimensional UTF-8 byte CNN; long strings chunked; frozen multilingual MiniLM comparison | Initial training uses provisional labels and five documented variant pairs; no reviewed association or observed-pair training data |
| Overlapping groups | 24- and 96-cluster resolutions; top-three distance strengths; representatives and boundary cases queued for review | No cultural labels attached to clusters; strengths are not calibrated probabilities |
| Evidence hierarchy | Reviewed overlapping associations, weak associations, broad/shared or unresolved routes; explicit baseline | Unseen-neighbor promotion fails closed because independent calibration is absent |
| Separate pairing | Population-scoped, smoothed empirical pair estimator; separate compatibility kernel | Actual pair counts are absent; that branch is tested with synthetic fixtures only |
| Frequency preservation | Positive-support balanced coupling preserving both contextual name marginals; unresolved names use exact baseline | Preserves the declared historical/model-based marginals, not certified current population frequencies |
| Long-tail validation | Grouped variant splits, structure/group diagnostics, rare-name support, 10,000-draw joint test, 30-context exact audit, 64 matched full records | No independent cultural accuracy, confidence calibration or pairing-quality result; rare labeled test slice is empty |

## Execution order

The research path inventories the full stock, groups related spellings before
splitting, trains the byte encoder, computes the frozen multilingual baseline,
compares held-out provisional-label agreement, embeds the entire vocabulary,
discovers clusters and writes review queues. No LLM prompt is used in this path.

The generation path loads frozen evidence and policy alongside the ordinary
population sampler. It derives the registered-sex, birth-year and birth-country
context from the sampled base and selected components, constructs the intended
given-name and surname marginals, chooses an evidence route for each name, fits
the coupling and samples using an isolated deterministic RNG. It replaces the
fictional identifier consistently in the grounded base, stores a full naming
receipt and locks any country component used for conditioning. The existing
personality/history fingerprints are then computed from that base. Subsequent
believability, editor, temperament, work, life and prose stages retain their
ordinary prompts and validators. Export reconstructs the name selection from
frozen sources and checks exact base, manifest, registry and contract agreement.

Every receipt includes evidence and candidate associations for both names,
uncertainty status, influence weights, conditional surname-group probabilities,
random draws, selected branch, pair probability, baseline pair probability,
source IDs, fit diagnostics and fallback. Family history remains unestablished;
the generator does not invent an explanation for a cross-tradition name pair.

## Balancing and fallback

Let `p` and `q` be the intended given-name and surname marginals, and `r` and `s`
their declared evidence influence weights. Define `A=sum(p*r)` and `B=sum(q*s)`.
IPF fits a positive joint matrix `H` with marginals `p*r/A` and `q*s/B`, using
the separate empirical-pair or compatibility kernel. The final joint is:

```text
J = p*q - (p*r)(q*s) + A*B*H
```

Summing either dimension returns the original marginal. When a given name is
unresolved (`r=0`), its surname distribution is exactly `q`. Every eligible
source name retains positive support. The sampler uses an association branch
with probability `r*B` and the complementary baseline-residual branch. Influence
is a sensitivity setting, not a calibrated probability that a classification
is correct. Current settings are 0.35 for inherited labels, 0.10 for suffix
heuristics and 0.85 for independently reviewed associations. If there is no
reliable mass or a group matrix exceeds one million cells, the full baseline
is used and the capacity fallback is recorded.

Observed pair counts, when available, use `(count + 25*q)/(N+25)` before
balancing. Sources must explicitly describe independently reviewed aggregate
full-name pair counts for the declared population. Unobserved combinations
retain positive probability. Counts for normalized aliases are distributed
once across eligible spellings rather than duplicated. The fitted final joint
can differ from raw observed conditionals because the intended marginals are
preserved. Existing compatibility affinities are declared version-1 assumptions,
not learned relationships or observed mixed-family prevalence.

## Benchmark and interpretation

The final run uses 8,313 training, 1,751 calibration and 1,775 test records with
provisional labels. Variant and related records remain in one split; a
conservative diacritic/punctuation/case collision key also joins potential
variants for split isolation only. It never replaces stored spelling or acts
as a new cultural label. Of seven documented W3C transliteration links, five
fall in the training partition and contribute an auxiliary similarity loss.

| Held-out provisional-label diagnostic | Byte CNN | Frozen multilingual MiniLM + trained head |
|---|---:|---:|
| Top-1 agreement | 68.06% | 65.69% |
| Macro-F1 | 0.313 | 0.345 |
| Balanced agreement | 32.15% | 31.77% |
| ECE against provisional labels | 0.035 | 0.021 |

The largest test class is the inherited SV label (994/1,775 = 56%). These are
uneven and provisional labels: neither model has demonstrated independent
cultural accuracy. A high score threshold increases measured agreement while
discarding substantial coverage. There are no labeled test records with stock
counts at most ten; non-ASCII is a spelling feature, not proof of multilingual
validation. All 122,876 entries receive embeddings and evidence decisions;
105,992 have no supported membership under the initial policy. Processing
coverage and classification success must remain separate measures.

The pretrained baseline is
[`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2),
pinned to revision `e8f8c211226b894fcb81acc59f3b34ba3efd5f42`.
The [W3C personal names guidance](https://www.w3.org/International/questions/qa-personal-names)
supplies explicit transliteration links, not ethnicity labels or population
statistics. Model, input, split and code hashes are retained. The Apple MPS
training run is seeded but does not promise bitwise reproducibility across GPUs.

## Reproduce and inspect

From the repository root:

```bash
# Existing generation CLI; retain other desired recipe flags.
PYTHONPATH=src .venv/bin/python src/rich_generate.py --help
# Add --name-model evidence to a new run. Historical runs are not migrated.

# Inspect arbitrary spelling without activating predicted memberships.
PYTHONPATH=src .venv-names/bin/python research/rich_personas/naming/evidence_v2/inspect_name.py \
  --name 'محمد' --name 'Nguyễn' --name '李 小龍' --role unknown

# Deterministic production integration and exact marginal checks.
PYTHONPATH=src .venv/bin/python research/rich_personas/naming/evidence_v2/audit_runtime.py

# Focused regressions, including unchanged independent/dependent behavior.
PYTHONPATH=src:tests .venv/bin/python -m unittest \
  test_rich_name_evidence test_rich_name_dependencies test_rich_names \
  test_rich_generate test_rich_export_integrated test_rich_run_inputs \
  test_rich_development_selection
```

The training environment is isolated in `.venv-names`; exact dependencies are
in `research/rich_personas/naming/evidence_v2/requirements.lock`. The original
generator environment does not require PyTorch. Training writes research
artifacts, so archive an existing run before rerunning `train.py`; it is not an
immutable experiment manager. The final report links the previous weak-label
run and failed setup logs instead of concealing the iteration history.

## Independent review needed before promotion

Obtain independently reviewed evidence with declared population, period,
coverage and name-component roles. Permit several associations, broad labels
and unresolved judgments. Review representatives, boundaries and conflicting
sources without showing the model's predicted label first. Keep entire variant
and related-record groups outside training; reserve separate calibration and
evaluation partitions. Sample by frequency, source, structure and script,
including unclassified and mixed-family cases. Record reviewer disagreement.

Measure selective accuracy and calibration on those held-out observations and
pairing quality on a distinct observed-pair set. Compare the independent
baseline, provisional coupling and candidate model at the same intended
marginals; report rejected/unresolved coverage and uncertainty intervals by
slice. Do not select thresholds on the final test set. The included evaluation
gate rejects missing lineage, unreviewed sources and training-group overlap;
empty independent data returns `unavailable`, never a pass. A reviewed scorer,
calibration artifact, measured acceptance criteria and production promotion
adapter are still required before embedding neighbors can influence pairing.

No independent review or population validation has been fabricated to fill
these gaps. The current result demonstrates the processing, training,
inspection and frequency-preserving sampling machinery, with explicit limits
on what has been demonstrated about cultural association and pair plausibility.
