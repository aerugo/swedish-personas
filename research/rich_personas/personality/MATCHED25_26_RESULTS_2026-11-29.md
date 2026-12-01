# Matched recipe 0.25 / 0.26: full-portrait result

This completes the [predeclared development comparison](MATCHED25_26_PLAN_2026-11-29.md).
The [side-by-side HTML report](../../../artifacts/rich/personality_matched25_26/report.html)
shows all eleven fields and both lists for each of three selected adults. The
[0.25 control](../../../artifacts/rich/gemma_origin25_matched3/report.html) and
[0.26 personality run](../../../artifacts/rich/gemma_personality26_matched3/report.html)
retain complete receipts and standalone reports. Both runs completed all three
people, all 33 text fields and six lists and passed local three-row development
export with no dropped records. The 21-person sample-only pools had identical
UUIDs, base records and non-personality assignments at every index. These three
people were selected before inference, not after reading.

**Decision:** Do not promote the current 0.26 scores-only sketch or claim that
Big Five fixes the portraits. The Swedish PIAAC-correlated numeric sampler is
worth retaining as an experimental input within its measured age scope; the
sketch and its passage through life/writer stages need redesign or ablation.
The three-person whole-recipe comparison does not isolate the sketch: work and
life stages were newly inferred for each arm and differ for all three people.
In particular, Emelie's invented child is Leo, 9, in the control and Sami, 11,
in 0.26. Both are compatible with the shared base but make prose changes harder
to attribute. This is development evidence, not a causal effect estimate or
population validation.

| Person | 0.25 / 0.26 words across eleven fields | What changed, and what did not improve |
| --- | ---: | --- |
| Sofia Samuelsson | 719 / 764 | The 0.26 sketch predicts being overwhelmed, defensive and sharply irritated. Life notes add sharp comments to her husband, while both finished arms repeatedly explain outdoor activity as stress treatment. 0.26 retains work, family, religion and volunteer material but adds more therapeutic narration rather than a more particular person. |
| Emelie Dijkstra | 877 / 695 | High extraversion with elevated broad neuroticism becomes the sketch's anxiety about hosting; this is not clearly realized as a distinctive relationship in the finished text. Both arms turn a recorded offence into a moral lesson (`rättvisa` or `en läxa`) already in life notes. The shorter 0.26 portrait adds `Hemvid`, repeats identity/family facts and repeatedly invokes structure and stress. |
| Fredrik Hedin | 716 / 649 | High conscientiousness becomes a sketch about correcting others. The life notes invent irritation at colleagues and the writer raises that to near-perfectionism. This is a strong extrapolation from a broad score. The work stage supplies the misspelled title `Poliskonstable` in both arms; the 0.26 writer repeats it. Work/family detail remains but the portrait is thinner and more schematic. |

The lexical screen below counts occurrences across all eleven final fields;
these are not trait diagnoses or quality scores. It uses the same word-start
families as the [broader audit](V3_VARIATION_AND_MOTIF_AUDIT_2026-11-29.md).

| Motif | 0.25 occurrences, three people | 0.26 occurrences, three people |
| --- | ---: | ---: |
| Calm / secure / stable / harmony | 13 | 7 |
| Order / organised / sorted | 4 | 2 |
| Routine / structure | 4 | 7 |
| Precision / precise / careful | 1 | 7 |
| Woodworking | 0 | 0 |

This is redistribution of clichés, not a demonstrated gain. The 0.26 writer
adds precision to Sofia's and Emelie's prose when absent from their life details;
Fredrik's life builder already adds carefulness. Sofia's life builder also
introduces the specific spousal irritation. Thus the life-material and writer
stages both need attention. The two arms' different work records further limit
the comparison.

An independent [50,000-draw sampler audit](piaac_sampler_audit_2026-11-29.json)
finds a maximum 0.281 T-score-point difference from fitted cell means and 0.028
maximum pairwise correlation difference. That checks code against the fitted
moments only; it does not validate the source's representativeness, the 55–65
transport for older adults, a child personality model, prose behaviour or the
overall synthetic population.

The next experiment should separate the mechanisms. Keep one fixed life/work
record while testing whether visible Big Five scores or a much more restrained
interpretation improve the **writer**; separately test a life representation
that records observable actions and reactions without forcing psychological
meaning. Retain the preferred v1 guide as the control and do not append another
generic ban on adjectives. A Swedish-title check is also needed at the work
stage: `Poliskonstable` was accepted even though the supplied taxonomy lists
`Polis`, while the valid natural variant `Ämneslärare i gymnasieskolan` is not an
exact taxonomy string. Exact-string matching alone would therefore be too
blunt. None of this closes the held-out editorial or population gates.
