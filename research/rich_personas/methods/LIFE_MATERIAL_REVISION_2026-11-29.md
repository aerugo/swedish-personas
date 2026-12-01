# Life material experiment — predeclared development comparison

The user values the prose and personal detail in `gemma_styleguide_v1_8k`.
Keep that exact v1 writing prompt and its 8,192-token output budget. Its warmth
and narrative movement are strengths; neutralizing every interpretation would
miss the target. The later v3 prompt did not improve the broader sample reliably.

## Question

Can the life stage supply useful relationships, actions and experiences for the
writer, rather than general descriptions that the writer expands into praise?
The successful old material includes a daughter buying theatre tickets and a
child pointing to letters before giving her brother a high-five. The fresh life
material often summarizes a whole domain as balance, empathy or belonging.
This is a difference in usable content, not simply a difference in detail count.

## Runs, fixed before inference

- Control: all eight completed lives from `gemma_styleguide_v3_fresh8`, written
  with the exact v1 guide. Keep those lives, sampled facts and archived narrative
  choices; retain their known source defects. No component classifier, editor
  or life generation is called for this control.
- Revision: real `src/rich_generate.py`, size 8, seed 2026112901, narrative seed 0,
  writer `swedish-guide-v1`. Same sampled people and component assignments. Reuse
  prior classifier responses only when the actual request is identical. Generate
  new life material and all eleven text fields. This is development replay, not
  an untouched validation cohort.
- Model: `nvidia/google/gemma-4-31b-it` at the NVIDIA inference endpoint. Two
  workers. No quality-driven revision call or extra planning call. Ordinary
  bounded format/structural retries remain archived.

The revision changes life construction and adds checkable family links. It also
uses selector 0.3, already tested separately on Asha, whereas the control retains
the source's archived 0.2 choices. These are declared changes: the comparison is
not an isolated causal estimate of one prompt sentence. There is one stochastic
answer per condition and person.

## Changes under test

1. Make a life passage about an action, interaction, experience or concrete fact;
   stop asking it to act as a polished miniature summary of a life domain. Supply
   two brief examples of connected actions, explicitly not topics to copy. Keep
   freedom over the number, length and significance of passages. No scene quota,
   mandatory hardship, prescribed personality or per-field checklist.
2. Represent relevant nonresident relatives as well as household members and link
   family events to them. Check explicit birth arithmetic and sampled child
   counts, distinguishing birth, adoption and household entry. Never infer these
   relations from names or a prose regex; report what is not checkable.
3. Retain the v1 writer's fixed facts / editable fiction distinction. The writing
   guide itself does not change. New source instructions are not evidence of
   compliance: read the actual material and all finished fields.

## Reading and decision

Account for all eight cases, including failures. Read every field alongside its
life material and selected facts. Locate gains and regressions with exact quotes:

- Does the reader learn who matters to this person and what they do together?
- Do work, interests and practical skills have substance rather than flattering
  labels, props or repetitious routine?
- Do the eleven fields add different information while remaining one person?
- Are rare selected traits, important history and educational/family facts still
  present without every common trait becoming compulsory?
- Are ages, source meanings and important invented attributes coherent and
  traceable? Separate upstream errors from writing errors.
- Is the Swedish natural and varied? Keep warmth and small reactions, while
  detecting recurring praise and generic reassurance.
- Do examples leak into unrelated lives? Does every background still start with
  birth/upbringing? The latter remains a separate planned entrypoint experiment;
  do not conceal it by hand-editing the sample.

Use lengths, passage counts and repetition counts descriptively. They are not
acceptance scores. Preserve all raw responses and failed attempts. This small
development comparison cannot establish population fidelity or general success;
the planned fresh evaluation remains open.
