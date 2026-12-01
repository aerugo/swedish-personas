# Regional joint v0.2: sparse-evidence amendment

Declared after the preserved [v0.1 numerical audit](../../../artifacts/rich/migration_regional_joint_v1/audit.json),
before fitting v0.2. The initial calibration succeeds, but the conditional
distribution's total variation across low/high suppressed-cell seeds reaches
0.5002 for unknown birthplace and 0.4701 for Africa-born men aged95–99. These
are sensitivity distances, not confidence intervals. Calibration alone cannot
justify using that unstable association.

Retain the original crosswalk, all five scenarios, exact 2025 margins and
within-coarse-group assumptions. Add two explicit modeling rules:

1. **Unknown birthplace:** do not infer a regional association. Its row is fixed
   to the baseline age/sex history distribution. Fit the other rows to the
   remaining mass; their column target proportions stay unchanged. This preserves
   every margin while leaving unknown-origin people individually variable.
2. **Sparse known regions:** shrink source association toward the baseline using
   the fraction of source-row mass guaranteed by published counts:
   `w = published_sum / (published_sum + 5 * suppressed_leaf_cells)`.
   Multiply the log association strength by this weight. The actual seed entry
   is `baseline_history_probability * (source_row_probability /
   baseline_history_probability) ** (scenario_strength * w)`; zero target
   columns carry no mass. Then calibrate. This is a declared regularization rule,
   not an estimated Swedish effect, reliability coefficient or Bayesian posterior.

Weights depend on published support, not whether a combination looks unusual.
No positive baseline event is removed. The fixed unknown row is an assumption
about missing information, not a claim that missing birthplace is independent
in the real population. Sensitivity to the association model and period transport
remains open.

Repeat all calibration, support, country/RNG invariants and simulation checks.
Also require exact baseline probabilities for unknown birthplace and inspect
whether sparse-region scenario instability decreases without destroying the
observed regional differences in well-populated strata. Save both versions;
do not relabel the initial unstable result or claim population acceptance.
