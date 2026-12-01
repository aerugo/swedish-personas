# Fixed-core reference handling: offline result

Status: opt-in research contract implemented and checked; no inference or new
portraits. This completes the reference-vocabulary follow-up from the automatic
material-model comparison. It does not resolve that comparison's semantic or
literary failures or promote either generator.

## Change

[The reference module](../../../src/rich_material_references.py) builds a finite
catalogue from the supplied projected base, full assignments, fixed core and
validated work. Each canonical ID has a kind, JSON pointer and value hash;
pointers address that canonical input envelope, not the compact model payload.
The catalogue records its binding hash and the raw base hash. A compact optional
prompt contains IDs without repeating their source values.

The normalizer changes only `details[].anchor_ids[]`, logs each changed position,
and is idempotent. It recognizes declared spellings such as
`household.members:r1` and uniquely resolvable case differences such as
`ulf_f556`. Unknown IDs, ambiguous case matches and collisions with newly created
detail IDs remain unresolved. It does not infer a link from sentence meaning,
trim arbitrary text, alter the ledger or rewrite any life detail.

The opt-in validator permits `context:timeline` and other finite context IDs only
when the caller supplies a fixed core matching the assembled life. An explicit
new ledger entry may append to the core ledger but cannot replace it. Context
IDs cannot be used as empirical component IDs and receive no statistical rarity
bonus. Accepted IDs establish reference validity, not the truth of the claim.
Default generation and validation behavior remain unchanged.

## Verification

The [reproducible audit](fixed_core_references_audit.py) reads the preserved
`material_models_pair3_v2` run, verifies frozen case/code/source hashes and saved
attempt guards, then writes separate replay files. It reconstructs each
normalized result exclusively from the logged reference changes and verifies
that every original source-run file is unchanged.

| Check | Result |
| --- | --- |
| Received life drafts replayed | 6; all 175 notes preserved |
| Reference array positions changed | 29 |
| Structural passes under legacy contract | 2 of 6 |
| Structural passes under opt-in contract | 6 of 6 |
| Changes to note text, ledger, core, sampled facts or personality | 0 |
| Network dispatches / new biographies | 0 / 0 |
| Focused reference/life-contract tests | 34 passed |
| Full rich-pipeline suite | 740 passed |

The [audit and per-draft records](../../../artifacts/rich/fixed_core_references_v1/audit.json)
include original errors, normalized errors, exact changes, hashes and output
paths. All tests ran with Python 3.9 in the project environment. PyArrow emitted
sandbox hardware-query warnings; expected CLI rejection tests also printed
usage text. The suite finished successfully.

The four formerly rejected drafts are **structurally valid after metadata
normalization**, not accepted life material. Unsupported prayer frequency,
invented relationship history, identity hardship and recurring coping framing
remain as recorded in the [original reading](MATERIAL_MODEL_RESULTS_2026-11-29.md).
No draft was passed to a writer. A future live experiment must freeze a new
manifest and explicitly integrate the optional contract and normalization log;
the old run is not relabelled as successful.

## Remaining work

Inspect long statistical context and inherited core framing before choosing
another automatic life-material mechanism. Preserve all ten aspects and the
joint-model receipts. This reference repair does not test population
associations, aspect interpretation, natural Swedish, richness or the eventual
fresh-cohort acceptance criteria.
