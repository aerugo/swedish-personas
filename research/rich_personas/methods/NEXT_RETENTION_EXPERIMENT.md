# Next retention experiment: freeze the richer life, test writing only

2026-11-29. Pre-inference specification for `character_writer_v2`.
Updated after the user's Fredrik Sunell style example. Two cases are prepared;
results and acceptance must be recorded separately after inference.

## Diagnosis from the first four dev07 records

The loss occurs before writing as well as during it. Dev07 gives Stig, Anton and
Anneli six life paragraphs each, Julia four. These paragraphs often summarize
questionnaire facts and add a general benefit. More instructions or a restored
minimum detail count would not establish that the writer receives better material.

| Person | Existing dev05 life material | Dev07 loss or transformation |
| --- | --- | --- |
| Stig | d04–05: photographs frost/leaves, then emails pictures to children/grandchildren; d21: daughter buys theatre tickets | Photography becomes a creative outlet; children become a source of security. Widowhood now survives, a real improvement. |
| Julia | d05–07: Buster, brushing and a tennis ball in the bushes; d16–18: mixing pancake batter with her mother; d24–26: helping Leo read, then a high-five | Four paragraphs revolve around generic family rhythm, dog responsibility and church membership. The writer expands this into “trygg familjetillvaro” and “ansvar och mening”. |
| Anton | d05–06: repairs clothes on an inherited sewing machine, measuring and trying them on | Life says weekly “hantverk”; prose repeats “praktiska färdigheter”. The useful specificity is already absent before the writer call. |
| Anneli | d05: sells fika and keeps player lists on match days; d23: cares for worn furniture she cannot replace | Life turns volunteering into relief and belonging and gives a resource inventory. Prose carries the generalized coping story. |

These older records are richer inputs, **not clean reference biographies**.
For example Stig's old Sunday café and frequent political discussions conflict
with lower sampled frequencies; Anneli's food explanation loses the vegetarian
alternative in the measure. Retention must not preserve these errors.

## Smallest useful test

Run **two writer-only calls**, Stig and Julia, using their richer dev05 life
material. Keep the dev07 Gemma model, writer interface, decoding settings,
statistical assignments, eleven output fields and two lists unchanged. Change the
writer prompt to [v2](writer_character_sv_v2.txt), using the user's Fredrik passage
as a style reference: matter-of-fact history, specific relationships and practical
actions, with compatible ordinary fiction. Its crime, income, company and food
are not facts to transfer into these people or a common narrative sequence. Compare
with the already-generated dev07 outputs; no new baseline call, life call,
classifier call, editor or model judge is needed. Read the results directly.

Stig tests a selected history anchor plus concrete ordinary relationships; Julia
tests whether a child with few statistical anchors can retain a substantive life.
If both remain generic despite the supplied material, stop this branch: rebuilding
more lives is not the diagnostic next step. If retention improves, one separately
specified Anton writer call tests the selected 5% annual theatre/LARP event and
sewing/partner material. Two ordinary cases alone do not establish rare-trait
retention. Anneli remains a later stress case after her reconciliation is explicit.

This is an input-to-output retention/style diagnostic. Both the supplied life and
writer prompt change relative to dev07. It does not isolate the causal effect of
either change, of selection versus no selection, or certify the production recipe.

## Freeze the input without inventing a replacement life

1. Copy the old life record and archive its hash. Keep its internally compatible
   household ages/names and timeline rather than mixing them with newly invented
   dev07 family details. Preserve allowed ordinary fiction as fiction.
2. Make a small, logged reconciliation sidecar before the call: exact old pointer,
   conflicting component/value/period, accepted replacement or unresolved claim,
   and reason. A corrected input copy may narrow a mistaken frequency or scope;
   it must not replace an episode with abstract praise or delete its relationship.
   Keep the untouched original alongside the copy. If a needed claim remains
   unresolved, explicitly mark it as unusable rather than hoping the writer fixes it.
3. Reuse the **archived dev07 anchor selection** exactly, including its seed,
   draws and decisions. Do not reroll to obtain a desired character detail.
   Dev07 passage IDs refer to different text—both lives have a `d01`—so its passage
   receipt cannot be attached to old text. Perform one offline bridge projection
   onto the reconciled old life with the same selector/seed, save it and its parent
   hash, and freeze it before inference. Thereafter use that saved projection;
   no rebuilding the life or reselecting candidates between calls.
4. Save exact request, response, usage, output validation and input hashes.
   Retain failures. Do not silently invoke a style repair or an acceptance judge.

Concrete reconciliation checks for the first two: Stig's old d03 nature-reserve
frequency, d08 café frequency, d09 political-discussion frequency, d16 claimed
past church departure, d24 lifetime tobacco denial and d27 inferred age-related
health cause require source-scope review. Keep the café colleagues, theatre
daughter, camera and email actions where compatible. Julia's old d12 “Hyrs av
föräldrarna” is an obvious wording defect; church membership must not establish
future confirmation plans or parental faith by itself. Do not remove Buster,
Saga, cooking, sport or sibling interaction merely because they are ordinary fiction.

## Predeclare what to read

Use an observation table with four distinct states: available in fixed life,
selected, expressed, expressed faithfully and concretely. Record exact input IDs
and output quotations. Implicit realization can pass; an adjective cannot stand
in for the action that supported it.

The existing seed-zero old-life projection selects Stig's d04–05 photo/email
material, d21 daughter's tickets and d19 card to his daughter. It selects Julia's
d05–07 dog/ball episode, d16–18 pancake preparation, and d24 help with reading.
These are predeclared diagnostic examples, not new production topic quotas.
Stig's selected widowhood and education anchors should also remain intelligible.

Julia's d25–26 pointing/high-five continuation is **not selected** by this old-life
replay. Its omission cannot be blamed solely on writing. Track whether it appears
voluntarily and keep this as a selector-linkage limitation; do not silently add it
to the selected set after seeing the output. Saga is similarly available but not
selected. Distinguishing these cases is essential to avoid another false success
or false failure attribution.

For this diagnostic, require at least five of the six named relationship/action
units to survive concretely, with at least two in each portrait, and retain Stig's
selected widowhood and education. This small test threshold is not a production
scene quota or an estimate of population retention. Require all eleven fields and no new
major factual contradictions, scope broadening or replacement by generic benefit
claims. Read the whole portrait: exhaustive fact listing or repeated anecdotes
across fields fails even when the target nouns occur. Record exact successes and
misses; word count, field completeness and a nicer opening do not establish success.

If richer fixed inputs survive, concentrate the next production change on how the
existing life call develops and preserves material. If the writer still flattens
them, investigate that boundary using these same frozen inputs. Neither outcome
justifies compulsory trauma, a scene-template lottery, a larger prompt blacklist,
an eighteen-detail gate or a production original-versus-revision judge.
