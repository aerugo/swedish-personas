# Health/crime adapter integration

`src/rich_health_crime.py` adds a standalone, offline `HealthCrimeSampler`. It does not modify the shared sampler or generation pipeline. It supports 14 assignment families within their actual age universes; the number of assignments per person depends on eligibility, published cells, existing assignments and base-health overlap. No outcome is a compulsory prose topic.

```python
from rich_health_crime import HealthCrimeSampler, base_health_context

health_crime = HealthCrimeSampler(root)
registry['sources'].update(health_crime.sources)
registry['input_hashes'].update(health_crime.input_hashes)
registry['health_crime_module'] = health_crime.registry_metadata()

# After existing person/household sampling and before plausibility editing:
components = health_crime.enrich(components, base, task_specific_rng)

# In the base context supplied to all later model stages:
health_observations = base_health_context(base)
```

The module's component specifications are for its own sampler. Keep them under `health_crime_module`; do not pass them to `rich_components.sample_components`. The external-module catalogue, sources, gaps and input hashes should be included in the run registry snapshot before its hash is frozen. `enrich` returns a copy, preserving existing assignments and their random receipts. Repeated enrichment does not add duplicate assignments.

## Existing health observations remain authoritative

The original grounded sampler observes one of eleven health endpoints per eligible person. This module preserves that observation and does not independently sample the physical-condition, pain or BMI endpoints again. If the existing endpoint concerns severe sleep symptoms, severe anxiety or depression, the overlapping new family is skipped, regardless of whether the base outcome was positive or negative. A negative severe-symptom threshold does not establish absence of mild symptoms.

`base_health_context` preserves the original outcome and receipt while adding definition notes. In particular, FHM's depression indicator concerns a respondent reporting a doctor diagnosis **during the past twelve months**. It does not measure lifetime diagnosis or prove current depressive symptoms. The clarified observations should remain in immutable base context, outside the editor's mutable component list. Their copies are also returned as `reused_base_health_observations` for audit.

An expanded future health model should replace this observation design explicitly and recalibrate shared outcomes. It should not quietly stack independent draws from eleven overlapping disease/symptom marginals. A managed condition, good general health and good wellbeing may coexist; they are different questions.

## Operational families and statistical treatment

| Assignment | Treatment |
| --- | --- |
| Sleep symptoms | One exclusive none/light/severe partition from FHM age-by-sex cells; skipped if base already observes this family. |
| Anxiety/worry | One exclusive none/light/severe partition; symptoms are not a diagnosis. |
| Stress | Below quite/very-stressed threshold, quite stressed, very stressed. The first category can include some stress. |
| Reported doctor depression diagnosis | Past twelve months only; existing base endpoint takes precedence. |
| Good mental wellbeing | SWEMWBS threshold over the past two weeks; complement is not a psychiatric diagnosis. |
| Good general health | Published sex marginal, explicitly transported across adult ages; complement includes fair health. |
| Self-perceived disability and work capacity | One partition from population disability and disability-with-reduced-capacity rates. No independently conflicting capacity draw or unverified severity split. |
| Alcohol use and screen | One five-state bundle preserves age-by-sex recent use, weekly use and screen positivity; positive screen always entails use. Among users, screen positivity is provisionally independent of weekly versus less-weekly frequency. This is an explicit unmeasured joint assumption. |
| Drug use and screen | No reported use, use below screen threshold, use with positive screen; derived from nested population rates. No automatic substance type, frequency, diagnosis or conviction. |
| Cigarettes, snus, vaping | Three separate current-use families: daily, occasional, not current. Former/never history remains unknown rather than importing an unsupported age pattern. |
| Gambling | No gambling, gambling with PGSI zero, PGSI 1–2, 3–7, 8+. Participation and risk are one coherent partition; no inference of clinical addiction. |
| Personal victimization | NTU's eight-offence composite during calendar 2025, with the most specific available age-by-sex cell and its confidence interval. Offence subtype, legal adjudication and consequences remain unspecified. |

All derived partitions retain the contributing cells. `origin='empirical_assignment'` means an evidence-anchored proposal draw. `probability_basis` separately distinguishes direct percentages, derived partitions and the unmeasured alcohol frequency/screen joint. It does not certify the combined population. `distribution.states`, actual probabilities, Swedish value labels, source cells and any mapping assumptions are explicit so the existing editor can enumerate allowed states without breaking within-family constraints.

CAN covers ages 18–84 and asks for self-described gender. If a woman/man identity assignment is available, the module uses the corresponding published category. Otherwise it may map registered sex with an explicit approximation note. Other or unknown assigned gender categories leave these sex-specific CAN components unavailable; they are not converted to nonuse. This is a measured-coverage gap that a later reviewed population strategy must resolve. FHM/SCB/NTU published sex categories remain separately labeled and do not overwrite gender identity.

## Deliberate exclusions and remaining work

Counts of justice decisions are never divided by the population. The adapter does not assign lifetime financial crime, convictions, year-nine offending to all adolescents, or rare doping from uncertain cells. Household property victimization needs a household module and ownership-specific denominators. Personal-victimization subtypes overlap and are not independently drawn beside their composite. Intensive drinking, historical nicotine categories, main snus type, substance subtypes and screen severity retain research evidence but need additional dependency decisions before activation.

Missing, suppressed, quarantined and non-percentage cells become explicit unavailable records, never zeros. The module does not infer prevalence from event/decision counts. Distinct supported families still form an independent proposal except for the documented within-family bundles. Multimorbidity, substance overlap, disability/health associations and links to socioeconomic conditions need a broader joint model or expressly labeled plausibility editing and drift checks.

The writer may omit any of these observations. It must not turn annual victimization into mandatory trauma, occasional substance use into addiction, screen criteria into a clinical diagnosis, or good wellbeing into compulsory cheerful prose. Ordinary negative outcomes and favourable health ratings remain part of the actual sampled distributions.

## Verification

`python3 -m unittest discover -s tests -p test_rich_health_crime.py -v` checks age/sex cell resolution, base-observation preservation, the alcohol and gambling partitions, disability/work-capacity nesting, source-gender mapping, null safety, period semantics, count-only exclusions and deterministic nonmutating enrichment. These are adapter tests, not a claim that new biographies or the full population have passed evaluation. No inference was run for this module.
