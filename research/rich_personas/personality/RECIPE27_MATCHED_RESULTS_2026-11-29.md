# Ten aspects: matched development result

All three planned Gemma 4 31B portraits completed, with eleven text fields and
two lists each. The numerical ten-aspect prototype works in this run, but the
writing does **not** meet the advance rule. Keep recipe 0.27 experimental. No
occupation/personality association was enabled in these portraits.

The [predeclared plan](RECIPE27_MATCHED_PLAN_2026-11-29.md),
[run and full biographies](../../../artifacts/rich/gemma_aspects27_matched3/report.html)
and [input comparison](../../../artifacts/rich/gemma_aspects27_matched3/matched_input_audit.json)
preserve the cases and their provenance. All three base records, excluding the
legacy personality slot, and all non-personality assignments match the 0.25 and
0.26 controls exactly. Broad trait scores match 0.26. Work and life were generated
again, so this is a whole-recipe comparison, not an isolated causal test of the
aspect sketch. These are deliberately retained development cases, not a
representative population sample.

## What survives and what still fails

The assistant read all 33 finished texts, six lists, life details and isolated
sketches. This is an editorial assessment, not independent human validation or a
validated automatic quality score. The portraits contain useful detail: Sofia's
care work and family members; Emelie and Leo making a costume; Fredrik reading
to children, using work tools and living with a cat that gets in the way.
Length and field completion have not collapsed. Nevertheless, familiar coping,
balance and virtue explanations repeatedly replace particular conduct.

| Person | Finding | Implication |
| --- | --- | --- |
| Sofia | The isolated sketch reads `withdrawal` as social avoidance and describes enthusiasm 57 as high. The finished portrait explains care work through helping others and faith through stability and meaning. | The sketch misconstrues an aspect; prose still substitutes reassuring interpretation for conduct. BFAS withdrawal measures worry, discouragement and vulnerability, not social introversion. |
| Emelie | Compassion becomes `genuin omtanke`; the legal history is said to have left a lasting mark and shaped a view of justice. The household rat disappears while generic coping explanations recur. | A legal-history component does not establish a moral turning point. More scores do not automatically produce more individual action or better detail selection. |
| Fredrik | Industriousness 78 versus orderliness 57 avoids the earlier explicit perfectionism inference, but intellect 59 and aesthetic openness 27 become a preference against abstract ideas. Prose confers cultural skill from foreign-born parents. | One local gain does not establish a better portrait. Distinguish the two openness/intellect aspects and avoid inherited, flattering competence claims. |

The official [BFAS item keys](https://ipip.ori.org/BFASKeys.htm) establish the
relevant construct distinctions. They do not prescribe a fictional person's
conduct, and a modeled score is not a diagnosis or an observed event.

Other traceable issues include Fredrik being described as `bryskt` and the
stiff `Hemvid` in Emelie's culture field. Fredrik's life detail d23 says theatre
visits a few times per year; the writer changes that to a few times per quarter.
The source category is at least quarterly but less than monthly. The finished
claim may fit that broad category, but it changes an established fictional
frequency and illustrates cross-stage drift, not a proven source contradiction.

Two findings need qualified treatment. Emelie has zero **registered own**
children and one household child; the life record explicitly marks Leo as not
a registered own child. Calling him a son is not by itself a count contradiction,
but the family relationship remains unexplained. Sofia's US birthplace and
protection-related residence ground come from an existing independently sampled
joint gap; their occurrence is neither established as impossible nor validated
by the classifier. Neither issue was caused by adding ten aspects.

## Small definition probe, preserved separately

A [three-sketch probe](../../../artifacts/rich/aspect_semantics_probe3/recovered_results.json)
gave the same ten scores explicit Swedish aspect definitions and no identity or
life information. Its original receipts and initial JSON parsing errors remain
untouched. Offline use of the normal fenced-JSON parser recovered all three
responses; no inference was repeated to fix formatting.

The definitions removed Sofia's explicit social-avoidance interpretation but
produced sweeping emotional-instability language. Fredrik still preferred
concrete results over abstract theories despite the higher intellect score.
This prompt is **not promoted**. Definitions are necessary context, not evidence
that the model will apply them accurately. A scores-only sketch remains an
optional implementation hypothesis; the ten-aspect representation is the
requirement.

## Revised next experiment

Separate statistical coupling from the writing experiment. The occupation fit
has its own [result and activation criteria](OCCUPATION_FIT_RESULTS_2026-11-29.md).
Do not attribute its effects to these independent-personality biographies.

For prose, inspect how the preferred v1 life material carries connected actions
and relationships compared with the current short inventory. Freeze the next
small comparison before inference, keep the people and facts, and compare a
correctly defined direct aspect input with the current intermediary sketch only
where that isolates a useful question. Avoid another larger biography run with
the known semantic defect. Neither stronger praise bans nor compulsory reactions
are an adequate substitute for a coherent, detailed life account. Preserve all
attempts and judge complete portraits before any fresh-release evaluation.
