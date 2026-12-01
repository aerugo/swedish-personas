# Instrument-specific age provenance

Implemented 2026-11-29 in aspect module `rich-personality-bfas-0.2`.
This changes provenance and defensive age validation, not numerical sampling.

The fresh integrated cohort exposed an ambiguity: a 17-year-old had
`age_transport: null` in the aspect receipt. That legacy field copied the
Swedish domain model's age handling. PIAAC's 16–65 source frame includes age 17,
but this does not validate applying the imported adult BFAS covariance at that
age. The [Swiss validation study](https://journals.sagepub.com/doi/full/10.1177/27000710251391609)
uses an adult sampling frame, with age strata starting at 18. Its pooled
covariance is not a Swedish or age-specific aspect norm.

## Change

Each aspect receipt and its statistical assignment now carry separate domain
and aspect age scopes. For ages 16–17, the latter explicitly records an
unvalidated extrapolation from the Swiss adult covariance. For 66+, the domain
receipt retains the existing 55–65 proxy. Adult BFAS source-frame coverage does
not remove the country/instrument transport assumptions or imply an age-specific
covariance. Children under 16 still receive no adult scores; attempting to pass
an adult domain profile into the aspect sampler for them now raises an error.

The source registry and generation contract name the new module version. The
legacy `age_transport` field remains available and continues to describe only
the domain source. No source table, conditional formula, random stream, bridge
strength, outcome probability or prose prompt changed.

## Verification

Forty-seven focused tests pass across aspects, the occupation joint model,
history integration, joint-state reconstruction/persistence and integrated
export. Boundary checks cover ages 16, 17, 18, 65, 66 and 84, plus attempts to
bypass the child restriction. The initial test commands found no installed
pytest and one incorrectly named unittest module; the corrected complete
focused invocation passes under the inference runtime's Python 3.9.6.

The [original prepared cohort](../../../artifacts/rich/gemma_integrated30_fresh12/preparation_review.json)
is preserved unchanged. A [new frozen preparation](../../../artifacts/rich/gemma_integrated30_fresh12_scope2/preparation_review.json)
uses exactly the same seed and twelve people. Comparison verifies every base
record and component value, all eleven available domain/aspect profiles, and
all three eligible unrounded joint-state draws/histories. Both code snapshots
and all frozen source files match their manifests. Changed receipts and hashes
identify the provenance revision rather than masquerading as the old run.

This resolves a disclosure defect. It does not validate the adolescent
extrapolation, the older domain proxy, the instrument bridge, or the complete
portrait recipe. Those remain distinct empirical and editorial requirements.
