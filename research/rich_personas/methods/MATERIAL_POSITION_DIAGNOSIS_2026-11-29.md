# Material position: evidence and design review

Read-only request audit and proposal review, 2026-11-29. No inference or prose
repair was performed for this note. The experiment is predeclared in
[MATERIAL_POSITION_EXPERIMENT_2026-11-29.md](MATERIAL_POSITION_EXPERIMENT_2026-11-29.md).

## What is distinct

All **77 inspected archived writer requests** begin their user JSON with
`berattelsematerial`. Each request was read from the following path pattern:
`artifacts/rich/<run>/stages/<person-id>/prose.attempt1.json`, at
`receipt.request.messages[1].content`.

| Run below `artifacts/rich` | Requests |
|---|---:|
| `gemma_styleguide_v1_8k` | 2 |
| `gemma_styleguide_v2` | 2 |
| `gemma_styleguide_v3_broad13` | 13 |
| `gemma_notes_work_v1_replay8` | 8 |
| `gemma_canonical_brief_v1_same8` | 8 |
| `gemma_adjacent_statistics_v1_same8` | 8 |
| `gemma_full_examples_v1_same8/arms/control` | 8 |
| `gemma_full_examples_v1_same8/arms/demonstration` | 8 |
| `gemma_portrait_composition_v1_probe3/arms/control` | 3 |
| `gemma_portrait_composition_v1_probe3/arms/reuse_permission` | 3 |
| `gemma_portrait_composition_v1_probe3/arms/overview_last` | 3 |
| `gemma_portrait_composition_v1_probe3/arms/combined` | 3 |
| `gemma_continuous_life_v1_four/arms/notes` | 4 |
| `gemma_continuous_life_v1_four/arms/account` | 4 |

The composition experiment changed **output** order and permission to reuse
material. Canonical and adjacent experiments changed representation; v2 also
changed examples and which drafts were supplied. Continuous life changed the
upstream material contract. None of these inspected requests or protocols tests
only the top-level input position of unchanged story material. This is bounded
evidence about the inspected work, not a claim about every historical run.

Neutral output labels could be a separate hypothesis, but changing them here
would make this test harder to interpret. The preferred reference already uses
the current public labels, so those labels cannot alone explain its quality.

## Exposure and counterevidence

The first four proposed sources are the `notes` arm above. Caroline and Matilda
come from `gemma_styleguide_broad13`. Exact receipt paths use the IDs below.
The character column counts the suffix after the serialized material value;
it is **not** a token estimate. Prompt counts are provider receipt metadata.

| Person | ID | Prompt tokens | Characters after material |
|---|---|---:|---:|
| Preferred Stig | `095f7fa94d2cfc625caef9e793c87902` | 19,435 | 51,096 |
| Preferred Julia | `e27c54f48a2e00c1ad7f26a76d3e7f60` | 7,172 | 9,023 |
| Martin | `6ae817a8c3c32d8710723db306e19254` | 23,554 | 63,126 |
| Yvonne | `b5aff478f73fa113f523f4fd1abc0d88` | 20,908 | 54,649 |
| Asha | `efb5ebbcacb7983850909e61fd81a7e4` | 6,571 | 9,763 |
| Fredrik | `19a83db5769a9e637dd6ada04fcb4f97` | 23,604 | 63,501 |
| Caroline | `87c54dce08bbb73fb8947b898931eeca` | 22,231 | 57,943 |
| Matilda | `ab6f0a5a34f59e1e407f6557309d0e2b` | 20,024 | 49,859 |

Preferred Stig is important counterevidence: rich prose already emerged with a
large statistical suffix and the same v1 system. Asha also shows that a large
adult statistical frame is not necessary for weaker prose. Position is a
plausible influence to test, not an established cause. The six sources differ in
their upstream recipe and material; interpretation must remain within-person
and paired, rather than attributing differences between people to input length.

## Review of the proposed comparison

The predeclared six-person, twelve-response comparison is suitable as a bounded
development screen. It fixes the system, all source values, output field labels
and order, model, temperature 0.7, and 8,192-token allowance. Fresh controls are
needed because one historical answer does not measure ordinary generation
variation. All twelve complete portraits, including failed or truncated cells,
remain in the result. The stated four-of-six extension criterion is not a
population estimate or production acceptance.

The implementation in `src/rich_material_position.py` uses deep copy, removes
the one top-level material member and reinserts it last. An offline check on all
six proposed sources and both preferred references verified:

- Control request identity and unchanged system/settings.
- Candidate top-level order equals the original order without material, followed
  by material; every other member retains its relative position.
- Each nested value serializes identically before and after the move, preserving
  types, text, list order and nested object order.
- All eight archived user strings already equal
  `json.dumps(payload, ensure_ascii=False)`; candidate serialization therefore
  introduces no normalization change in this cohort. All 77 audited requests
  also met this normalization check.

Failing on a differently serialized source is preferable to silently changing
whitespace/escaping alongside position. Ordinary Python dictionary equality is
not sufficient to establish nested order or typed identity, so those properties
need the explicit checks above. Context feasibility must still be checked on
the actual reordered request with the unchanged output allowance; apparent
content equality is not permission to assume an identical token count.

The useful outcome is more developed relationships, actions and reactions across
the whole portrait, with natural Swedish and preserved consequential meaning.
An altered opening alone, praise moved to another field, increased repetition,
or improved detail obtained by dropping source constraints would not establish
the intended improvement. Warmth, ordinary pleasure and compatible fictional
elaboration remain welcome. No requirement to mention every detail follows
from moving the material.
