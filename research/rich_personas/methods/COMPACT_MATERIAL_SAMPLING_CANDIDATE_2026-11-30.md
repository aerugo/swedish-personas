# Candidate: sample compact fictional material before writing

Status: research candidate, not implemented or dispatched. This is a proposed
next W4 mechanism, not an accepted production change or an explanation proved
by the first R25 diagnostic. A final execution manifest must freeze exact inputs,
prompts, seeds and budgets before any calls.

## External evidence

Zhang et al.'s [Verbalized Sampling paper, v4](https://arxiv.org/html/2510.01171v4)
asks models for several possible responses and associated probabilities. The
authors report diversity improvements on creative-writing and other tasks,
including comparisons against plain lists. Their limitations discuss extra
generation cost and dependence on model capability. Probability calibration is
examined against corpus frequencies in constrained answer spaces; that is not
validation of Swedish biographical prevalences. The [authors' quickstart](https://github.com/CHATS-lab/verbalized-sampling#quickstart)
also suggests requesting low-probability tails. That setting would conflict with
our need for ordinary lives as well as unusual ones, so it is not proposed here.

This is evidence for testing a mechanism, not evidence that it will improve
Gemma's Swedish life material. The adaptation below is our own proposal.

## Proposed adaptation

Keep the sampled circumstances, all ten aspects, established family/timeline
facts and provenance fixed. Ask for compact, internally connected fictional
material that could belong to this particular life. It may show preferences,
interactions, practical experience or a small reaction without requiring any
of these categories. No additional demographic, diagnosis, criminal-history,
religious or other statistical assignment is introduced through this stage.
Compatible ordinary invention remains welcome.

Compare three conditions on four familiar development people:

1. **Direct:** one compact possibility.
2. **Plain set:** three possibilities, followed by a uniform seeded code draw.
3. **Weighted set:** three possibilities with relative model-assigned weights,
   followed by a seeded code draw after normalization.

The plain-set condition helps distinguish the effect of probabilities from
simply requesting more possibilities. Use one model call per person/condition:
twelve material calls maximum, no full alternative biographies, critic, rewrite
or rejection loop. Each possibility is roughly 80–120 Swedish words; set calls
are capped at 1,400 completion tokens and direct calls at 600. Actual input and
output tokens must be compared, rather than calling this cost-free. Fix model,
temperature and one stage/one HTTP attempt. Do not use thinking or ask for
explanations of the weights.

The probabilities are relative **fiction-selection weights**, with explicit
model-prior provenance. They are neither calibrated real-world frequencies nor
probabilities of exact strings. Normalization over three offered alternatives
does not reconstruct the full space of possible lives. The method could still
repeat a small repertoire, distort ordinary/tail balance or invent strained
stories. Do not demand that alternatives be surprising, maximally different,
unlikely or mutually opposite. Do not pick the favorite alternative after reading.

Continuity must be shared within the selected possibility. Alternative versions
must never be merged or allowed to alter existing children, relationships,
dates, work or measured circumstances. Save the entire set, weights, seed,
draw and selected possibility. Failed/invalid outputs remain failures rather
than silently selecting a convenient surviving option.

## Material gate before spending on full biographies

Read all generated possibilities, including those not selected. Compare the
seed-selected material across conditions for specific compatible substance,
natural Swedish, continuity and repeated plots. New objects or more words alone
do not count as gains. The positive authored-material examples provide a
reference for interactions and particular conduct, not a fixed template to copy.

Proceed to an eleven-field writing comparison only if a method adds meaningful
specific material in at least three of four cases without a new major conflict,
and the full set does not replace one repeated trope with another. If only the
plain set helps, the weights have not justified their additional complexity.
If neither helps, preserve the failed material and stop this candidate rather
than tuning until one case looks good. No whole-portrait or population acceptance
can follow from this material gate alone.

Any later writer comparison must retain identical statistical inputs, a frozen
shared life, unchanged writer settings and an explicit account of which
provisional notes were replaced or added. Its own advance criterion and budget
must be declared before dispatch. Do not lower the richness requirement to make
the method pass. R25 reuse across multiple contexts remains a separate check;
forcing different interview opinions is not the objective of this mechanism.
