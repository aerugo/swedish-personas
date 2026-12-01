# Focused name-cluster matching experiment

This module handles names only. It does not generate biographies or modify the
production persona pipeline. Open the [interactive report](../../../../reports/name-cluster-matching-2026-11-30/report.html)
for cluster representatives, learned given-to-surname links, exact conditional
probabilities, all development results and the first 100 sampled names.

```bash
PYTHONPATH=src .venv-names/bin/python research/rich_personas/naming/cluster_matching/matcher.py --given Muhammed --family Nguyen
PYTHONPATH=src .venv-names/bin/python research/rich_personas/naming/cluster_matching/matcher.py --sample 100 --output /tmp/name-sample.json
PYTHONPATH=src .venv-names/bin/python research/rich_personas/naming/cluster_matching/verify.py
```

The byte encoder has 64 dimensions and accepts UTF-8 bytes. Auxiliary training
uses 22,936 externally maintained locale-list records across 25 pinned Faker
providers. These are usage lists, not cultural ground truth: Muhammed appears
in the Dutch list, while Nguyen appears in Swedish, Norwegian and French lists.
The auxiliary locale head is never used to assign culture or ethnicity or as
the direct compatibility rule. The provider sources and their MIT license are
retained in `sources/`. `references.json` records roles, variants and splits.

`train_refined.py` trains 24 epochs and selects the lowest calibration loss,
then embeds the full 122,876-entry source vocabulary and forms 24/96 clusters.
Names have three overlapping distance strengths; these are not calibrated
probabilities. The pairing model uses the primary cluster assignment. It is
separate from the auxiliary classification head.

`pair_benchmark.py --refined` fits links between given-name and surname clusters
from 51 dictionary-characteristic name combinations. These are catalogue
examples, not observed population counts. Fifteen calibration pairs select
24 clusters and a 25% refinement weight. The 18-name development partition was
looked at across iterations and must not be presented as an unbiased final test.
The eight candidate surnames are fixed; absence from a dictionary list is not
proof that a combination is impossible. No genealogical person records are
used. Shared spellings of Muhammad are grouped into one split. The surnames
remain common candidates across partitions; this is not an unseen-surname test.

The final positive compatibility kernel is the existing family kernel times
`(1-weight) + weight*cluster_link`. The additive experiment was retained because
it diluted known family evidence. Role-to-role links are smoothed to independence
with five prior catalogue examples. Neither this constant nor the influence
weights are empirical mixed-family rates.

The sampler groups names by legacy family and primary cluster. It preserves
the existing contextual name marginals with the reliable-subpopulation formula
`J=p*q-(p*r)(q*s)+A*B*H`. Influence is 0.95 for legacy named families, 0.35 for
otherwise unknown groups with at least three pair-link examples, and zero for
shared/unresolved names. For a zero-influence given name, the surname distribution
is exactly the baseline. All eligible source names retain positive support.
No automatic transliteration, new-vocabulary admission or name-order change is
performed. Exact unseen given names use the baseline; absent surnames are
reported as outside the generation vocabulary. Their spelling remains intact.

The development panel improves from 41.9% to 49.8% tie-adjusted documented-surname
recovery and from rank 2.64 to 1.81. This is exploratory evidence. Raw clusters
alone are worse. A larger independently reviewed pairing evaluation is needed;
the module has not replaced the production naming default. Inspect every result,
including disagreements, in the report rather than treating selected examples
as a universal accuracy claim.
